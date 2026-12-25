"""Shared by run_annotator.py and validate.py: paths, the fixed inputs, the clause lists and the isolation guard."""

import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))

from common import CORPUS  # noqa: E402  (also adds backend/ to the path)
from passage_boundaries import clause_list  # noqa: E402

RAW_DIR = CORPUS / "raw" / "anonymised"
ANNOTATIONS = CORPUS / "raw" / "annotations"  # git-ignored, under research/corpus/raw/
GUIDE = CORPUS / "annotation_guide.md"  # the current guide (v1.2 from 26 Dec 2026)
# The guide the prompt was built from: v1.1, a byte-identical copy kept when v1.2 was written. inputs.json records its
# SHA-256 (under the guide's original path), and the runner checks that hash, so the prompt stays tied to v1.1.
PROMPT_GUIDE = HERE / "annotation_guide_v1.1.md"
CONFIG = CORPUS / "label_studio_config.xml"
PROMPT_TEMPLATE = HERE / "prompt_template.md"
BATCH_CONTEXT = HERE / "batch_context.md"
SYSTEM_PROMPT = HERE / "system_prompt.txt"
RESPONSE_SCHEMA = HERE / "response_schema.json"
RECORD_SCHEMA = HERE / "schema.json"
INPUTS = HERE / "inputs.json"
ANNOTATORS = (1, 2)
FIELDS = ["contract_id", "clause_id", "start", "end", "text", "labels", "justification", "confidence", "ambiguous",
          "ambiguity_reason"]


class IsolationError(RuntimeError):
    """An annotator's run tried to touch the other annotator's folder."""


def annotator_dir(annotator: int, root: Path = ANNOTATIONS) -> Path:
    if annotator not in ANNOTATORS:
        raise ValueError(f"annotator must be 1 or 2, not {annotator}")
    return root / f"annotator_{annotator}"


def guard(path: Path, annotator: int, root: Path = ANNOTATIONS) -> Path:
    """Return the path if this annotator may read or write it; raise IsolationError if it is in another annotator's
    folder. Every file access of the runner and the validator goes through here."""
    resolved = path.resolve()
    for other in ANNOTATORS:
        if other != annotator and resolved.is_relative_to(annotator_dir(other, root).resolve()):
            raise IsolationError(f"Annotator {annotator} may not access {path} (Annotator {other}'s folder)")
    return path


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def label_names(config: Path = CONFIG) -> list[str]:
    """The 20 label names, in the order of label_studio_config.xml."""
    return re.findall(r'<Label value="([^"]+)"', config.read_text(encoding="utf-8"))


def read_contract(contract_id: str, raw_dir: Path = RAW_DIR) -> str:
    """The anonymised text, decoded from bytes so that offsets are not changed."""
    return (raw_dir / f"{contract_id}.txt").read_bytes().decode("utf-8")


def clauses_for(contract_id: str, text: str, root: Path = ANNOTATIONS) -> dict:
    """The shared clause list (offsets only), so both annotators get exactly the same clauses. Written once to
    <root>/passages/<contract_id>.json; afterwards it is read and must equal what passage_boundaries gives now."""
    path = root / "passages" / f"{contract_id}.json"
    expected = clause_list(contract_id, text)
    if path.exists():
        saved = json.loads(path.read_text(encoding="utf-8"))
        if saved != expected:
            raise ValueError(f"{path} does not match the current text or passage rule; the clauses would differ")
        return saved
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(expected, indent=1) + "\n", encoding="utf-8")
    return expected


def fixed_inputs() -> dict[str, Path]:
    return {"annotation_guide": PROMPT_GUIDE, "label_config": CONFIG, "prompt_template": PROMPT_TEMPLATE,
            "batch_context": BATCH_CONTEXT, "system_prompt": SYSTEM_PROMPT, "response_schema": RESPONSE_SCHEMA,
            "record_schema": RECORD_SCHEMA}


def check_fixed_inputs(inputs: Path = INPUTS) -> dict:
    """Stop if any fixed input differs from the SHA-256 recorded in inputs.json."""
    recorded = json.loads(inputs.read_text(encoding="utf-8"))
    for name, path in fixed_inputs().items():
        if sha256_file(path) != recorded["files"][name]["sha256"]:
            raise ValueError(f"{path.name} has changed since inputs.json was recorded; the inputs are fixed")
    return recorded
