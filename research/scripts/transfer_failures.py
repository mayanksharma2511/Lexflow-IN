"""Where the CUAD-trained classifier misses three shared clause types on InContract: Exclusivity, Cap On Liability
and Insurance (the types with the largest drop in transfer-incontract/2026-12-26T011552).

Run from backend/ through record_run.py:

    ... -- python ../research/scripts/transfer_failures.py [ADJUDICATED_DIR]

Uses the same model file, thresholds, passages and finding rule as transfer_eval.py (score_classifier, i.e. the
classifier's own select and backend/evaluation/cuad_eval.py's score_contract); nothing is tuned. For each type and
each contract whose adjudicated labels have the type, it lists:

- the labelled clause IDs and offsets;
- whether the classifier found the type in that contract (the transfer_eval.py rule);
- the type's threshold and top_k from the model file;
- the classifier's best score for the type over all passages of the contract, and where that passage is;
- the best score over the passages that overlap a labelled clause of the type (the overlap rule of cuad_eval.py's
  _overlaps, on the original offsets), since a high score elsewhere in the contract does not find the clause.

A missed contract "came close" if its best score is below the threshold by at most 0.1. Both best scores are tested.

Writes RUN_DIR/transfer_failures.json and .md (IDs, offsets, scores and thresholds only), after the leak scan of
strip_ls_export.py: if any 30 characters in a row from a contract appear in them, nothing is written. Also writes a
private copy with the clause text to research/corpus/raw/transfer_failures_private.md (git-ignored).
"""

import argparse
import json
import sys
from pathlib import Path

import joblib
import numpy as np
from common import ADJUDICATED, CORPUS, load_annotations, run_dir, sha256
from strip_ls_export import check_no_text

from app.services.ai.clause_classifier import MODEL_FILE, passages, probabilities
from evaluation.clause_classifier import score_classifier
from evaluation.cuad_eval import _overlaps

TYPES = ("Exclusivity", "Cap On Liability", "Insurance")
CLOSE = 0.1  # a miss "came close" if the best score is at most this far below the threshold
PRIVATE = CORPUS / "raw" / "transfer_failures_private.md"


def labelled_clauses(folder: Path, contract_id: str, clause_type: str) -> list[dict]:
    data = json.loads((folder / f"{contract_id}.json").read_text(encoding="utf-8"))
    return [{"clause_id": r["clause_id"], "start": r["start"], "end": r["end"]} for r in data["records"]
            if clause_type in r["labels"]]


def best(probs: np.ndarray, spans: list[tuple[int, int]], rows: list[int]) -> dict | None:
    if not rows:
        return None
    i = max(rows, key=lambda k: probs[k])
    return {"score": float(probs[i]), "start": spans[i][0], "end": spans[i][1]}


def close(score: float | None, threshold: float) -> bool:
    return score is not None and threshold - CLOSE <= score < threshold


def analyse(bundle: dict, contracts: list[dict], folder: Path, types: tuple[str, ...] = TYPES) -> dict:
    scores, _ = score_classifier(bundle, contracts)
    out: dict = {}
    for t in types:
        j = bundle["types"].index(t)
        threshold, top_k = bundle["settings"][t]
        rows = []
        for c, s in zip(contracts, scores):
            if t not in c["gold"]:
                continue
            spans = passages(c["text"])
            probs = probabilities(bundle, [c["text"][a:b] for a, b in spans])[:, j]
            on_label = [i for i, sp in enumerate(spans) if any(_overlaps(sp, g) for g in c["gold"][t])]
            overall, labelled = best(probs, spans, list(range(len(spans)))), best(probs, spans, on_label)
            rows.append({"contract_id": c["title"], "labelled_clauses": labelled_clauses(folder, c["title"], t),
                         "found": bool(s[t]["found"]), "best": overall, "best_on_labelled_clause": labelled,
                         "passages_over_threshold": int((probs >= threshold).sum())})
        missed = [r for r in rows if not r["found"]]
        out[t] = {"threshold": float(threshold), "top_k": int(top_k), "contracts": rows,
                  "summary": {"contracts_with_label": len(rows), "found": len(rows) - len(missed), "missed": len(missed),
                              "missed_close": sum(close(r["best"]["score"] if r["best"] else None, threshold)
                                                  for r in missed),
                              "missed_close_on_labelled_clause": sum(
                                  close(r["best_on_labelled_clause"]["score"] if r["best_on_labelled_clause"] else None,
                                        threshold) for r in missed),
                              "missed_with_a_passage_over_threshold": sum(r["passages_over_threshold"] > 0
                                                                          for r in missed)}}
    return out


def _score(b: dict | None) -> str:
    return "-" if b is None else f"{b['score']:.3f} ({b['start']}-{b['end']})"


def report(result: dict) -> str:
    lines = ["# Transfer failures: Exclusivity, Cap On Liability, Insurance", "",
             "CUAD-trained classifier on the InContract contracts whose adjudicated labels have the type; model, "
             "thresholds and finding rule as in transfer_eval.py, nothing tuned. Scores are the classifier's "
             f"probability for the type. A miss came close if its best score is at most {CLOSE} below the threshold.",
             "", "| Type | Threshold | top_k | Contracts with label | Found | Missed | Missed, close (best in contract) "
             "| Missed, close (best on a labelled clause) | Missed with a passage over the threshold elsewhere |",
             "|---|---|---|---|---|---|---|---|---|"]
    for t, r in result.items():
        s = r["summary"]
        lines.append(f"| {t} | {r['threshold']} | {r['top_k']} | {s['contracts_with_label']} | {s['found']} "
                     f"| {s['missed']} | {s['missed_close']} | {s['missed_close_on_labelled_clause']} "
                     f"| {s['missed_with_a_passage_over_threshold']} |")
    for t, r in result.items():
        lines += ["", f"## {t} (threshold {r['threshold']}, top_k {r['top_k']})", "",
                  "| Contract | Labelled clauses | Found | Best score in contract (passage) "
                  "| Best score on a labelled clause (passage) | Passages over threshold |",
                  "|---|---|---|---|---|---|"]
        for row in r["contracts"]:
            ids = "; ".join(f"{x['clause_id']} ({x['start']}-{x['end']})" for x in row["labelled_clauses"])
            lines.append(f"| {row['contract_id']} | {ids} | {'yes' if row['found'] else 'no'} | {_score(row['best'])} "
                         f"| {_score(row['best_on_labelled_clause'])} | {row['passages_over_threshold']} |")
    return "\n".join(lines) + "\n"


def private_report(result: dict, contracts: list[dict]) -> str:
    texts = {c["title"]: c["text"] for c in contracts}
    lines = ["# PRIVATE: transfer failures with clause text (git-ignored)", ""]
    for t, r in result.items():
        lines += [f"## {t} (threshold {r['threshold']})", ""]
        for row in r["contracts"]:
            text = texts[row["contract_id"]]
            lines += [f"### {row['contract_id']}: {'found' if row['found'] else 'missed'}", ""]
            for x in row["labelled_clauses"]:
                lines += [f"Labelled {x['clause_id']}:", "", "```", text[x["start"]:x["end"]], "```", ""]
            for name, b in (("Best passage in contract", row["best"]),
                            ("Best passage on a labelled clause", row["best_on_labelled_clause"])):
                if b:
                    lines += [f"{name} (score {b['score']:.3f}):", "", "```", text[b["start"]:b["end"]], "```", ""]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path, nargs="?", default=ADJUDICATED)
    args = parser.parse_args()
    out = run_dir()
    try:
        contracts = load_annotations(args.folder)
        bundle = joblib.load(MODEL_FILE)
        result = analyse(bundle, contracts, args.folder)
        text = report(result)
        record = {"model_sha256": sha256(MODEL_FILE), "labels": "adjudicated", "close": CLOSE,
                  "input_sha256": {f.name: sha256(f) for f in sorted(args.folder.glob("*.json"))}, "types": result}
        check_no_text([{"contract_id": "transfer_failures", "text": text}, {"contract_id": "transfer_failures", **record}],
                      {c["title"]: c["text"] for c in contracts})
    except ValueError as error:
        sys.exit(f"Error: {error}")
    (out / "transfer_failures.json").write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    (out / "transfer_failures.md").write_text(text, encoding="utf-8")
    PRIVATE.write_text(private_report(result, contracts), encoding="utf-8")
    print(text)
    print(f"Private copy with clause text: {PRIVATE}")


if __name__ == "__main__":
    main()
