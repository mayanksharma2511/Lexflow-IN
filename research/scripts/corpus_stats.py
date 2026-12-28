"""Corpus statistics for InContract: the cleared contracts and their words, clauses, kinds and sources.

Run from backend/ through record_run.py:

    ... -- python ../research/scripts/corpus_stats.py [ANNOTATION_DIR]

Contracts: the rows of sources.csv with anonymised = yes. For each one:

- words: the anonymised text (research/corpus/raw/anonymised/<contract_id>.txt) split on white space
  (Python's str.split() with no argument), so a word is any run of characters without white space; placeholders
  such as [NAME] count as one word each;
- clauses: the distinct clause IDs in the annotation file (default annotations/adjudicated/), whose text_sha256 and
  text_length must match the anonymised text;
- kind, document kind and source host from sources.csv.

Writes RUN_DIR/corpus_stats.json and .md (IDs and counts only, no text).
"""

import argparse
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

from common import ADJUDICATED, ANONYMISED, CORPUS, run_dir, sha256

WORD_METHOD = "str.split() on the anonymised text (runs of non-white-space characters)"


def cleared_rows(sources: Path) -> list[dict]:
    with sources.open(newline="", encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if r["anonymised"].strip().lower() == "yes"]


def contract_stats(row: dict, text_dir: Path, annotation_dir: Path) -> dict:
    contract_id = row["contract_id"]
    path = annotation_dir / f"{contract_id}.json"
    if not path.exists():
        raise ValueError(f"{contract_id}: no annotation file at {path}")
    text = (text_dir / f"{contract_id}.txt").read_bytes().decode("utf-8")
    d = json.loads(path.read_text(encoding="utf-8"))
    if hashlib.sha256(text.encode("utf-8")).hexdigest() != d["text_sha256"] or len(text) != d["text_length"]:
        raise ValueError(f"{contract_id}: the annotation file is for a different text than {text_dir}")
    return {"contract_id": contract_id, "kind": row["contract_type"], "doc_kind": row["doc_kind"],
            "source_host": urlparse(row["source"]).netloc, "words": len(text.split()),
            "clauses": len({r["clause_id"] for r in d["records"]})}


def summarise(per_contract: list[dict]) -> dict:
    def by(key: str) -> dict:
        counts = Counter(c[key] for c in per_contract)
        return {k: {"contracts": n, "words": sum(c["words"] for c in per_contract if c[key] == k),
                    "clauses": sum(c["clauses"] for c in per_contract if c[key] == k)}
                for k, n in sorted(counts.items(), key=lambda x: (-x[1], x[0]))}
    return {"contracts": len(per_contract), "words": sum(c["words"] for c in per_contract),
            "clauses": sum(c["clauses"] for c in per_contract), "word_method": WORD_METHOD,
            "by_kind": by("kind"), "by_doc_kind": by("doc_kind"), "by_source_host": by("source_host")}


def report(summary: dict, per_contract: list[dict]) -> str:
    lines = ["# InContract corpus statistics", "",
             f"Cleared contracts (sources.csv, anonymised = yes): {summary['contracts']}",
             f"Words: {summary['words']:,} ({summary['word_method']})",
             f"Clauses (distinct clause IDs in the annotation files): {summary['clauses']:,}", ""]
    for key, title in (("by_kind", "Contract kind"), ("by_doc_kind", "Document kind"),
                       ("by_source_host", "Source host")):
        lines += [f"## By {title.lower()}", "", f"| {title} | Contracts | Words | Clauses |", "|---|---|---|---|"]
        lines += [f"| {k} | {v['contracts']} | {v['words']:,} | {v['clauses']:,} |" for k, v in summary[key].items()]
        lines.append("")
    lines += ["## Per contract", "", "| Contract | Kind | Document kind | Source host | Words | Clauses |",
              "|---|---|---|---|---|---|"]
    lines += [f"| {c['contract_id']} | {c['kind']} | {c['doc_kind']} | {c['source_host']} | {c['words']:,} | "
              f"{c['clauses']:,} |" for c in per_contract]
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path, nargs="?", default=ADJUDICATED)
    args = parser.parse_args()
    out = run_dir()
    sources = CORPUS / "sources.csv"
    try:
        rows = cleared_rows(sources)
        if not rows:
            raise ValueError("sources.csv has no contract with anonymised = yes")
        per_contract = [contract_stats(r, ANONYMISED, args.folder) for r in rows]
    except (ValueError, OSError) as error:
        sys.exit(f"Error: {error}")
    summary = summarise(per_contract)
    record = {"sources_csv_sha256": sha256(sources), "annotation_dir": str(args.folder.resolve().relative_to(
        CORPUS.parents[1])), "input_sha256": {f.name: sha256(f) for f in sorted(args.folder.glob("*.json"))},
        **summary, "per_contract": per_contract}
    text = report(summary, per_contract)
    (out / "corpus_stats.json").write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    (out / "corpus_stats.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
