"""Turn a Label Studio JSON export into label files that contain no contract text, so they can be committed.

Run from backend/:

    venv/bin/python ../research/scripts/strip_ls_export.py EXPORT.json [--raw-dir DIR] [--out DIR]

--raw-dir holds the anonymised text that was labelled, as <contract_id>.txt (default research/corpus/raw/anonymised/,
git-ignored). Writes <contract_id>.json to --out (default research/corpus/spans/) with:

- contract_id, text_sha256 (of the text in UTF-8) and text_length (in characters);
- spans: {start, end, label, annotator}, where annotator is the Label Studio user ID, never a name or email.

Only these fields are copied; everything else in the export is left out. Before anything is written, all output is
scanned: if any 30 characters in a row from any source text appear in it, nothing is written. Shorter pieces of text
are not detected by the scan. Skipped (cancelled) annotations are left out and reported.

load_spans(contract_id) puts the label text back, from the private text, after checking it is unchanged.
"""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from common import CORPUS, FIXTURE_KEY, REPO, _same_text, incontract_types, require_in_corpus

RAW_DIR = CORPUS / "raw" / "anonymised"
SPANS_DIR = CORPUS / "spans"
LEAK_CHARS = 30


def read_text(contract_id: str, raw_dir: Path) -> str:
    """The exact text: bytes are decoded directly, so that line endings and offsets are not changed."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", contract_id):  # also used as a file name
        raise ValueError(f"Invalid contract ID {contract_id!r}: use only letters, digits, - and _")
    path = raw_dir / f"{contract_id}.txt"
    if not path.exists():
        raise ValueError(f"{contract_id}: no private text at {path}")
    return path.read_bytes().decode("utf-8")


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def strip_task(task: dict, text: str) -> dict:
    """One contract's label file, built only from checked values."""
    contract_id = task["data"]["contract_id"]
    if task["data"]["text"] != text:
        raise ValueError(f"{contract_id}: the exported text differs from the private text, so offsets may be wrong")
    known = set(incontract_types())
    spans: list[dict] = []
    for annotation in task["annotations"]:
        if annotation.get("was_cancelled"):
            print(f"{contract_id}: left out a skipped annotation", file=sys.stderr)
            continue
        annotator = annotation.get("completed_by")
        if isinstance(annotator, dict):  # some exports give the user's details, including the email
            annotator = annotator.get("id")
        if not isinstance(annotator, int):
            raise ValueError(f"{contract_id}: an annotation has no annotator ID")
        before = len(spans)
        for item in annotation["result"]:
            if item.get("type") != "labels":  # e.g. free-text notes
                continue
            value = item["value"]
            start, end = int(value["start"]), int(value["end"])
            if not 0 <= start < end <= len(text):
                raise ValueError(f"{contract_id}: label {start}-{end} is outside the text")
            # Label Studio counts in JavaScript characters, which can differ from Python's (e.g. emoji).
            if "text" in value and not _same_text(value["text"], text[start:end]):
                raise ValueError(f"{contract_id}: the text at {start}-{end} is not the text that was labelled")
            for label in value["labels"]:
                if label not in known:
                    raise ValueError(f"{contract_id}: a label at {start}-{end} is not one of the 20 clause types")
                spans.append({"start": start, "end": end, "label": label, "annotator": annotator})
        if len(spans) == before:
            print(f"{contract_id}: annotator {annotator} labelled nothing, which the output cannot show", file=sys.stderr)
    spans.sort(key=lambda s: (s["annotator"], s["start"], s["end"], s["label"]))
    return {"contract_id": contract_id, "text_sha256": text_hash(text), "text_length": len(text), "spans": spans}


def _strings(value: object) -> list[str]:
    if isinstance(value, dict):
        return [s for k, v in value.items() for s in (str(k), *_strings(v))]
    if isinstance(value, list):
        return [s for v in value for s in _strings(v)]
    return [str(value)]


def _squash(text: str) -> str:
    return " ".join(text.replace("\\n", " ").split())


def check_no_text(records: list[dict], sources: dict[str, str]) -> None:
    """Stop if any LEAK_CHARS characters in a row from any source text are in any record.

    Looks at the file as written, at each value before JSON escaping, and at both with whitespace evened out."""
    windows: dict[str, str] = {}
    for record in records:
        for s in (serialise(record), *_strings(record)):
            for form in (s, _squash(s)):
                for i in range(len(form) - LEAK_CHARS + 1):
                    windows[form[i:i + LEAK_CHARS]] = record["contract_id"]
    for source_id, text in sources.items():
        for form in (text, _squash(text)):
            for i in range(len(form) - LEAK_CHARS + 1):
                output_id = windows.get(form[i:i + LEAK_CHARS])
                if output_id is not None:  # the message must not repeat the text
                    raise ValueError(f"Contract text from {source_id} found in the output for {output_id}. Nothing was written.")


def serialise(record: dict) -> str:
    return json.dumps(record, indent=1, ensure_ascii=False) + "\n"


def strip_export(export: Path, raw_dir: Path, out: Path, overwrite: bool = False) -> list[Path]:
    tasks = json.loads(export.read_text(encoding="utf-8"))
    if not tasks:
        raise ValueError(f"{export} has no contracts")
    if out.resolve().is_relative_to(REPO):
        if any(t["data"].get(FIXTURE_KEY) for t in tasks):
            raise ValueError("Test fixtures must not be written into the repo")
        require_in_corpus([{"title": t["data"]["contract_id"]} for t in tasks])
    sources: dict[str, str] = {}
    records = []
    for task in tasks:
        contract_id = task["data"]["contract_id"]
        if contract_id in sources:
            raise ValueError(f"{contract_id} appears twice in the export")
        sources[contract_id] = read_text(contract_id, raw_dir)
        records.append(strip_task(task, sources[contract_id]))
    check_no_text(records, sources)

    paths = [out / f"{r['contract_id']}.json" for r in records]
    existing = [p.name for p in paths if p.exists()]
    if existing and not overwrite:
        raise ValueError(f"Already in {out}: {', '.join(existing)}. Nothing was written. Use another --out for a second "
                         "annotator's export, or --overwrite to replace them.")
    out.mkdir(parents=True, exist_ok=True)
    for path, record in zip(paths, records):
        path.write_text(serialise(record), encoding="utf-8")
    return paths


def load_spans(contract_id: str, raw_dir: Path = RAW_DIR, spans_dir: Path = SPANS_DIR) -> list[dict]:
    """The contract's spans with their text, cut from the private text. Stops if that text has changed."""
    text = read_text(contract_id, raw_dir)
    record = json.loads((spans_dir / f"{contract_id}.json").read_text(encoding="utf-8"))
    if len(text) != record["text_length"]:
        raise ValueError(f"{contract_id}: the private text has {len(text)} characters, but {record['text_length']} were "
                         "labelled. It has changed, so the offsets cannot be trusted.")
    if text_hash(text) != record["text_sha256"]:
        raise ValueError(f"{contract_id}: the private text's SHA-256 does not match the labelled text. It has changed, "
                         "so the offsets cannot be trusted.")
    return [{**s, "text": text[s["start"]:s["end"]]} for s in record["spans"]]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("export", type=Path)
    parser.add_argument("--raw-dir", type=Path, default=RAW_DIR)
    parser.add_argument("--out", type=Path, default=SPANS_DIR)
    parser.add_argument("--overwrite", action="store_true", help="replace existing label files")
    args = parser.parse_args()
    try:
        paths = strip_export(args.export, args.raw_dir, args.out, args.overwrite)
    except ValueError as error:
        sys.exit(f"Error: {error}")
    print(f"Wrote {len(paths)} label file(s) to {args.out}")


if __name__ == "__main__":
    main()
