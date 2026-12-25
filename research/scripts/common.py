"""Shared by the research scripts: paths, the type mapping, and reading Label Studio exports."""

import csv
import hashlib
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CORPUS = REPO / "research" / "corpus"
sys.path.insert(0, str(REPO / "backend"))  # for "app" and "evaluation"

FIXTURE_KEY = "TEST_FIXTURE"  # set in the data of every made-up test task


def run_dir() -> Path:
    """The folder record_run.py made for this run. Results are only written through it."""
    if not os.environ.get("RUN_DIR"):
        sys.exit("Run this through research/scripts/record_run.py, so that the run is recorded.")
    return Path(os.environ["RUN_DIR"])


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_mapping() -> list[dict]:
    with (CORPUS / "type_mapping.csv").open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def incontract_types() -> list[str]:
    return [r["incontract_type"] for r in load_mapping() if r["incontract_type"]]


def anonymised_ids() -> set[str]:
    with (CORPUS / "sources.csv").open(newline="", encoding="utf-8") as f:
        return {r["contract_id"] for r in csv.DictReader(f) if r["anonymised"].strip().lower() == "yes"}


def require_in_corpus(contracts: list[dict]) -> None:
    missing = sorted({c["title"] for c in contracts} - anonymised_ids())
    if missing:
        sys.exit(f"Not in sources.csv with anonymised = yes: {', '.join(missing)}")


def _same_text(a: str, b: str) -> bool:
    return " ".join(a.replace("\\n", " ").split()) == " ".join(b.replace("\\n", " ").split())


ANONYMISED = CORPUS / "raw" / "anonymised"
ADJUDICATED = CORPUS / "annotations" / "adjudicated"


def load_annotations(folder: Path = ADJUDICATED, text_dir: Path = ANONYMISED) -> list[dict]:
    """Contracts from a committed, text-free annotation dataset (e.g. annotations/adjudicated/<contract_id>.json), in
    the form load_export returns: title (the contract ID), text (from the anonymised .txt) and gold (clause type ->
    labelled spans). Each file's text_sha256 and text_length must match the anonymised text.

    Every problem stops the script: nothing is skipped or repaired silently."""
    known = set(incontract_types())
    files = sorted(folder.glob("*.json"))
    if not files:
        raise ValueError(f"{folder} has no annotation files")
    data = [json.loads(f.read_text(encoding="utf-8")) for f in files]
    for f, d in zip(files, data):
        if d["contract_id"] != f.stem:
            raise ValueError(f"{f.name} is for contract {d['contract_id']}")
    require_in_corpus([{"title": d["contract_id"]} for d in data])
    contracts = []
    for d in data:
        contract_id = d["contract_id"]
        text = (text_dir / f"{contract_id}.txt").read_bytes().decode("utf-8")  # bytes, so offsets are not changed
        if hashlib.sha256(text.encode("utf-8")).hexdigest() != d["text_sha256"] or len(text) != d["text_length"]:
            raise ValueError(f"{contract_id}: the annotation file is for a different text than {text_dir}")
        gold: dict[str, set[tuple[int, int]]] = {}
        for r in d["records"]:
            start, end = int(r["start"]), int(r["end"])
            if not 0 <= start < end <= len(text):
                raise ValueError(f"{contract_id}: {r['clause_id']} {start}-{end} is outside the text")
            for label in r["labels"]:
                if label not in known:
                    raise ValueError(f"{contract_id}: unknown clause type {label!r}")
                gold.setdefault(label, set()).add((start, end))
        contracts.append({"title": contract_id, "text": text, "gold": {t: sorted(x) for t, x in gold.items()}})
    return contracts


def load_export(path: Path, allow_fixtures: bool = False) -> list[dict]:
    """Contracts from a Label Studio JSON export, in the form cuad_eval.load_contracts returns:
    title (the contract ID), text, and gold (clause type -> labelled spans).

    Every problem stops the script: nothing is skipped or repaired silently."""
    known = set(incontract_types())
    contracts = []
    seen = set()
    for task in json.loads(path.read_text(encoding="utf-8")):
        data = task["data"]
        contract_id, text = data["contract_id"], data["text"]
        if data.get(FIXTURE_KEY) and not allow_fixtures:
            raise ValueError(f"{contract_id} is a test fixture, not a contract")
        if contract_id in seen:
            raise ValueError(f"{contract_id} appears twice")
        seen.add(contract_id)
        annotations = [a for a in task.get("annotations", []) if not a.get("was_cancelled")]
        if len(annotations) != 1:
            raise ValueError(f"{contract_id} has {len(annotations)} annotations; expected exactly 1")
        gold: dict[str, set[tuple[int, int]]] = {}
        for item in annotations[0]["result"]:
            if item.get("type") != "labels":
                raise ValueError(f"{contract_id}: unexpected result type {item.get('type')!r}")
            value = item["value"]
            start, end = int(value["start"]), int(value["end"])
            if not 0 <= start < end <= len(text):
                raise ValueError(f"{contract_id}: label {start}-{end} is outside the text")
            # Label Studio counts in JavaScript characters, which can differ from Python's (e.g. emoji).
            if "text" in value and not _same_text(value["text"], text[start:end]):
                raise ValueError(f"{contract_id}: the text at {start}-{end} is not the text that was labelled")
            for label in value["labels"]:
                if label not in known:
                    raise ValueError(f"{contract_id}: unknown clause type {label!r}")
                gold.setdefault(label, set()).add((start, end))
        contracts.append({"title": contract_id, "text": text, "gold": {t: sorted(s) for t, s in gold.items()}})
    if not contracts:
        raise ValueError(f"{path} has no contracts")
    return contracts
