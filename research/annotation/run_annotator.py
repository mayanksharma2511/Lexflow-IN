"""Run one annotator over one or more contracts: one fresh, tool-free session per contract.

Run from backend/:

    venv/bin/python ../research/annotation/run_annotator.py --annotator {1,2} --contracts ID[,ID...]

For each contract (anonymised = yes in sources.csv only):

1. Build the prompt: prompt_template.md with the contract ID and the contract's numbered clauses (the shared clause
   list from passage_boundaries.clause_list, saved once under research/corpus/raw/annotations/passages/).
2. Start a fresh headless session (`claude -p`) with the fixed MODEL and EFFORT, no built-in tools, no MCP servers,
   no settings, CLAUDE.md files, skills or session saving, in a new empty temporary folder. The prompt goes in on
   stdin; the session sees only the instructions and this one contract. The answer is constrained to
   response_schema.json.
3. Turn the answer into records (schema.json): start and end are found by locating the span text, exactly, inside its
   clause; a clause with no labels gets one record covering the whole clause.
4. Check the records with validate.check_contract. A parse failure or any violation other than a multi-label rule
   is retried in a new session, at most MAX_RETRIES times. Multi-label violations are kept and reported, not retried.
   If the tool itself fails (no answer) or the session reports a model other than MODEL, the contract stops there
   (no records, no retry).

Writes, under research/corpus/raw/annotations/annotator_<n>/ (git-ignored): <contract_id>.jsonl (the records),
raw/<contract_id>.<run_id>.attempt<k>.json (each session's full answer) and runlog.jsonl (one line per attempt: model, tool
version, times, hashes). An existing <contract_id>.jsonl is never overwritten: the original datasets are kept as
they are. Nothing under the other annotator's folder is read or written (guard() raises IsolationError).
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from annotation_common import (
    ANNOTATIONS,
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
from validate import check_contract

MODEL = "claude-opus-5-5"  # the same for both annotators
EFFORT = "high"
MAX_RETRIES = 2
TIMEOUT_S = 3600
CLI = ["claude"]


def session_args(system_prompt: str, response_schema: str) -> list[str]:
    return ["-p", "--model", MODEL, "--effort", EFFORT, "--tools", "", "--strict-mcp-config",
            "--mcp-config", '{"mcpServers":{}}', "--setting-sources", "", "--safe-mode", "--disable-slash-commands",
            "--no-session-persistence", "--permission-mode", "dontAsk", "--output-format", "json",
            "--system-prompt", system_prompt, "--json-schema", response_schema]


def build_prompt(template: str, contract_id: str, text: str, clauses: dict) -> str:
    blocks = [f"[{c['clause_id']}]\n{text[c['start']:c['end']]}" for c in clauses["clauses"]]
    return template.replace("<<CONTRACT_ID>>", contract_id).replace("<<CLAUSES>>", "\n\n".join(blocks))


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


def annotate(annotator: int, contract_id: str, root: Path = ANNOTATIONS, raw_dir: Path = RAW_DIR,
             cli: list[str] = CLI) -> dict:
    """Annotate one contract; returns the last run-log entry."""
    folder = guard(annotator_dir(annotator, root), annotator, root)
    out = guard(folder / f"{contract_id}.jsonl", annotator, root)
    if out.exists():
        raise FileExistsError(f"{out} exists; the original annotations are never overwritten")
    (folder / "raw").mkdir(parents=True, exist_ok=True)
    text = read_contract(contract_id, raw_dir)
    clauses = clauses_for(contract_id, text, root)
    template = PROMPT_TEMPLATE.read_text(encoding="utf-8")
    system_prompt = SYSTEM_PROMPT.read_text(encoding="utf-8")
    response_schema = RESPONSE_SCHEMA.read_text(encoding="utf-8")
    prompt = build_prompt(template, contract_id, text, clauses)
    names = label_names()
    version = cli_version(cli)
    run_id = now().replace(":", "").replace("-", "")  # names this run's raw files, so a later run never overwrites them
    entry: dict = {}
    for attempt in range(1, MAX_RETRIES + 2):
        started = now()
        stdout, stderr, code, took = run_session(cli, prompt, system_prompt, response_schema)
        guard(folder / "raw" / f"{contract_id}.{run_id}.attempt{attempt}.json", annotator, root).write_text(
            json.dumps({"exit_code": code, "stdout": stdout, "stderr": stderr}, ensure_ascii=False) + "\n",
            encoding="utf-8")
        problems: list[str] = []
        reported: list[str] = []
        records: list[dict] = []
        result: dict = {}
        try:
            result = json.loads(stdout)
            reported = sorted(result.get("modelUsage", {}))
            if code != 0 or result.get("is_error"):
                problems.append(f"session error: exit {code}, {result.get('subtype')}")
            answer = result.get("structured_output")
            if answer is None:
                answer = json.loads(result.get("result") or "null")
            if not isinstance(answer, dict):
                raise ValueError("no structured answer")
            records, problems2 = to_records(contract_id, answer, text, clauses)
            problems += problems2
        except (json.JSONDecodeError, ValueError, AttributeError) as e:
            problems.append(f"parse failure: {e}")
        session_error = code != 0 and not result  # the tool itself failed: no answer to parse
        if session_error:
            problems.append(f"session error: exit {code}: {stderr.strip()[:300]}")
        mismatch = bool(reported) and reported != [MODEL]
        if mismatch:
            problems.append(f"model used was {reported}, not {MODEL}")
        violations = check_contract(contract_id, records, text, clauses, names) if not problems else []
        hard = [v for v in violations if v["kind"] != "multi-label rule"]
        status = ("session_error" if session_error else "model_mismatch" if mismatch else "parse_failure" if problems
                  else "validation_failure" if hard else "ok")
        entry = {"annotator": f"Annotator {annotator}", "contract_id": contract_id, "run_id": run_id, "attempt": attempt,
                 "started_at": started, "finished_at": now(), "seconds": round(took, 1),
                 "model_requested": MODEL, "models_reported": reported, "effort": EFFORT, "tool_version": version,
                 "prompt_template_sha256": sha256_file(PROMPT_TEMPLATE), "system_prompt_sha256": sha256_text(system_prompt),
                 "response_schema_sha256": sha256_text(response_schema), "prompt_sha256": sha256_text(prompt),
                 "input_text_sha256": sha256_text(text), "clauses_sha256": sha256_text(json.dumps(clauses, sort_keys=True)),
                 "session_id": result.get("session_id"), "cost_usd": result.get("total_cost_usd"),
                 "usage": result.get("usage"), "status": status, "problems": problems,
                 "violations": [f"{v['clause_id']}: {v['kind']}" for v in violations]}
        with guard(folder / "runlog.jsonl", annotator, root).open("a", encoding="utf-8") as log:
            log.write(json.dumps(entry, ensure_ascii=False) + "\n")
        if status == "ok":
            out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")
            return entry
        if status in ("session_error", "model_mismatch"):  # not a parse or validation failure, so not retried
            return entry
    return entry


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--annotator", type=int, choices=[1, 2], required=True)
    parser.add_argument("--contracts", required=True, type=lambda s: [x.strip() for x in s.split(",") if x.strip()])
    args = parser.parse_args()
    check_fixed_inputs()
    from common import require_in_corpus
    require_in_corpus([{"title": c} for c in args.contracts])
    failed = []
    for cid in args.contracts:
        entry = annotate(args.annotator, cid)
        print(f"Annotator {args.annotator} {cid}: {entry['status']} after {entry['attempt']} attempt(s), "
              f"{entry['seconds']} s, {len(entry['violations'])} reported violation(s)")
        if entry["status"] != "ok":
            failed.append(cid)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
