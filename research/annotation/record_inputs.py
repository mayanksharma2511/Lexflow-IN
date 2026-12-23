"""Re-record inputs.json: the SHA-256 of every fixed input, with the model, effort, batch size and retries.

Run from backend/, after any change to a fixed input (and only before a run, never to cover a change made during one):

    venv/bin/python ../research/annotation/record_inputs.py
"""

import json
from datetime import datetime, timedelta, timezone

from annotation_common import INPUTS, fixed_inputs, sha256_file
from build_prompt import guide_version
from common import REPO
from run_annotator import BATCH_SIZE, EFFORT, MAX_RETRIES, MODEL


def main() -> None:
    files = fixed_inputs()
    record = {
        "recorded": datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%d %b %Y %H:%M IST"),
        "guide_version": guide_version(files["annotation_guide"].read_text(encoding="utf-8")),
        "annotators": ["Annotator 1", "Annotator 2"],
        "method": "Two independent runs of the same named language model, one fresh tool-free session per contract "
                  "(or per batch of clauses), same prompt for both (CLAUDE.md rule 1 exception, 24 Dec 2026).",
        "model": MODEL, "effort": EFFORT, "batch_size": BATCH_SIZE, "max_retries": MAX_RETRIES,
        "files": {k: {"path": str(p.relative_to(REPO)), "sha256": sha256_file(p)} for k, p in files.items()},
    }
    INPUTS.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(record, indent=1))


if __name__ == "__main__":
    main()
