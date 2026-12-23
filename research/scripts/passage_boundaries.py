"""Write where each labelled contract's passages start and end, without any text, so that kappa per passage can be
computed from committed files.

Run from backend/, after strip_ls_export.py:

    venv/bin/python ../research/scripts/passage_boundaries.py [CONTRACT_ID ...] [--spans-dir DIR] [--raw-dir DIR]

Without contract IDs, does every contract in --spans-dir (default research/corpus/spans/). Reads the private text from
--raw-dir, stops if it is not the text that was labelled (length and SHA-256), and writes
{contract_id, text_sha256, passages: [{start, end}]} to --out (default research/corpus/passages/).

The one rule for passages is passages() in backend/app/services/ai/clause_classifier.py, which the CUAD classifier
also uses:

1. Break the text at blank lines, and at white space that follows . ; or : and comes before a capital letter (A-Z), a
   digit, a quotation mark (" or ') or an opening bracket.
2. Join any piece shorter than 40 characters, such as a heading, to the piece after it. A short piece at the very end
   is its own passage.

These are roughly sentences, not exactly: "Rs. 500", for example, is a break. White space between passages belongs to
no passage.
"""

import argparse
import sys
from pathlib import Path

from common import CORPUS, REPO, require_in_corpus
from strip_ls_export import RAW_DIR, SPANS_DIR, checked_text, serialise, text_hash

from app.services.ai.clause_classifier import passages

PASSAGES_DIR = CORPUS / "passages"


def boundaries(contract_id: str, raw_dir: Path, spans_dir: Path) -> dict:
    text, record = checked_text(contract_id, raw_dir, spans_dir)
    return {"contract_id": contract_id, "text_sha256": record["text_sha256"],
            "passages": [{"start": s, "end": e} for s, e in passages(text)]}


def clause_list(contract_id: str, text: str) -> dict:
    """The clauses a contract is annotated in, for the annotation exercises: the same passages as boundaries(), numbered
    <contract_id>-P001, P002, ..., with offsets only and no text."""
    return {"contract_id": contract_id, "text_sha256": text_hash(text),
            "clauses": [{"clause_id": f"{contract_id}-P{i:03d}", "start": s, "end": e}
                        for i, (s, e) in enumerate(passages(text), start=1)]}


def write_boundaries(contract_ids: list[str], raw_dir: Path, spans_dir: Path, out: Path) -> list[Path]:
    ids = contract_ids or sorted(p.stem for p in spans_dir.glob("*.json"))
    if not ids:
        raise ValueError(f"No label files in {spans_dir}")
    if out.resolve().is_relative_to(REPO):
        require_in_corpus([{"title": i} for i in ids])
    records = [boundaries(i, raw_dir, spans_dir) for i in ids]  # all are checked before any is written
    out.mkdir(parents=True, exist_ok=True)
    paths = [out / f"{i}.json" for i in ids]
    for path, record in zip(paths, records):
        path.write_text(serialise(record), encoding="utf-8")
    return paths


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("contract_ids", nargs="*", metavar="CONTRACT_ID")
    parser.add_argument("--raw-dir", type=Path, default=RAW_DIR)
    parser.add_argument("--spans-dir", type=Path, default=SPANS_DIR)
    parser.add_argument("--out", type=Path, default=PASSAGES_DIR)
    args = parser.parse_args()
    try:
        paths = write_boundaries(args.contract_ids, args.raw_dir, args.spans_dir, args.out)
    except ValueError as error:
        sys.exit(f"Error: {error}")
    print(f"Wrote {len(paths)} passage file(s) to {args.out}")


if __name__ == "__main__":
    main()
