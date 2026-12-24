"""Cohen's kappa (inter-annotator agreement) between Annotator 1 and Annotator 2 on the same contracts, per clause type
and overall.

Run from backend/ through record_run.py. On the two committed independent annotation datasets (no contract text is
needed):

    ... -- python ../research/scripts/kappa.py annotations ANNOTATOR_1_DIR ANNOTATOR_2_DIR

Each DIR holds research/corpus/annotations/annotator_<n>/<contract_id>.json (export_dataset.py): contract_id,
text_sha256, text_length and records of clause_id, start, end, labels, confidence, ambiguous. Both datasets must
cover the same contracts, with the same text and the same clause IDs. The units are:

- clause (main unit, annotation guide section 5, question 7): clause_id x clause type; a clause has a type if any of
  its records carries that label;
- contract (secondary): does any clause of the contract have the type?

For these datasets the pooled kappa of each unit also gets a 95% bootstrap interval: the contracts are resampled with
replacement (2,000 resamples, seed 2027), the pooled kappa is recomputed on each resample, and the 2.5th and 97.5th
percentiles are reported. Resamples where kappa is undefined are counted and left out.

The older inputs, from Label Studio, are still read: on the stripped label files,

    ... -- python ../research/scripts/kappa.py stripped SPANS_DIR [SECOND_SPANS_DIR] [--passages-dir DIR]

or on two original Label Studio JSON exports:

    ... -- python ../research/scripts/kappa.py exports FIRST.json SECOND.json

SPANS_DIR holds files from strip_ls_export.py, and --passages-dir those from passage_boundaries.py. With one
SPANS_DIR, contracts with two annotators are used. With two, each holds one annotator's files, and contracts in both
are used. Contracts labelled by only one annotator are left out and listed.

For those two inputs, kappa is computed for two units. In each, both annotators answer yes or no for every item and
clause type:

- contract: does the contract contain the type?
- passage: does any labelled span of the type match the passage, i.e. overlap it by at least half of the shorter of the
  two? This is the CUAD evaluation's own function (_overlaps in backend/evaluation/cuad_eval.py). The rule for
  passages is in passage_boundaries.py.

Both are always reported. For these two inputs neither is marked as the primary one here.

Kappa is undefined when both annotators gave every item the same single answer, e.g. neither ever used the type. It
is then reported as undefined, not as 0 or 1.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from common import REPO, incontract_types, load_export, require_in_corpus, run_dir, sha256
from passage_boundaries import PASSAGES_DIR
from strip_ls_export import text_hash

from app.services.ai.clause_classifier import passages
from evaluation.cuad_eval import _overlaps

UNITS = ("contract", "passage")
ANNOTATION_UNITS = ("clause", "contract")  # main unit first
NAMES = ("Annotator 1", "Annotator 2")
BOOTSTRAP_RESAMPLES = 2000
BOOTSTRAP_SEED = 2027


# ----- Input: both paths give, per annotator, contract ID -> {text_sha256, passages, gold} -----

def from_exports(first: Path, second: Path, allow_fixtures: bool = False) -> tuple[dict, dict]:
    one, two = ({c["title"]: {"text_sha256": text_hash(c["text"]), "passages": passages(c["text"]), "gold": c["gold"]}
                 for c in load_export(path, allow_fixtures)} for path in (first, second))
    if one.keys() != two.keys():
        raise ValueError(f"The exports have different contracts: {sorted(one.keys() ^ two.keys())}")
    return one, two


def _read_dir(folder: Path) -> dict[str, dict]:
    records = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"))}
    if not records:
        raise ValueError(f"No label files in {folder}")
    for name, record in records.items():
        if record["contract_id"] != name:
            raise ValueError(f"{folder / name}.json is for contract {record['contract_id']}")
    return records


def from_stripped(spans_dirs: list[Path], passages_dir: Path) -> tuple[dict, dict, list[str]]:
    """The two annotators' labels, and the contracts left out because only one annotator labelled them."""
    folders = [_read_dir(d) for d in spans_dirs]
    if len(folders) == 2:
        for folder, records in zip(spans_dirs, folders):
            several = [i for i, r in records.items() if len(r["annotations"]) > 1]
            if several:
                raise ValueError(f"{folder} has more than one annotator for: {several}")
    one: dict[str, dict] = {}
    two: dict[str, dict] = {}
    left_out: list[str] = []
    pairs = set()
    for contract_id in sorted(set().union(*folders)):
        files = [f[contract_id] for f in folders if contract_id in f]
        entries = [a for r in files for a in r["annotations"]]
        if len(entries) < 2:
            left_out.append(contract_id)
            continue
        if len(entries) > 2:
            raise ValueError(f"{contract_id} has {len(entries)} annotators; kappa needs exactly 2")
        if all(entries[0][k] == entries[1][k] for k in ("annotator", "completed_at")):
            raise ValueError(f"{contract_id}: both folders hold the same annotation")
        pairs.add(tuple(a["annotator"] for a in entries))

        path = passages_dir / f"{contract_id}.json"
        if not path.exists():
            raise ValueError(f"{contract_id}: no passage file at {path}. Run passage_boundaries.py first.")
        split = json.loads(path.read_text(encoding="utf-8"))
        if {split["text_sha256"]} != {r["text_sha256"] for r in files}:
            raise ValueError(f"{contract_id}: the label and passage files are for different texts")
        for target, entry in zip((one, two), entries):
            gold: dict[str, list[tuple[int, int]]] = {}
            for s in entry["spans"]:
                gold.setdefault(s["label"], []).append((s["start"], s["end"]))
            target[contract_id] = {"text_sha256": split["text_sha256"], "gold": gold,
                                   "passages": [(p["start"], p["end"]) for p in split["passages"]]}
    if len(pairs) > 1:
        raise ValueError(f"Different pairs of annotators on different contracts: {sorted(pairs)}")
    return one, two, left_out


def from_annotations(dirs: list[Path]) -> tuple[dict, dict]:
    """The two independent annotation datasets, as contract ID -> {text_sha256, clause_labels: clause_id -> labels}."""
    one_files, two_files = (_read_dir(d) for d in dirs)
    if one_files.keys() != two_files.keys():
        raise ValueError(f"The datasets have different contracts: {sorted(one_files.keys() ^ two_files.keys())}")
    one: dict[str, dict] = {}
    two: dict[str, dict] = {}
    for contract_id in sorted(one_files):
        a, b = one_files[contract_id], two_files[contract_id]
        if (a["text_sha256"], a["text_length"]) != (b["text_sha256"], b["text_length"]):
            raise ValueError(f"{contract_id}: the two datasets are for different texts")
        for target, data in ((one, a), (two, b)):
            labels: dict[str, set[str]] = {}
            for r in data["records"]:
                labels.setdefault(r["clause_id"], set()).update(r["labels"])
            target[contract_id] = {"text_sha256": data["text_sha256"], "clause_labels": labels}
        if one[contract_id]["clause_labels"].keys() != two[contract_id]["clause_labels"].keys():
            raise ValueError(f"{contract_id}: the two datasets have different clause IDs")
    return one, two


# ----- Kappa -----

def cohen_kappa(a: np.ndarray, b: np.ndarray) -> float | None:
    """Kappa for two yes/no vectors, or None if undefined."""
    if (a.all() and b.all()) or not (a.any() or b.any()):
        return None
    pa, pb = float(np.mean(a)), float(np.mean(b))
    expected = pa * pb + (1 - pa) * (1 - pb)
    return (float(np.mean(a == b)) - expected) / (1 - expected)


def decisions(contract: dict, types: list[str], unit: str) -> np.ndarray:
    """Items x types, True where the annotator used the type."""
    if "clause_labels" in contract:  # an independent annotation dataset
        clauses = [contract["clause_labels"][c] for c in sorted(contract["clause_labels"])]
        if unit == "clause":
            return np.array([[t in labels for t in types] for labels in clauses], dtype=bool).reshape(-1, len(types))
        if unit == "contract":
            return np.array([[any(t in labels for labels in clauses) for t in types]])
        raise ValueError(f"unit {unit!r} is not defined for annotation datasets")
    gold = contract["gold"]
    if unit == "contract":
        return np.array([[bool(gold.get(t)) for t in types]])
    return np.array([[any(_overlaps(p, span) for span in gold.get(t, [])) for t in types]
                     for p in contract["passages"]], dtype=bool).reshape(-1, len(types))


def agreement(one: dict, two: dict, unit: str) -> dict:
    if not one:
        raise ValueError("No contract was labelled by both annotators")
    changed = [i for i in one if one[i]["text_sha256"] != two[i]["text_sha256"]]
    if changed:
        raise ValueError(f"The annotators labelled different text for: {changed}")
    types = incontract_types()
    ids = sorted(one)
    a = np.vstack([decisions(one[i], types, unit) for i in ids])
    b = np.vstack([decisions(two[i], types, unit) for i in ids])

    def row(x: np.ndarray, y: np.ndarray) -> dict:
        return {"items": int(x.size), "first_yes": int(x.sum()), "second_yes": int(y.sum()), "both_yes": int((x & y).sum()),
                "agreement": float(np.mean(x == y)), "kappa": cohen_kappa(x, y)}

    by_type = {t: row(a[:, j], b[:, j]) for j, t in enumerate(types)}
    defined = [r["kappa"] for r in by_type.values() if r["kappa"] is not None]
    return {"contracts": len(ids), "overall_pooled": row(a.ravel(), b.ravel()),
            "mean_over_types": float(np.mean(defined)) if defined else None, "types_with_defined_kappa": len(defined),
            "by_type": by_type}


def bootstrap_pooled(one: dict, two: dict, unit: str, resamples: int = BOOTSTRAP_RESAMPLES,
                     seed: int = BOOTSTRAP_SEED) -> dict:
    """95% percentile bootstrap interval for the pooled kappa, resampling contracts with replacement."""
    types = incontract_types()
    ids = sorted(one)
    pairs = [(decisions(one[i], types, unit).ravel(), decisions(two[i], types, unit).ravel()) for i in ids]
    rng = np.random.default_rng(seed)
    values: list[float] = []
    undefined = 0
    for _ in range(resamples):
        pick = rng.integers(0, len(ids), len(ids))
        k = cohen_kappa(np.concatenate([pairs[j][0] for j in pick]), np.concatenate([pairs[j][1] for j in pick]))
        if k is None:
            undefined += 1
        else:
            values.append(k)
    low, high = (float(x) for x in np.percentile(values, [2.5, 97.5])) if values else (None, None)
    return {"method": "percentile bootstrap, contracts resampled with replacement", "level": 0.95,
            "resamples": resamples, "seed": seed, "contracts": len(ids), "low": low, "high": high,
            "undefined_resamples": undefined}


def report(units: dict[str, dict], left_out: list[str], main_unit: str | None = None) -> str:
    def line(name: str, r: dict) -> str:
        k = "undefined" if r["kappa"] is None else f"{r['kappa']:.2f}"
        return (f"| {name} | {r['items']} | {r['first_yes']} | {r['second_yes']} | {r['both_yes']} "
                f"| {100 * r['agreement']:.0f}% | {k} |")

    lines = ["# Inter-annotator agreement", ""]
    if main_unit:
        others = ", ".join(u for u in units if u != main_unit)
        lines.append(f"{units['contract']['contracts']} contracts annotated by both {NAMES[0]} and {NAMES[1]} "
                     f"(independent annotation). Main unit: {main_unit} and clause type (annotation guide, section 5, "
                     f"question 7); secondary: {others} and clause type.")
    else:
        lines.append(f"{units['contract']['contracts']} contracts labelled by both annotators. Both units are reported; "
                     "neither is marked as primary here.")
    if left_out:
        lines += ["", f"Left out, labelled by only one annotator: {', '.join(left_out)}."]
    for unit, result in units.items():
        mean = result["mean_over_types"]
        lines += ["", f"## Unit: {unit} and clause type", "",
                  f"| Clause type | Items | {NAMES[0]}: yes | {NAMES[1]}: yes | Both: yes | Agreement | Cohen's kappa |",
                  "|---|---|---|---|---|---|---|",
                  line("All types pooled", result["overall_pooled"]),
                  *(line(t, r) for t, r in result["by_type"].items()), "",
                  f"Mean kappa over the {result['types_with_defined_kappa']} types where it is defined: "
                  + ("undefined" if mean is None else f"{mean:.2f}")]
        ci = result.get("overall_pooled_ci")
        if ci:
            interval = "undefined" if ci["low"] is None else f"{ci['low']:.2f} to {ci['high']:.2f}"
            lines += ["", f"Pooled kappa, 95% bootstrap interval: {interval} ({ci['resamples']} resamples of the "
                      f"{ci['contracts']} contracts with replacement, seed {ci['seed']}; "
                      f"{ci['undefined_resamples']} resamples with undefined kappa left out)."]
    return "\n".join(lines) + "\n"


def _name(path: Path) -> str:
    """The path within the repo, so that results do not contain the user's home folder."""
    path = path.resolve()
    return str(path.relative_to(REPO)) if path.is_relative_to(REPO) else path.name


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="source", required=True)
    stripped = sub.add_parser("stripped", help="committed label and passage files")
    stripped.add_argument("spans_dirs", nargs="+", type=Path, metavar="SPANS_DIR")
    stripped.add_argument("--passages-dir", type=Path, default=PASSAGES_DIR)
    annotations = sub.add_parser("annotations", help="the two committed independent annotation datasets")
    annotations.add_argument("first", type=Path, metavar="ANNOTATOR_1_DIR")
    annotations.add_argument("second", type=Path, metavar="ANNOTATOR_2_DIR")
    exports = sub.add_parser("exports", help="original Label Studio exports")
    exports.add_argument("first", type=Path)
    exports.add_argument("second", type=Path)
    args = parser.parse_args()
    out = run_dir()
    left_out: list[str] = []
    unit_names, main_unit = UNITS, None
    try:
        if args.source == "annotations":
            if args.first.resolve() == args.second.resolve():
                parser.error("give the two annotators' different folders")
            one, two = from_annotations([args.first, args.second])
            files = [d / f"{i}.json" for i in one for d in (args.first, args.second)]
            unit_names, main_unit = ANNOTATION_UNITS, "clause"
        elif args.source == "stripped":
            if len(args.spans_dirs) > 2 or len({d.resolve() for d in args.spans_dirs}) != len(args.spans_dirs):
                parser.error("give one SPANS_DIR, or two different ones")
            one, two, left_out = from_stripped(args.spans_dirs, args.passages_dir)
            files = [d / f"{i}.json" for i in one for d in (*args.spans_dirs, args.passages_dir)]
        else:
            if sha256(args.first) == sha256(args.second):
                parser.error("both exports are the same file")
            one, two = from_exports(args.first, args.second)
            files = [args.first, args.second]
        require_in_corpus([{"title": i} for i in one])
        units = {unit: agreement(one, two, unit) for unit in unit_names}
        if args.source == "annotations":
            for unit in unit_names:
                units[unit]["overall_pooled_ci"] = bootstrap_pooled(one, two, unit)
    except ValueError as error:
        sys.exit(f"Error: {error}")
    record = {"source": args.source, "annotators": list(NAMES), "main_unit": main_unit, "input_sha256": {_name(f): sha256(f) for f in files}, "contract_ids": sorted(one),
              "left_out": left_out, "units": units}
    (out / "kappa.json").write_text(json.dumps(record, indent=2) + "\n")
    text = report(units, left_out, main_unit)
    (out / "kappa.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
