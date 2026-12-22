"""Recall of the CUAD-trained classifier per clause type, with bootstrap intervals over contracts.

Run from backend/ through record_run.py:

    ... -- python ../research/scripts/transfer_eval.py cuad                    # CUAD's test contracts
    ... -- python ../research/scripts/transfer_eval.py incontract EXPORT.json  # labelled Indian contracts

`incontract` also scores CUAD's test contracts and reports the difference (Indian minus CUAD).

A labelled clause type counts as found in a contract by the same rule as backend/evaluation/cuad_eval.py.
The classifier and its thresholds are used as trained on CUAD; nothing is tuned here. Types are grouped by
research/corpus/type_mapping.csv: shared types make up the main figure and are reported one by one, and
India-only types, which the classifier does not know, are only counted. The script refuses a mapping row whose
status is not shared, india_only or cuad_only.

Intervals are 95% percentile bootstrap intervals, resampling whole contracts. When every labelled clause is
found (or none is), the interval has zero width; that is a limit of the method, not certainty, and is marked.
"""

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
from common import load_export, load_mapping, require_in_corpus, run_dir, sha256

from app.services.ai.clause_classifier import MODEL_FILE
from evaluation.clause_classifier import score_classifier
from evaluation.cuad_eval import BOOTSTRAP_SAMPLES, SEED, load_contracts


def counts(scores: list[dict], types: list[str]) -> np.ndarray:
    """Contracts x (found, labelled), summed over the given types."""
    return np.array([[sum(s[t]["labelled"] and s[t]["found"] for t in types), sum(s[t]["labelled"] for t in types)]
                     for s in scores], dtype=int).reshape(-1, 2)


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
        result[name] = summarise(c)
        if baseline is not None:
            b = counts(baseline, types)
            result[name] |= {"cuad": summarise(b), "minus_cuad": difference(c, b)}
    return result


def _cell(r: dict) -> str:
    if r["recall"] is None:
        return "n/a (no labels)"
    low, high = r["ci95"]
    return f"{r['found']} of {r['labelled']}: {100 * r['recall']:.0f}% [{100 * low:.0f}, {100 * high:.0f}]" + (
        " (zero width)" if r["zero_width"] else "")


def report(title: str, n: int, results: dict, india: dict[str, int] | None) -> str:
    compared = any("cuad" in r for r in results.values())
    lines = [f"# {title}", "", f"{n} contracts. Recall with 95% bootstrap intervals over contracts "
             f"({BOOTSTRAP_SAMPLES} samples, seed {SEED}).", "",
             "| Clause type | Mapping | Recall |" + (" CUAD test | Difference (points) |" if compared else ""),
             "|---|---|---|" + ("---|---|" if compared else "")]
    for name, r in results.items():
        line = f"| {name} | {'' if name.startswith('All') else 'shared'} | {_cell(r)} |"
        if compared:
            d = r["minus_cuad"]
            line += f" {_cell(r['cuad'])} | " + (
                f"{100 * d['difference']:+.0f} [{100 * d['ci95'][0]:+.0f}, {100 * d['ci95'][1]:+.0f}]" if d else "n/a") + " |"
        lines.append(line)
    if india is not None:
        lines += ["", "India-specific types (the CUAD classifier cannot find these):", "",
                  "| Clause type | Contracts with a label |", "|---|---|"] + [f"| {t} | {k} |" for t, k in india.items()]
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="target", required=True)
    sub.add_parser("cuad")
    sub.add_parser("incontract").add_argument("export", type=Path)
    args = parser.parse_args()
    out = run_dir()
    bundle = joblib.load(MODEL_FILE)
    cuad, _ = score_classifier(bundle, load_contracts())
    record: dict = {"target": args.target, "model_sha256": sha256(MODEL_FILE), "seed": SEED,
                    "bootstrap_samples": BOOTSTRAP_SAMPLES}
    if args.target == "cuad":
        n, india = len(cuad), None
        title = "Check of the transfer script on CUAD's test contracts (no Indian contracts)"
        results = evaluate(cuad, None)
    else:
        contracts = load_export(args.export)
        require_in_corpus(contracts)
        scores, _ = score_classifier(bundle, contracts)
        n, title = len(contracts), "CUAD-trained classifier on labelled Indian contracts"
        india = {t: sum(t in c["gold"] for c in contracts) for t in groups()["india"]}
        results = evaluate(scores, cuad)
        record |= {"export_sha256": sha256(args.export), "contract_ids": [c["title"] for c in contracts]}
    text = report(title, n, results, india)
    (out / "transfer.json").write_text(json.dumps(record | {"contracts": n, "results": results, "india_only": india},
                                                  indent=2) + "\n")
    (out / "transfer.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
