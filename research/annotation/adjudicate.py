"""Build the adjudicated dataset from the two frozen independent annotation datasets and the adjudication decisions,
and score Annotator 1 and Annotator 2 against it. Changes neither dataset nor the decisions.

Run from backend/. Build (writes research/corpus/annotations/adjudicated/<contract_id>.json):

    venv/bin/python ../research/annotation/adjudicate.py build \
        --frozen ../research/corpus/raw/annotations/frozen_2026-12-24 \
        --decisions ../research/corpus/raw/annotations/adjudication/decisions.csv [MORE_DECISIONS.csv ...] [--out DIR]

Several decision files may be given (e.g. one per adjudication round); together they must give exactly one decision
per disagreement, so a clause x type decided in two files is refused. --out writes elsewhere than
research/corpus/annotations/adjudicated/ (e.g. to rebuild an earlier build for comparison).

Score (through record_run.py; reads only the committed, text-free datasets):

    ... -- python ../research/annotation/adjudicate.py score ANNOTATOR_1_DIR ANNOTATOR_2_DIR ADJUDICATED_DIR

The unit is clause x clause type, as in the agreement study. For each clause and type:
- if both annotators gave the type, or neither did, that answer is kept;
- otherwise the adjudication decision for that clause and type is used (yes or no).
Every clause x type where the annotators differ must have exactly one decision, and every decision must be for such
a clause x type, with the annotators' answers as in the frozen datasets; otherwise nothing is written.

The output has the format of the committed annotator_<n> datasets (contract_id, text_sha256, text_length, records of
clause_id, start, end, labels, confidence, ambiguous), with one record per clause covering the whole clause, since
the decisions are per clause, not per span. confidence is null (no single annotator's confidence applies);
ambiguous is true where either annotator marked the clause ambiguous. Clauses that were only marked ambiguous were not
adjudicated, so their labels are the annotators' common answer. The anonymised text is read only for text_sha256,
text_length, the shared clause offsets and the leak scan: if any 30 characters in a row from a contract appear in the
output, nothing is written. Existing files are not replaced.

Scores: each annotator against the adjudicated labels, pooled over all clause x type items and per type: true and
false positives, false negatives, precision, recall, F1 and Cohen's kappa. Because agreed answers are kept, an
annotator can differ from the adjudicated labels only where the two annotators differed; errors that both made are not
measured here.
"""

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
from annotation_common import ANNOTATIONS, ANNOTATORS, RAW_DIR, clauses_for, label_names, read_contract, sha256_file
from common import CORPUS, run_dir
from export_dataset import dataset
from kappa import cohen_kappa
from strip_ls_export import check_no_text, serialise
from validate import read_records

OUT = CORPUS / "annotations" / "adjudicated"
NAMES = ("Annotator 1", "Annotator 2")
ANSWERS = {"yes": True, "no": False}


def clause_labels(records: list[dict]) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for r in records:
        out.setdefault(r["clause_id"], set()).update(r["labels"])
    return out


def clause_ambiguous(records: list[dict]) -> dict[str, bool]:
    out: dict[str, bool] = {}
    for r in records:
        out[r["clause_id"]] = out.get(r["clause_id"], False) or bool(r["ambiguous"])
    return out


def read_decisions(path: Path) -> tuple[dict[tuple[str, str], bool], dict[tuple[str, str], tuple[bool, bool]]]:
    """(clause_id, type) -> decision, and -> the two annotators' answers as the file states them."""
    out: dict[tuple[str, str], bool] = {}
    stated: dict[tuple[str, str], tuple[bool, bool]] = {}
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            key = (row["clause_id"], row["type"])
            if key in out:
                raise ValueError(f"More than one decision for {key}")
            if row["decision"] not in ANSWERS:
                raise ValueError(f"Decision for {key} is {row['decision']!r}, not yes or no")
            if not row["clause_id"].startswith(row["contract_id"] + "-"):
                raise ValueError(f"{key}: clause is not in contract {row['contract_id']}")
            out[key] = ANSWERS[row["decision"]]
            for column in ("annotator_1", "annotator_2"):
                if row[column] not in ANSWERS:
                    raise ValueError(f"{key}: {column} is {row[column]!r}, not yes or no")
            stated[key] = (ANSWERS[row["annotator_1"]], ANSWERS[row["annotator_2"]])
    return out, stated


def read_all(paths: list[Path]) -> tuple[dict[tuple[str, str], bool], dict[tuple[str, str], tuple[bool, bool]]]:
    """The decisions of several files together; a clause x type in more than one file is refused."""
    decisions: dict[tuple[str, str], bool] = {}
    stated: dict[tuple[str, str], tuple[bool, bool]] = {}
    for path in paths:
        d, s = read_decisions(path)
        twice = sorted(set(d) & set(decisions))
        if twice:
            raise ValueError(f"More than one decision for {twice[:3]} ({path.name} and an earlier file)")
        decisions |= d
        stated |= s
    return decisions, stated


def adjudicate(frozen: Path, decisions_paths: Path | list[Path], raw_dir: Path = RAW_DIR,
               root: Path = ANNOTATIONS) -> dict[str, dict]:
    """contract ID -> adjudicated dataset. Raises ValueError if any disagreement has no decision, or the reverse."""
    names = label_names()
    decisions, stated = read_all(decisions_paths if isinstance(decisions_paths, list) else [decisions_paths])
    ids = sorted(p.stem for p in (frozen / "annotator_1").glob("*.jsonl") if p.name != "runlog.jsonl")
    if ids != sorted(p.stem for p in (frozen / "annotator_2").glob("*.jsonl") if p.name != "runlog.jsonl"):
        raise ValueError("The frozen datasets have different contracts")
    used: set[tuple[str, str]] = set()
    missing: list[tuple[str, str]] = []
    out: dict[str, dict] = {}
    for cid in ids:
        recs = [read_records(frozen / f"annotator_{n}" / f"{cid}.jsonl") for n in ANNOTATORS]
        labels = [clause_labels(r) for r in recs]
        ambiguous = [clause_ambiguous(r) for r in recs]
        text = read_contract(cid, raw_dir)
        clauses = clauses_for(cid, text, root)["clauses"]
        if not (labels[0].keys() == labels[1].keys() == {c["clause_id"] for c in clauses}):
            raise ValueError(f"{cid}: the frozen datasets and the clause list have different clause IDs")
        records = []
        for c in clauses:
            clause = c["clause_id"]
            final = []
            for t in names:
                a, b = (t in labels[0][clause]), (t in labels[1][clause])
                if a == b:
                    if (clause, t) in decisions:
                        raise ValueError(f"Decision for {(clause, t)}, where the annotators agree")
                    keep = a
                elif (clause, t) not in decisions:
                    missing.append((clause, t))
                    continue
                else:
                    if stated[(clause, t)] != (a, b):
                        raise ValueError(f"{(clause, t)}: the annotators' answers in the decisions file differ from "
                                         "the frozen datasets")
                    used.add((clause, t))
                    keep = decisions[(clause, t)]
                if keep:
                    final.append(t)
            records.append({"clause_id": clause, "start": c["start"], "end": c["end"], "labels": final,
                            "confidence": None, "ambiguous": ambiguous[0][clause] or ambiguous[1][clause]})
        out[cid] = dataset(cid, records, text)
    if missing:
        raise ValueError(f"{len(missing)} clause x type disagreements have no decision, e.g. {missing[:3]}")
    unused = sorted(set(decisions) - used)
    if unused:
        raise ValueError(f"Decisions for clauses or types not in the datasets: {unused[:3]}")
    return out


def build(frozen: Path, decisions_path: Path | list[Path], out: Path = OUT, raw_dir: Path = RAW_DIR,
          root: Path = ANNOTATIONS) -> list[Path]:
    data = adjudicate(frozen, decisions_path, raw_dir, root)
    planned = {out / f"{cid}.json": d for cid, d in data.items()}
    existing = [str(p) for p in planned if p.exists()]
    if existing:
        raise ValueError(f"Not replacing existing files: {existing[:3]}")
    check_no_text(list(planned.values()), {cid: read_contract(cid, raw_dir) for cid in data})
    out.mkdir(parents=True, exist_ok=True)
    for path, record in planned.items():
        path.write_text(serialise(record), encoding="utf-8")
    return list(planned)


# ----- Scores -----

def _load(folder: Path) -> dict[str, dict]:
    data = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"))}
    if not data:
        raise ValueError(f"No datasets in {folder}")
    return data


def matrix(data: dict[str, dict], names: list[str]) -> np.ndarray:
    """Clauses (all contracts, sorted) x types, True where the type is given."""
    rows = []
    for cid in sorted(data):
        labels = clause_labels(data[cid]["records"])
        rows += [[t in labels[c] for t in names] for c in sorted(labels)]
    return np.array(rows, dtype=bool).reshape(-1, len(names))


def _clause_keys(data: dict[str, dict]) -> list[tuple[str, str, str]]:
    return [(cid, data[cid]["text_sha256"], c) for cid in sorted(data) for c in sorted(clause_labels(data[cid]["records"]))]


def scores_row(pred: np.ndarray, gold: np.ndarray) -> dict:
    tp, fp, fn = int((pred & gold).sum()), int((pred & ~gold).sum()), int((~pred & gold).sum())
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    if precision is None or recall is None:
        f1 = None
    else:
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"items": int(pred.size), "adjudicated_yes": int(gold.sum()), "annotator_yes": int(pred.sum()), "tp": tp,
            "fp": fp, "fn": fn, "precision": precision, "recall": recall, "f1": f1, "kappa": cohen_kappa(pred, gold)}


def score(annotators: list[Path], adjudicated: Path) -> dict:
    names = label_names()
    gold_data = _load(adjudicated)
    gold = matrix(gold_data, names)
    out: dict = {"unit": "clause x clause type", "contracts": len(gold_data), "clauses": int(gold.shape[0]),
                 "types": names, "input_sha256": {}, "annotators": {}}
    for folder in (*annotators, adjudicated):
        for path in sorted(folder.glob("*.json")):
            out["input_sha256"][f"{folder.name}/{path.name}"] = sha256_file(path)
    for name, folder in zip(NAMES, annotators):
        data = _load(folder)
        if _clause_keys(data) != _clause_keys(gold_data):
            raise ValueError(f"{name} and the adjudicated dataset have different contracts, texts or clauses")
        pred = matrix(data, names)
        out["annotators"][name] = {"pooled": scores_row(pred.ravel(), gold.ravel()),
                                   "by_type": {t: scores_row(pred[:, j], gold[:, j]) for j, t in enumerate(names)}}
    return out


def report(result: dict) -> str:
    def f(x: float | None) -> str:
        return "undefined" if x is None else f"{x:.2f}"

    lines = ["# Annotator 1 and Annotator 2 against the adjudicated labels", "",
             f"Unit: clause x clause type ({result['contracts']} contracts, {result['clauses']} clauses, "
             f"{len(result['types'])} types). The adjudicated labels keep every answer the two annotators shared and "
             "use the adjudication decision where they differed, so an annotator can differ from them only where the "
             "annotators differed. Errors that both annotators made are not measured here."]
    for name, r in result["annotators"].items():
        lines += ["", f"## {name}", "",
                  "| Clause type | Adjudicated: yes | Annotator: yes | TP | FP | FN | Precision | Recall | F1 | Cohen's kappa |",
                  "|---|---|---|---|---|---|---|---|---|---|"]
        for t, row in (("All types pooled", r["pooled"]), *r["by_type"].items()):
            lines.append(f"| {t} | {row['adjudicated_yes']} | {row['annotator_yes']} | {row['tp']} | {row['fp']} "
                         f"| {row['fn']} | {f(row['precision'])} | {f(row['recall'])} | {f(row['f1'])} "
                         f"| {f(row['kappa'])} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build", help="write the adjudicated dataset")
    b.add_argument("--frozen", type=Path, required=True)
    b.add_argument("--decisions", type=Path, nargs="+", required=True)
    b.add_argument("--out", type=Path, default=OUT)
    s = sub.add_parser("score", help="score each annotator against the adjudicated dataset (through record_run.py)")
    s.add_argument("first", type=Path, metavar="ANNOTATOR_1_DIR")
    s.add_argument("second", type=Path, metavar="ANNOTATOR_2_DIR")
    s.add_argument("adjudicated", type=Path, metavar="ADJUDICATED_DIR")
    args = parser.parse_args()
    try:
        if args.command == "build":
            paths = build(args.frozen, args.decisions, args.out)
            hashes = ", ".join(f"{p.name} {sha256_file(p)}" for p in args.decisions)
            print(f"Wrote {len(paths)} files to {args.out} (decisions SHA-256: {hashes})")
            return
        out = run_dir()
        result = score([args.first, args.second], args.adjudicated)
    except ValueError as error:
        sys.exit(f"Error: {error}")
    (out / "scores.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    text = report(result)
    (out / "scores.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
