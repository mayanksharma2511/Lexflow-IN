"""Run one annotator over one or more contracts: one fresh, tool-free session per contract, or per batch of clauses.

Run from backend/:

    venv/bin/python ../research/annotation/run_annotator.py --annotator {1,2} --contracts ID[,ID...]

For each contract (anonymised = yes in sources.csv only):

1. Build the prompt: prompt_template.md with the contract ID and the contract's numbered clauses (the shared clause
   list from passage_boundaries.clause_list, saved once under research/corpus/raw/annotations/passages/). A contract
   with more than BATCH_SIZE clauses is split into batches of at most BATCH_SIZE clauses. Each batch gets its own
   session, and its prompt also holds batch_context.md: the full contract text as read-only context, and the
   instruction to decide only that batch's clause IDs.
2. Start a fresh headless session (`claude -p`) with the fixed MODEL and EFFORT, no built-in tools, no MCP servers,
   no settings, CLAUDE.md files, skills or session saving, in a new empty temporary folder. The prompt goes in on
   stdin; the session sees only the instructions and this one contract. The answer is constrained to
   response_schema.json.
3. Turn the answer into records (schema.json): start and end are found by locating the span text, exactly, inside its
   clause; a clause with no labels gets one record covering the whole clause.
4. Check the records of the session (its batch) with validate.check_contract. A parse failure or any violation other
   than a multi-label rule is retried in a new session, at most MAX_RETRIES times. Multi-label violations are kept and
   reported, not retried. If the tool itself fails (no answer) or the session reports a model other than MODEL, the
   contract stops there (no records, no retry).
5. Merge the batches and check the whole contract again (every clause exactly one decision set) before writing.

If a session reports that a usage limit was reached, the run stops at once (exit code 3): the contract is not marked
as failed and is not retried. Running the same command again resumes: contracts that already have a complete, valid
<contract_id>.jsonl are skipped.

Writes, under research/corpus/raw/annotations/annotator_<n>/ (git-ignored): <contract_id>.jsonl (the records),
raw/<contract_id>.<run_id>.b<batch>.attempt<k>.json (each session's full answer) and runlog.jsonl (one line per
session: model, tool version, times, hashes). An existing <contract_id>.jsonl is never overwritten: the original
datasets are kept as they are. Nothing under the other annotator's folder is read or written (guard() raises
IsolationError).
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from annotation_common import (
    ANNOTATIONS,
    BATCH_CONTEXT,
    PROMPT_TEMPLATE,
    RAW_DIR,
    RESPONSE_SCHEMA,
    SYSTEM_PROMPT,
    annotator_dir,
    check_fixed_inputs,
    clauses_for,
    guard,
    label_names,
    read_contract,
    sha256_file,
    sha256_text,
)
from validate import check_contract, read_records

MODEL = "claude-opus-5-5"  # the same for both annotators
EFFORT = "high"
BATCH_SIZE = 80
MAX_RETRIES = 2
TIMEOUT_S = 3600
CLI = ["claude"]
USAGE_LIMIT = re.compile(r"(?i)usage limit|rate limit|limit reached|limit will reset|out of (?:extra )?usage|quota")


class UsageLimitReached(RuntimeError):
    """A session reported a usage limit: stop the whole run, do not count it as a failure."""


def session_args(system_prompt: str, response_schema: str) -> list[str]:
    return ["-p", "--model", MODEL, "--effort", EFFORT, "--tools", "", "--strict-mcp-config",
            "--mcp-config", '{"mcpServers":{}}', "--setting-sources", "", "--safe-mode", "--disable-slash-commands",
            "--no-session-persistence", "--permission-mode", "dontAsk", "--output-format", "json",
            "--system-prompt", system_prompt, "--json-schema", response_schema]


def batches(clauses: dict, size: int) -> list[dict]:
    items = clauses["clauses"]
    return [{**clauses, "clauses": items[i:i + size]} for i in range(0, len(items), size)]


def build_prompt(template: str, contract_id: str, text: str, batch: dict, context: str = "", number: int = 1,
                 count: int = 1, total: int = 0, size: int = BATCH_SIZE) -> str:
    """The prompt for one session. With count > 1, context (batch_context.md) is filled in and put before the clauses."""
    blocks = "\n\n".join(f"[{c['clause_id']}]\n{text[c['start']:c['end']]}" for c in batch["clauses"])
    filled = ""
    if count > 1:
        first, last = batch["clauses"][0]["clause_id"], batch["clauses"][-1]["clause_id"]
        for key, value in {"TOTAL": total, "BATCH_SIZE": size, "BATCH": number, "BATCHES": count,
                           "COUNT": len(batch["clauses"]), "FIRST": first, "LAST": last}.items():
            context = context.replace(f"<<{key}>>", str(value))
        filled = context.replace("<<CONTRACT_TEXT>>", text)
    return (template.replace("<<CONTRACT_ID>>", contract_id).replace("<<BATCH_CONTEXT>>", filled)
            .replace("<<CLAUSES>>", blocks))


def to_records(contract_id: str, answer: dict, text: str, clauses: dict) -> tuple[list[dict], list[str]]:
    """Records from a session's structured answer, and the problems that stop it being used."""
    bounds = {c["clause_id"]: (c["start"], c["end"]) for c in clauses["clauses"]}
    records, problems = [], []
    decisions = answer.get("decisions")
    if not isinstance(decisions, list):
        return [], ["no decisions list"]
    for d in decisions:
        cid = d.get("clause_id") if isinstance(d, dict) else None
        if cid not in bounds:
            problems.append(f"unknown clause {cid!r}")
            continue
        cs, ce = bounds[cid]
        labels = d.get("labels")
        if not isinstance(labels, list):
            problems.append(f"{cid}: labels is not a list")
            continue
        if labels:
            span = d.get("text")
            at = text[cs:ce].find(span) if isinstance(span, str) and span else -1
            if at < 0:
                problems.append(f"{cid}: span text is not found verbatim in the clause")
                continue
            start, end = cs + at, cs + at + len(span)
        else:
            start, end = cs, ce
        records.append({"contract_id": contract_id, "clause_id": cid, "start": start, "end": end,
                        "text": text[start:end], "labels": labels, "justification": d.get("justification"),
                        "confidence": d.get("confidence"), "ambiguous": d.get("ambiguous"),
                        "ambiguity_reason": d.get("ambiguity_reason")})
    return records, problems


def cli_version(cli: list[str]) -> str:
    return subprocess.run([*cli, "--version"], capture_output=True, text=True, timeout=60).stdout.strip()


def run_session(cli: list[str], prompt: str, system_prompt: str, response_schema: str) -> tuple[str, str, int, float]:
    """One fresh session in a new empty folder. Returns stdout, stderr, exit code and seconds taken."""
    with tempfile.TemporaryDirectory(prefix="annot_") as cwd:
        began = time.monotonic()
        done = subprocess.run([*cli, *session_args(system_prompt, response_schema)], input=prompt, cwd=cwd,
                              capture_output=True, text=True, timeout=TIMEOUT_S, env=os.environ.copy())
        took = time.monotonic() - began
        left = os.listdir(cwd)
        if left:
            raise RuntimeError(f"the session wrote files into its empty folder: {left}")
    return done.stdout, done.stderr, done.returncode, took


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def is_complete(path: Path, contract_id: str, text: str, clauses: dict, names: list[str]) -> bool:
    """A saved .jsonl that passes every check except the reported multi-label rules."""
    hard = [v for v in check_contract(contract_id, read_records(path), text, clauses, names)
            if v["kind"] != "multi-label rule"]
    return not hard


def annotate(annotator: int, contract_id: str, root: Path = ANNOTATIONS, raw_dir: Path = RAW_DIR,
             cli: list[str] = CLI, batch_size: int = BATCH_SIZE) -> dict:
    """Annotate one contract; returns a summary of the contract's run."""
    folder = guard(annotator_dir(annotator, root), annotator, root)
    out = guard(folder / f"{contract_id}.jsonl", annotator, root)
    text = read_contract(contract_id, raw_dir)
    clauses = clauses_for(contract_id, text, root)
    names = label_names()
    if out.exists():
        if is_complete(out, contract_id, text, clauses, names):
            return {"contract_id": contract_id, "status": "skipped", "sessions": 0, "seconds": 0.0, "cost_usd": 0.0,
                    "violations": []}
        raise FileExistsError(f"{out} exists but is not complete; the original annotations are never overwritten")
    (folder / "raw").mkdir(parents=True, exist_ok=True)
    template = PROMPT_TEMPLATE.read_text(encoding="utf-8")
    context = BATCH_CONTEXT.read_text(encoding="utf-8")
    system_prompt = SYSTEM_PROMPT.read_text(encoding="utf-8")
    response_schema = RESPONSE_SCHEMA.read_text(encoding="utf-8")
    version = cli_version(cli)
    run_id = now().replace(":", "").replace("-", "")  # names this run's raw files, so a later run never overwrites them
    parts = batches(clauses, batch_size)
    merged: list[dict] = []
    summary: dict[str, Any] = {"contract_id": contract_id, "run_id": run_id, "batches": len(parts), "sessions": 0, "seconds": 0.0,
               "cost_usd": 0.0, "status": "ok", "violations": []}
    for number, batch in enumerate(parts, start=1):
        prompt = build_prompt(template, contract_id, text, batch, context, number, len(parts),
                              len(clauses["clauses"]), batch_size)
        for attempt in range(1, MAX_RETRIES + 2):
            started = now()
            stdout, stderr, code, took = run_session(cli, prompt, system_prompt, response_schema)
            guard(folder / "raw" / f"{contract_id}.{run_id}.b{number}.attempt{attempt}.json", annotator, root).write_text(
                json.dumps({"exit_code": code, "stdout": stdout, "stderr": stderr}, ensure_ascii=False) + "\n",
                encoding="utf-8")
            problems: list[str] = []
            reported: list[str] = []
            records: list[dict] = []
            result: dict = {}
            try:
                result = json.loads(stdout)
                if not isinstance(result, dict):
                    result = {}
                    raise ValueError("the answer is not a JSON object")
                reported = sorted(result.get("modelUsage", {}))
                if code != 0 or result.get("is_error"):
                    problems.append(f"session error: exit {code}, {result.get('subtype')}")
                answer = result.get("structured_output")
                if answer is None:
                    answer = json.loads(result.get("result") or "null")
                if not isinstance(answer, dict):
                    raise ValueError("no structured answer")
                records, more = to_records(contract_id, answer, text, batch)
                problems += more
            except (json.JSONDecodeError, ValueError, AttributeError) as e:
                problems.append(f"parse failure: {e}")
            limit = (result.get("is_error") or code != 0) and (
                result.get("api_error_status") == 429
                or bool(USAGE_LIMIT.search(f"{result.get('result', '')} {stderr}")))
            session_error = code != 0 and not result  # the tool itself failed: no answer to parse
            if session_error:
                problems.append(f"session error: exit {code}: {stderr.strip()[:300]}")
            mismatch = bool(reported) and reported != [MODEL]
            if mismatch:
                problems.append(f"model used was {reported}, not {MODEL}")
            violations = check_contract(contract_id, records, text, batch, names) if not problems else []
            hard = [v for v in violations if v["kind"] != "multi-label rule"]
            status = ("usage_limit" if limit else "session_error" if session_error else
                      "model_mismatch" if mismatch else "parse_failure" if problems else
                      "validation_failure" if hard else "ok")
            entry = {"annotator": f"Annotator {annotator}", "contract_id": contract_id, "run_id": run_id,
                     "batch": number, "batches": len(parts), "batch_clauses": [batch["clauses"][0]["clause_id"],
                                                                                batch["clauses"][-1]["clause_id"]],
                     "attempt": attempt, "started_at": started, "finished_at": now(), "seconds": round(took, 1),
                     "model_requested": MODEL, "models_reported": reported, "effort": EFFORT, "tool_version": version,
                     "prompt_template_sha256": sha256_file(PROMPT_TEMPLATE), "batch_context_sha256": sha256_text(context),
                     "system_prompt_sha256": sha256_text(system_prompt),
                     "response_schema_sha256": sha256_text(response_schema), "prompt_sha256": sha256_text(prompt),
                     "input_text_sha256": sha256_text(text),
                     "clauses_sha256": sha256_text(json.dumps(clauses, sort_keys=True)),
                     "session_id": result.get("session_id"), "cost_usd": result.get("total_cost_usd"),
                     "usage": result.get("usage"), "status": status, "problems": problems,
                     "violations": [f"{v['clause_id']}: {v['kind']}" for v in violations]}
            with guard(folder / "runlog.jsonl", annotator, root).open("a", encoding="utf-8") as log:
                log.write(json.dumps(entry, ensure_ascii=False) + "\n")
            summary["sessions"] += 1
            summary["seconds"] += took
            summary["cost_usd"] += result.get("total_cost_usd") or 0.0
            if status == "usage_limit":
                raise UsageLimitReached(f"{contract_id} batch {number}: {str(result.get('result', ''))[:200]}")
            if status == "ok":
                merged += records
                summary["violations"] += entry["violations"]
                break
            if status in ("session_error", "model_mismatch"):  # not a parse or validation failure, so not retried
                break
        if status != "ok":
            return {**summary, "status": status, "failed_batch": number}
    hard = [v for v in check_contract(contract_id, merged, text, clauses, names) if v["kind"] != "multi-label rule"]
    if hard:
        return {**summary, "status": "merge_failure", "problems": [f"{v['clause_id']}: {v['kind']}" for v in hard]}
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in merged), encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--annotator", type=int, choices=[1, 2], required=True)
    parser.add_argument("--contracts", required=True, type=lambda s: [x.strip() for x in s.split(",") if x.strip()])
    args = parser.parse_args()
    check_fixed_inputs()
    from common import require_in_corpus
    require_in_corpus([{"title": c} for c in args.contracts])
    failed: list[str] = []
    done: list[str] = []
    for i, cid in enumerate(args.contracts):
        try:
            s = annotate(args.annotator, cid)
        except UsageLimitReached as e:
            remaining = args.contracts[i:]
            print(f"USAGE LIMIT: Annotator {args.annotator} stopped at {cid}: {e}", flush=True)
            print(json.dumps({"annotator": args.annotator, "done": done, "failed": failed, "remaining": remaining}),
                  flush=True)
            sys.exit(3)
        print(f"Annotator {args.annotator} {cid}: {s['status']}, {s.get('batches', 0)} batch(es), {s['sessions']} "
              f"session(s), {s['seconds']:.1f} s, {s['cost_usd']:.4f} USD, {len(s['violations'])} reported "
              f"violation(s)", flush=True)
        (done if s["status"] in ("ok", "skipped") else failed).append(cid)
    print(json.dumps({"annotator": args.annotator, "done": done, "failed": failed, "remaining": []}), flush=True)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
