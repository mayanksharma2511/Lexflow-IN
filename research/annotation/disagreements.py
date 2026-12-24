"""List where Annotator 1 and Annotator 2 differ, and every ambiguous clause, for adjudication. Changes no dataset.

Run from backend/ through record_run.py, on the two committed independent annotation datasets:

    ... -- python ../research/annotation/disagreements.py ANNOTATOR_1_DIR ANNOTATOR_2_DIR [--frozen DIR]

Writes RUN_DIR/disagreements.md (committed): first the clauses where the annotators differ on a type, then those
only marked ambiguous; in each part, per contract and clause, the clause types only one annotator gave, the
types both gave, each annotator's spans (offsets and labels) and who marked the clause ambiguous. It holds only IDs,
offsets and labels, and is scanned for contract text before it is written. With --frozen, also writes a private copy
with the clause text, justifications and ambiguity reasons to research/corpus/raw/annotations/disagreements_private.md
(git-ignored), for adjudication by Mayank and Pranshu. This lists disagreements; it does not adjudicate them.
"""

import argparse
import json
import sys
from pathlib import Path

from annotation_common import ANNOTATIONS, clauses_for, read_contract
from common import run_dir
from strip_ls_export import check_no_text
from validate import read_records

NAMES = ("Annotator 1", "Annotator 2")


def load(folder: Path) -> dict[str, dict]:
    return {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"))}


def by_clause(data: dict) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for r in data["records"]:
        out.setdefault(r["clause_id"], []).append(r)
    return out


def rows(one: dict, two: dict) -> list[dict]:
    """One row per clause that has a disagreement on any type or is ambiguous for either annotator."""
    if one.keys() != two.keys():
        raise ValueError(f"The datasets have different contracts: {sorted(one.keys() ^ two.keys())}")
    found = []
    for cid in sorted(one):
        a, b = by_clause(one[cid]), by_clause(two[cid])
        if a.keys() != b.keys():
            raise ValueError(f"{cid}: the datasets have different clause IDs")
        for clause in sorted(a):
            la = {x for r in a[clause] for x in r["labels"]}
            lb = {x for r in b[clause] for x in r["labels"]}
            amb = [n for n, recs in zip(NAMES, (a[clause], b[clause])) if any(r["ambiguous"] for r in recs)]
            if la != lb or amb:
                found.append({"contract_id": cid, "clause_id": clause, "only_1": sorted(la - lb), "only_2": sorted(lb - la),
                              "both": sorted(la & lb), "ambiguous": amb,
                              "spans_1": [(r["start"], r["end"], r["labels"]) for r in a[clause] if r["labels"]],
                              "spans_2": [(r["start"], r["end"], r["labels"]) for r in b[clause] if r["labels"]]})
    return found


def ordered(found: list[dict]) -> list[dict]:
    """The clauses where the annotators differ on a type first, then those that are only ambiguous."""
    return [r for r in found if r["only_1"] or r["only_2"]] + [r for r in found if not (r["only_1"] or r["only_2"])]


def spans(items: list) -> str:
    return "; ".join(f"{s}-{e}: {', '.join(labels)}" for s, e, labels in items) or "none"


def report(found: list[dict], contracts: int) -> str:
    differing = [r for r in found if r["only_1"] or r["only_2"]]
    lines = ["# Disagreements between Annotator 1 and Annotator 2", "",
             "For adjudication by Mayank and Pranshu. Nothing here is adjudicated, and neither dataset is changed. Only "
             "clause IDs, character offsets and labels are listed; the clause text is in a private copy.", "",
             f"- Contracts: {contracts}",
             f"- Clauses where the annotators differ on at least one type: {len(differing)}",
             f"- Clause-type disagreements (a type given by only one annotator): "
             f"{sum(len(r['only_1']) + len(r['only_2']) for r in found)}",
             f"- Clauses marked ambiguous by either annotator: {sum(1 for r in found if r['ambiguous'])} "
             f"(Annotator 1: {sum(1 for r in found if NAMES[0] in r['ambiguous'])}, "
             f"Annotator 2: {sum(1 for r in found if NAMES[1] in r['ambiguous'])})"]
    ambiguous_only = [r for r in found if not (r["only_1"] or r["only_2"])]
    for title, part in ((f"Part 1: clauses where the annotators differ on a type ({len(differing)})", differing),
                        (f"Part 2: clauses marked ambiguous, with no type difference ({len(ambiguous_only)})",
                         ambiguous_only)):
        lines += ["", f"## {title}"]
        for cid in sorted({r["contract_id"] for r in part}):
            lines += ["", f"### {cid}", "",
                      "| Clause | Only Annotator 1 | Only Annotator 2 | Both | Ambiguous | Annotator 1 spans "
                      "| Annotator 2 spans |",
                      "|---|---|---|---|---|---|---|"]
            for r in (x for x in part if x["contract_id"] == cid):
                lines.append(f"| {r['clause_id']} | {', '.join(r['only_1']) or '-'} | {', '.join(r['only_2']) or '-'} "
                             f"| {', '.join(r['both']) or '-'} | {', '.join(r['ambiguous']) or '-'} "
                             f"| {spans(r['spans_1'])} | {spans(r['spans_2'])} |")
    return "\n".join(lines) + "\n"


def private_report(found: list[dict], frozen: Path, root: Path = ANNOTATIONS) -> str:
    full = {n: {} for n in (1, 2)}  # type: dict[int, dict[str, list[dict]]]
    for n in (1, 2):
        for cid in {r["contract_id"] for r in found}:
            for rec in read_records(frozen / f"annotator_{n}" / f"{cid}.jsonl"):
                full[n].setdefault(rec["clause_id"], []).append(rec)
    lines = ["# PRIVATE: disagreements with clause text (git-ignored; for adjudication only)", ""]
    texts: dict[str, str] = {}
    for r in found:
        cid = r["contract_id"]
        text = texts.setdefault(cid, read_contract(cid))
        clause = next(c for c in clauses_for(cid, text, root)["clauses"] if c["clause_id"] == r["clause_id"])
        lines += [f"## {r['clause_id']}", "", "```", text[clause["start"]:clause["end"]], "```", "",
                  f"Only Annotator 1: {', '.join(r['only_1']) or '-'}; only Annotator 2: {', '.join(r['only_2']) or '-'}; "
                  f"both: {', '.join(r['both']) or '-'}; ambiguous: {', '.join(r['ambiguous']) or '-'}", ""]
        for n in (1, 2):
            for rec in full[n][r["clause_id"]]:
                lines.append(f"- Annotator {n} [{', '.join(rec['labels']) or 'no label'}] (confidence {rec['confidence']}): "
                             f"{rec['justification']}" + (f" Ambiguous: {rec['ambiguity_reason']}" if rec["ambiguous"] else ""))
        lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("first", type=Path, metavar="ANNOTATOR_1_DIR")
    parser.add_argument("second", type=Path, metavar="ANNOTATOR_2_DIR")
    parser.add_argument("--frozen", type=Path)
    args = parser.parse_args()
    out = run_dir()
    one, two = load(args.first), load(args.second)
    try:
        found = ordered(rows(one, two))
        text = report(found, len(one))
        check_no_text([{"contract_id": "disagreements", "text": text}], {cid: read_contract(cid) for cid in one})
    except ValueError as error:
        sys.exit(f"Error: {error}")
    (out / "disagreements.md").write_text(text, encoding="utf-8")
    (out / "disagreements.json").write_text(json.dumps(found, indent=1) + "\n", encoding="utf-8")
    if args.frozen:
        path = ANNOTATIONS / "disagreements_private.md"
        path.write_text(private_report(found, args.frozen), encoding="utf-8")
        print(f"Private copy with clause text: {path}")
    print(text.split("\n## ")[0])


if __name__ == "__main__":
    main()
