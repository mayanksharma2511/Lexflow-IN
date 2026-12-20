"""Cohen's kappa between two annotators, from two Label Studio JSON exports of the same contracts.

Run from backend/ through record_run.py:

    ... -- python ../research/scripts/kappa.py FIRST.json SECOND.json --unit contract

--unit is what both annotators judge, yes or no, for each clause type:

- contract: does the contract contain the clause type?
- passage: is this passage (roughly a sentence) labelled with the clause type? Passages are split and matched to
  labels as in the CUAD classifier's training.

The team has not yet chosen the unit (annotation guide, section 5, question 7), so there is no default. Choose it
before looking at any result.

Kappa is undefined when both annotators gave every item the same single answer, e.g. neither ever used the type. It
is then reported as undefined, not as 0 or 1.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from common import incontract_types, load_export, require_in_corpus, run_dir, sha256

from app.services.ai.clause_classifier import passages
from evaluation.cuad_eval import _overlaps


def cohen_kappa(a: np.ndarray, b: np.ndarray) -> float | None:
    """Kappa for two yes/no vectors, or None if undefined."""
    observed = float(np.mean(a == b))
    pa, pb = float(np.mean(a)), float(np.mean(b))
    expected = pa * pb + (1 - pa) * (1 - pb)
    return None if np.isclose(expected, 1.0) else (observed - expected) / (1 - expected)


def decisions(contract: dict, types: list[str], unit: str) -> np.ndarray:
    """Items x types, True where the annotator used the type."""
    gold = contract["gold"]
    if unit == "contract":
        return np.array([[t in gold for t in types]])
    return np.array([[any(_overlaps(p, g) for g in gold.get(t, [])) for t in types] for p in passages(contract["text"])])


def agreement(first: list[dict], second: list[dict], unit: str) -> dict:
    one, two = ({c["title"]: c for c in x} for x in (first, second))
    if one.keys() != two.keys():
        raise ValueError(f"The exports have different contracts: {sorted(one.keys() ^ two.keys())}")
    changed = [i for i in one if one[i]["text"] != two[i]["text"]]
    if changed:
        raise ValueError(f"The exports have different text for: {changed}")
    types = incontract_types()
    ids = sorted(one)
    a = np.vstack([decisions(one[i], types, unit) for i in ids])
    b = np.vstack([decisions(two[i], types, unit) for i in ids])

    def row(x: np.ndarray, y: np.ndarray) -> dict:
        return {"items": int(x.size), "first_yes": int(x.sum()), "second_yes": int(y.sum()), "both_yes": int((x & y).sum()),
                "agreement": float(np.mean(x == y)), "kappa": cohen_kappa(x, y)}

    by_type = {t: row(a[:, j], b[:, j]) for j, t in enumerate(types)}
    defined = [r["kappa"] for r in by_type.values() if r["kappa"] is not None]
    return {"unit": unit, "contracts": len(ids), "overall_pooled": row(a.ravel(), b.ravel()),
            "mean_over_types": float(np.mean(defined)) if defined else None, "types_with_defined_kappa": len(defined),
            "by_type": by_type}


def report(result: dict) -> str:
    def line(name: str, r: dict) -> str:
        k = "undefined" if r["kappa"] is None else f"{r['kappa']:.2f}"
        return (f"| {name} | {r['items']} | {r['first_yes']} | {r['second_yes']} | {r['both_yes']} "
                f"| {100 * r['agreement']:.0f}% | {k} |")

    mean = result["mean_over_types"]
    return "\n".join([
        "# Inter-annotator agreement", "",
        f"{result['contracts']} contracts labelled by both annotators. Unit: {result['unit']} and clause type.", "",
        "| Clause type | Items | First: yes | Second: yes | Both: yes | Agreement | Cohen's kappa |", "|---|---|---|---|---|---|---|",
        line("All types pooled", result["overall_pooled"]), *(line(t, r) for t, r in result["by_type"].items()), "",
        f"Mean kappa over the {result['types_with_defined_kappa']} types where it is defined: "
        + ("undefined" if mean is None else f"{mean:.2f}"), ""])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("--unit", choices=["contract", "passage"], required=True)
    args = parser.parse_args()
    out = run_dir()
    if sha256(args.first) == sha256(args.second):
        parser.error("both exports are the same file")
    first, second = load_export(args.first), load_export(args.second)
    require_in_corpus(first + second)
    result = agreement(first, second, args.unit)
    result["export_sha256"] = [sha256(args.first), sha256(args.second)]
    (out / "kappa.json").write_text(json.dumps(result, indent=2) + "\n")
    (out / "kappa.md").write_text(report(result))
    print(report(result))


if __name__ == "__main__":
    main()
