"""Write the committed independent annotation datasets from the frozen ones: offsets and labels only, no contract text.

Run from backend/:

    venv/bin/python ../research/annotation/export_dataset.py --frozen ../research/corpus/raw/annotations/frozen_2026-12-24

For each annotator writes research/corpus/annotations/annotator_<n>/<contract_id>.json with contract_id, text_sha256,
text_length (characters) and records of clause_id, start, end, labels, confidence and ambiguous. text,
justification and ambiguity_reason are left out, because they quote the contract; they stay in the frozen files under
the git-ignored research/corpus/raw/. Before anything is written, every output is scanned with strip_ls_export's
check: if any 30 characters in a row from any contract appear in it, nothing is written. Existing files are not
replaced: an existing file that is byte-identical to the new output is left as it is (so a later freeze that adds
contracts writes only the new ones); if any existing file differs, nothing is written.
"""

import argparse
import sys
from pathlib import Path

from annotation_common import ANNOTATORS, RAW_DIR, read_contract, sha256_text
from common import CORPUS
from strip_ls_export import check_no_text, serialise
from validate import read_records

OUT = CORPUS / "annotations"
KEPT = ("clause_id", "start", "end", "labels", "confidence", "ambiguous")


def dataset(contract_id: str, records: list[dict], text: str) -> dict:
    return {"contract_id": contract_id, "text_sha256": sha256_text(text), "text_length": len(text),
            "records": [{k: r[k] for k in KEPT} for r in records]}


def export(frozen: Path, out: Path = OUT, raw_dir: Path = RAW_DIR) -> list[Path]:
    planned: dict[Path, dict] = {}
    sources: dict[str, str] = {}
    for n in ANNOTATORS:
        for path in sorted((frozen / f"annotator_{n}").glob("*.jsonl")):
            if path.name == "runlog.jsonl":
                continue
            cid = path.stem
            text = read_contract(cid, raw_dir)
            sources[cid] = text
            planned[out / f"annotator_{n}" / f"{cid}.json"] = dataset(cid, read_records(path), text)
    if not planned:
        sys.exit(f"No frozen datasets in {frozen}")
    differing = [str(p) for p, r in planned.items() if p.exists() and p.read_text(encoding="utf-8") != serialise(r)]
    if differing:
        sys.exit(f"Not replacing existing files that differ: {differing[:3]}{' ...' if len(differing) > 3 else ''}")
    new = {p: r for p, r in planned.items() if not p.exists()}
    check_no_text(list(planned.values()), sources)  # raises before anything is written
    for path, record in new.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(serialise(record), encoding="utf-8")
    return list(new)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--frozen", type=Path, required=True)
    args = parser.parse_args()
    try:
        paths = export(args.frozen)
    except ValueError as error:
        sys.exit(f"Error: {error}")
    print(f"Wrote {len(paths)} files to {OUT}")


if __name__ == "__main__":
    main()
