"""Recall of the CUAD-trained classifier per clause type, with bootstrap intervals over contracts.

Run from backend/ through record_run.py:

    ... -- python ../research/scripts/transfer_eval.py cuad                    # CUAD's test contracts
    ... -- python ../research/scripts/transfer_eval.py incontract EXPORT.json  # labelled Indian contracts
    ... -- python ../research/scripts/transfer_eval.py incontract-adjudicated [DIR] [--contracts ID,ID,...]

`incontract` and `incontract-adjudicated` also score CUAD's test contracts and report the difference (Indian minus
CUAD). `incontract-adjudicated` reads research/corpus/annotations/adjudicated/ (or DIR) with common.load_annotations,
also counts the labelled clauses per type (types with fewer than 5 are flagged), and runs CodeCarbon (offline, India's
grid) around the whole run; everything else is the same as `incontract`. With --contracts, only those contracts of
DIR are scored (e.g. the 23 contracts of an earlier study); an ID that is not in DIR stops the run.

A labelled clause type counts as found in a contract by the same rule as backend/evaluation/cuad_eval.py.
The classifier and its thresholds are used as trained on CUAD; nothing is tuned here. Types are grouped by
research/corpus/type_mapping.csv: shared types make up the main figure and are reported one by one, and
India-only types, which the classifier does not know, are only counted. The script refuses a mapping row whose
status is not shared, india_only or cuad_only.

Precision and F1 are also reported, at contract x type, for InContract and for CUAD: an item is predicted if the
classifier reports the type anywhere in the contract, and correct if the type is found there by the recall rule. So a
false positive is either a type predicted where the labels have none, or a type predicted where it is labelled but
no prediction matches a labelled clause; the two are counted separately. Precision = found / predicted, F1 = 2 x
found / (labelled + predicted).

Intervals are 95% percentile bootstrap intervals, resampling whole contracts. When every labelled clause is
found (or none is), the interval has zero width; that is a limit of the method, not certainty, and is marked.
"""

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
from codecarbon import OfflineEmissionsTracker
from common import ADJUDICATED, load_annotations, load_export, load_mapping, require_in_corpus, run_dir, sha256

from app.services.ai.clause_classifier import MODEL_FILE
from evaluation.clause_classifier import score_classifier
from evaluation.cuad_eval import BOOTSTRAP_SAMPLES, SEED, load_contracts


def counts(scores: list[dict], types: list[str]) -> np.ndarray:
    """Contracts x (found, labelled), summed over the given types."""
    return np.array([[sum(s[t]["labelled"] and s[t]["found"] for t in types), sum(s[t]["labelled"] for t in types)]
                     for s in scores], dtype=int).reshape(-1, 2)


def pf_counts(scores: list[dict], types: list[str]) -> np.ndarray:
    """Contracts x (found, labelled, predicted, predicted without a label), summed over the given types."""
    return np.array([[sum(s[t]["labelled"] and s[t]["found"] for t in types), sum(s[t]["labelled"] for t in types),
                      sum(s[t]["predicted"] > 0 for t in types),
                      sum(s[t]["predicted"] > 0 and not s[t]["labelled"] for t in types)] for s in scores],
                    dtype=int).reshape(-1, 4)


def precision_f1(c: np.ndarray) -> dict:
    """Precision and F1 with bootstrap intervals over contracts (the same resamples for both)."""
    found, labelled, predicted, unlabelled = (int(x) for x in c.sum(axis=0))
    totals = c[np.random.default_rng(SEED).integers(0, len(c), (BOOTSTRAP_SAMPLES, len(c)))].sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        p, f1 = totals[:, 0] / totals[:, 2], 2 * totals[:, 0] / (totals[:, 1] + totals[:, 2])
    out: dict = {"found": found, "labelled": labelled, "predicted": predicted, "false_positives": predicted - found,
                 "false_positives_without_label": unlabelled,
                 "false_positives_labelled_but_missed": predicted - found - unlabelled,
                 "precision": None, "precision_ci95": None, "f1": None, "f1_ci95": None}
    if predicted:
        out |= {"precision": found / predicted, "precision_ci95": _interval(p)}
    if labelled + predicted:
        out |= {"f1": 2 * found / (labelled + predicted), "f1_ci95": _interval(f1)}
    return out


def _resampled_recall(c: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """One recall per bootstrap sample; NaN where the sample has no labelled clause."""
    totals = c[rng.integers(0, len(c), (BOOTSTRAP_SAMPLES, len(c)))].sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        return totals[:, 0] / totals[:, 1]


def _interval(values: np.ndarray) -> list[float]:
    return [float(x) for x in np.quantile(values[~np.isnan(values)], [0.025, 0.975])]


def summarise(c: np.ndarray) -> dict:
    found, labelled = (int(x) for x in c.sum(axis=0))
    result: dict = {"contracts": len(c), "contracts_with_label": int((c[:, 1] > 0).sum()), "labelled": labelled,
              "found": found, "recall": None, "ci95": None, "zero_width": False}
    if labelled:
        low, high = _interval(_resampled_recall(c, np.random.default_rng(SEED)))
        result |= {"recall": found / labelled, "ci95": [low, high], "zero_width": low == high}
    return result


def difference(target: np.ndarray, baseline: np.ndarray) -> dict | None:
    """Target recall minus baseline recall. The two sets of contracts are resampled independently."""
    if not target[:, 1].sum() or not baseline[:, 1].sum():
        return None
    rng = np.random.default_rng(SEED)
    (tf, tl), (bf, bl) = target.sum(axis=0), baseline.sum(axis=0)
    diffs = _resampled_recall(target, rng) - _resampled_recall(baseline, rng)
    return {"difference": float(tf / tl - bf / bl), "ci95": _interval(diffs)}


STATUSES = ("shared", "india_only", "cuad_only")
FEW_CLAUSES = 5  # types with fewer labelled clauses than this are flagged


def groups() -> dict[str, list[str]]:
    mapping = load_mapping()
    unknown = sorted({r["status"] for r in mapping} - set(STATUSES))
    if unknown:
        raise ValueError(f"type_mapping.csv has a status this script does not handle: {', '.join(unknown)}")
    return {"shared": [r["incontract_type"] for r in mapping if r["status"] == "shared"],
            "india": [r["incontract_type"] for r in mapping if r["status"] == "india_only"]}


def evaluate(scores: list[dict], baseline: list[dict] | None) -> dict:
    g = groups()
    rows = {"All shared types": g["shared"]} | {t: [t] for t in g["shared"]}
    result = {}
    for name, types in rows.items():
        c = counts(scores, types)
        result[name] = summarise(c) | {"precision_f1": precision_f1(pf_counts(scores, types))}
        if baseline is not None:
            b = counts(baseline, types)
            result[name] |= {"cuad": summarise(b) | {"precision_f1": precision_f1(pf_counts(baseline, types))},
                             "minus_cuad": difference(c, b)}
    return result


def _cell(r: dict) -> str:
    if r["recall"] is None:
        return "n/a (no labels)"
    low, high = r["ci95"]
    return f"{r['found']} of {r['labelled']}: {100 * r['recall']:.0f}% [{100 * low:.0f}, {100 * high:.0f}]" + (
        " (zero width)" if r["zero_width"] else "")


def _ratio(q: dict, key: str) -> str:
    if q[key] is None:
        return "n/a"
    low, high = q[f"{key}_ci95"]
    return f"{100 * q[key]:.0f}% [{100 * low:.0f}, {100 * high:.0f}]"


def only(contracts: list[dict], ids: list[str] | None) -> list[dict]:
    """The contracts with the given IDs, in the folder's order; all of them without IDs."""
    if ids is None:
        return contracts
    missing = sorted(set(ids) - {c["title"] for c in contracts})
    if missing:
        raise ValueError(f"Not in the dataset: {', '.join(missing)}")
    return [c for c in contracts if c["title"] in set(ids)]


def clause_counts(contracts: list[dict], types: list[str]) -> dict[str, int]:
    """Labelled clauses (spans) per type, over all contracts."""
    return {t: sum(len(c["gold"].get(t, [])) for c in contracts) for t in types}


def report(title: str, n: int, results: dict, india: dict[str, int] | None, clauses: dict[str, int] | None = None,
           note: str = "") -> str:
    compared = any("cuad" in r for r in results.values())
    lines = [f"# {title}", "", f"{n} contracts. Recall with 95% bootstrap intervals over contracts "
             f"({BOOTSTRAP_SAMPLES} samples, seed {SEED})." + (f" {note}" if note else ""), "",
             "| Clause type | Mapping |" + (" Labelled clauses |" if clauses else "") + " Recall |"
             + (" CUAD test | Difference (points) |" if compared else ""),
             "|---|---|" + ("---|" if clauses else "") + "---|" + ("---|---|" if compared else "")]
    for name, r in results.items():
        line = f"| {name} | {'' if name.startswith('All') else 'shared'} |"
        if clauses:
            k = sum(clauses[t] for t in groups()["shared"]) if name.startswith("All") else clauses[name]
            line += f" {k}{' (fewer than 5)' if k < FEW_CLAUSES else ''} |"
        line += f" {_cell(r)} |"
        if compared:
            d = r["minus_cuad"]
            line += f" {_cell(r['cuad'])} | " + (
                f"{100 * d['difference']:+.0f} [{100 * d['ci95'][0]:+.0f}, {100 * d['ci95'][1]:+.0f}]" if d else "n/a") + " |"
        lines.append(line)
    lines += ["", "Precision and F1 at contract x type (predicted: the classifier reports the type in the contract; "
              "correct: found by the recall rule). False positives: without a label / labelled but missed.", "",
              "| Clause type | Predicted | Correct | False positives | Precision | F1 |"
              + (" CUAD precision | CUAD F1 |" if compared else ""),
              "|---|---|---|---|---|---|" + ("---|---|" if compared else "")]
    for name, r in results.items():
        q = r["precision_f1"]
        line = (f"| {name} | {q['predicted']} | {q['found']} | {q['false_positives_without_label']} / "
                f"{q['false_positives_labelled_but_missed']} | {_ratio(q, 'precision')} | {_ratio(q, 'f1')} |")
        if compared:
            line += f" {_ratio(r['cuad']['precision_f1'], 'precision')} | {_ratio(r['cuad']['precision_f1'], 'f1')} |"
        lines.append(line)
    if india is not None:
        lines += ["", "India-specific types (the CUAD classifier cannot find these):", "",
                  "| Clause type | Contracts with a label |" + (" Labelled clauses |" if clauses else ""),
                  "|---|---|" + ("---|" if clauses else "")]
        lines += [f"| {t} | {k} |" + (f" {clauses[t]} |" if clauses else "") for t, k in india.items()]
    if clauses:
        lines += ["", "Recall is per contract and type: a type counts as found in a contract by the rule of "
                  "backend/evaluation/cuad_eval.py, so \"x of y\" counts contracts. Labelled clauses are counted for "
                  "information; types with fewer than 5 are marked."]
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="target", required=True)
    sub.add_parser("cuad")
    sub.add_parser("incontract").add_argument("export", type=Path)
    adjudicated = sub.add_parser("incontract-adjudicated")
    adjudicated.add_argument("folder", type=Path, nargs="?", default=ADJUDICATED)
    adjudicated.add_argument("--contracts", type=lambda v: [x.strip() for x in v.split(",") if x.strip()])
    args = parser.parse_args()
    out = run_dir()
    if args.target == "incontract-adjudicated":
        tracker = OfflineEmissionsTracker(country_iso_code="IND", project_name="lexflow-transfer-incontract",
                                          output_dir=str(out), save_to_api=False)
        tracker.start()
        try:
            record, text = run(args, out)
        finally:
            emissions = tracker.stop()
        data = json.loads((out / "transfer.json").read_text())
        data["emissions_kg_co2eq"] = emissions
        (out / "transfer.json").write_text(json.dumps(data, indent=2) + "\n")
    else:
        record, text = run(args, out)
    print(text)


def run(args: argparse.Namespace, out: Path) -> tuple[dict, str]:
    bundle = joblib.load(MODEL_FILE)
    cuad, _ = score_classifier(bundle, load_contracts())
    record: dict = {"target": args.target, "model_sha256": sha256(MODEL_FILE), "seed": SEED,
                    "bootstrap_samples": BOOTSTRAP_SAMPLES}
    clauses: dict[str, int] | None = None
    note = ""
    if args.target == "cuad":
        n, india = len(cuad), None
        title = "Check of the transfer script on CUAD's test contracts (no Indian contracts)"
        results = evaluate(cuad, None)
    elif args.target == "incontract":
        contracts = load_export(args.export)
        require_in_corpus(contracts)
        scores, _ = score_classifier(bundle, contracts)
        n, title = len(contracts), "CUAD-trained classifier on labelled Indian contracts"
        india = {t: sum(t in c["gold"] for c in contracts) for t in groups()["india"]}
        results = evaluate(scores, cuad)
        record |= {"export_sha256": sha256(args.export), "contract_ids": [c["title"] for c in contracts]}
    else:
        contracts = only(load_annotations(args.folder), args.contracts)
        scores, _ = score_classifier(bundle, contracts)
        n = len(contracts)
        title = "CUAD-trained classifier on InContract, adjudicated labels"
        note = ("Labels: the adjudicated labels (research/corpus/annotations/adjudicated/). How they were made, and "
                "why scores against them are upper bounds, is in research/corpus/README.md, Adjudication.")
        india = {t: sum(t in c["gold"] for c in contracts) for t in groups()["india"]}
        clauses = clause_counts(contracts, [*groups()["shared"], *groups()["india"]])
        results = evaluate(scores, cuad)
        record |= {"labels": "adjudicated", "contract_ids": [c["title"] for c in contracts],
                   "input_sha256": {f"{c['title']}.json": sha256(args.folder / f"{c['title']}.json") for c in contracts},
                   "labelled_clauses": clauses}
    text = report(title, n, results, india, clauses, note)
    (out / "transfer.json").write_text(json.dumps(record | {"contracts": n, "results": results, "india_only": india},
                                                  indent=2) + "\n")
    (out / "transfer.md").write_text(text)
    return record, text


if __name__ == "__main__":
    main()
