"""Check one annotator's records and print a summary. Reports violations; never changes the records.

Run from backend/:

    venv/bin/python ../research/annotation/validate.py --annotator {1,2} [--contracts ID[,ID...]]

Without --contracts, checks every <contract_id>.jsonl in research/corpus/raw/annotations/annotator_<n>/. Reads only
that folder, the shared clause lists and the anonymised text. Writes summary.json there and prints it.

Checks: every field of schema.json with the right type; text == anonymised_text[start:end]; each span inside its
clause; labels from the 20 names in label_studio_config.xml, no repeats; confidence in [0, 1]; every clause has exactly
one decision set (one record with labels [] covering the whole clause, or one or more labelled records, never both,
never the same span twice); ambiguous records give a reason; and the multi-label decisions of 22 Dec 2026:
- Indian governing law needs Governing Law on the same span;
- Governing Law on a span that names India or Indian needs Indian governing law (a text check, so it can be wrong);
- Notice period needs Termination For Convenience on the same span;
- Termination For Convenience on a span that mentions notice needs Notice period.

The multi-label rules are reported only, as the guide says. Exit status: 1 if there is any other (hard) violation,
otherwise 0, also when multi-label rule notes are reported.
"""

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

from annotation_common import (
    ANNOTATIONS,
    FIELDS,
    RAW_DIR,
    annotator_dir,
    clauses_for,
    guard,
    label_names,
    read_contract,
)

TYPES: dict[str, type | tuple[type, ...]] = {"contract_id": str, "clause_id": str, "start": int, "end": int, "text": str, "labels": list,
         "justification": str, "confidence": (int, float), "ambiguous": bool, "ambiguity_reason": str}



RULE_NOTE = "multi-label rule"  # reported only, never a failure

def violation(contract_id: str, clause_id: str, kind: str, detail: str = "") -> dict:
    return {"contract_id": contract_id, "clause_id": clause_id, "kind": kind, "detail": detail}


def multi_label(record: dict) -> list[str]:
    labels, text = set(record["labels"]), record["text"]
    found = []
    if "Indian governing law" in labels and "Governing Law" not in labels:
        found.append("Indian governing law without Governing Law")
    if "Governing Law" in labels and "Indian governing law" not in labels and re.search(r"\bIndia(n)?\b", text):
        found.append("Governing Law naming India without Indian governing law")
    if "Notice period" in labels and "Termination For Convenience" not in labels:
        found.append("Notice period without Termination For Convenience")
    if "Termination For Convenience" in labels and "Notice period" not in labels and re.search(r"(?i)\bnotice\b", text):
        found.append("Termination For Convenience with notice without Notice period")
    return found


def check_contract(contract_id: str, records: list[dict], text: str, clauses: dict, names: list[str]) -> list[dict]:
    """Every violation in one contract's records. An empty list means the records are valid."""
    out: list[dict] = []
    known = set(names)
    bounds = {c["clause_id"]: (c["start"], c["end"]) for c in clauses["clauses"]}
    by_clause: dict[str, list[dict]] = {}
    for r in records:
        cid = r.get("clause_id", "?") if isinstance(r, dict) else "?"
        if not isinstance(r, dict) or sorted(r) != sorted(FIELDS):
            out.append(violation(contract_id, cid, "fields", "fields differ from schema.json"))
            continue
        bad = [f for f, t in TYPES.items() if not isinstance(r[f], t) or (t is int and isinstance(r[f], bool))]
        if bad:
            out.append(violation(contract_id, cid, "types", ", ".join(bad)))
            continue
        if r["contract_id"] != contract_id:
            out.append(violation(contract_id, cid, "contract_id", r["contract_id"]))
        if cid not in bounds:
            out.append(violation(contract_id, cid, "unknown clause"))
            continue
        by_clause.setdefault(cid, []).append(r)
        start, end = r["start"], r["end"]
        cs, ce = bounds[cid]
        if not cs <= start < end <= ce:
            out.append(violation(contract_id, cid, "span outside clause", f"{start}-{end} not in {cs}-{ce}"))
        if r["text"] != text[start:end]:
            out.append(violation(contract_id, cid, "text differs from anonymised text", f"{start}-{end}"))
        unknown = [x for x in r["labels"] if x not in known]
        if unknown:
            out.append(violation(contract_id, cid, "invalid label", ", ".join(map(str, unknown))))
        if len(set(r["labels"])) != len(r["labels"]):
            out.append(violation(contract_id, cid, "repeated label"))
        if not 0 <= r["confidence"] <= 1:
            out.append(violation(contract_id, cid, "confidence outside [0, 1]", str(r["confidence"])))
        if r["ambiguous"] and not r["ambiguity_reason"].strip():
            out.append(violation(contract_id, cid, "ambiguous without a reason"))
        if not r["justification"].strip():
            out.append(violation(contract_id, cid, "no justification"))
        if not r["labels"] and (start, end) != (cs, ce):
            out.append(violation(contract_id, cid, "empty decision does not cover the whole clause"))
        for rule in multi_label(r):
            out.append(violation(contract_id, cid, RULE_NOTE, rule))
    for cid in bounds:
        group = by_clause.get(cid, [])
        if not group:
            out.append(violation(contract_id, cid, "no decision for clause"))
        elif any(not r["labels"] for r in group) and len(group) > 1:
            out.append(violation(contract_id, cid, "more than one decision set", "an empty decision with other records"))
        elif len({(r["start"], r["end"]) for r in group}) != len(group):
            out.append(violation(contract_id, cid, "more than one decision set", "the same span twice"))
    return out


def read_records(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def summarise(annotator: int, contract_ids: list[str] | None = None, root: Path = ANNOTATIONS,
              raw_dir: Path = RAW_DIR) -> dict:
    folder = guard(annotator_dir(annotator, root), annotator, root)
    ids = contract_ids or sorted(p.stem for p in folder.glob("*.jsonl") if p.name != "runlog.jsonl")
    names = label_names()
    per_type: Counter[str] = Counter()
    totals = Counter(clauses=0, labelled_clauses=0, records=0, ambiguous=0)
    violations: list[dict] = []
    for cid in ids:
        records = read_records(guard(folder / f"{cid}.jsonl", annotator, root))
        text = read_contract(cid, raw_dir)
        clauses = clauses_for(cid, text, root)
        violations += check_contract(cid, records, text, clauses, names)
        good = [r for r in records if isinstance(r, dict) and isinstance(r.get("labels"), list)]
        totals["clauses"] += len(clauses["clauses"])
        totals["labelled_clauses"] += len({r.get("clause_id") for r in good if r["labels"]})
        totals["records"] += len(records)
        totals["ambiguous"] += sum(1 for r in good if r.get("ambiguous") is True)
        per_type.update(x for r in good for x in r["labels"])
    return {"annotator": f"Annotator {annotator}", "contracts": ids, **totals,
            "labels_per_type": {n: per_type.get(n, 0) for n in names},
            "violations": len(violations), "violations_by_kind": dict(Counter(v["kind"] for v in violations)),
            "hard_violations": sum(1 for v in violations if v["kind"] != RULE_NOTE),
            "violation_list": violations}


def exit_code(summary: dict) -> int:
    """1 only for hard violations; multi-label rule notes are reported, not failures."""
    return 1 if summary["hard_violations"] else 0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--annotator", type=int, choices=[1, 2], required=True)
    parser.add_argument("--contracts", type=lambda s: [x.strip() for x in s.split(",") if x.strip()])
    args = parser.parse_args()
    summary = summarise(args.annotator, args.contracts)
    out = guard(annotator_dir(args.annotator) / "summary.json", args.annotator)
    out.write_text(json.dumps(summary, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=1, ensure_ascii=False))
    sys.exit(exit_code(summary))


if __name__ == "__main__":
    main()
