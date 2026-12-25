"""Freeze the two complete independent annotation datasets: copy them, write a manifest, make everything read-only.

Run from backend/:

    venv/bin/python ../research/annotation/freeze.py --dest ../research/corpus/raw/annotations/frozen_2026-12-24

Stops unless every contract at anonymised = yes has a complete, valid <contract_id>.jsonl from both annotators.
Copies annotator_<n>/<contract_id>.jsonl and runlog.jsonl to DEST/annotator_<n>/ and writes DEST/manifest.json: the
file list with SHA-256 and record counts, the inputs.json and prompt hashes, the model ID, the run ID of each
contract's successful run and the git commit. Files become read-only (0444) and folders 0555. Frozen files are never
edited; a second freeze into the same DEST is refused.

With --previous OLD_DEST (an earlier freeze), every contract file of the earlier freeze must be byte-identical in the
new one (same SHA-256), or nothing is frozen; the manifest records the earlier manifest's SHA-256 and those contracts.
The earlier freeze is only read.
"""

import argparse
import json
import shutil
import stat
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from annotation_common import (
    ANNOTATIONS,
    ANNOTATORS,
    INPUTS,
    PROMPT_TEMPLATE,
    RAW_DIR,
    annotator_dir,
    clauses_for,
    label_names,
    read_contract,
    sha256_file,
)
from common import REPO, anonymised_ids
from run_annotator import is_complete
from validate import read_records

IST = timezone(timedelta(hours=5, minutes=30))


def successful_runs(runlog: Path) -> dict[str, str]:
    """Contract ID -> run ID of its last run whose every batch ended ok."""
    entries = [json.loads(line) for line in runlog.read_text(encoding="utf-8").splitlines() if line.strip()]
    runs: dict[tuple[str, str], dict] = {}
    for e in entries:
        runs.setdefault((e["contract_id"], e["run_id"]), {})[e["batch"]] = (e["status"], e["batches"])
    found = {}
    for (contract_id, run_id), batches in runs.items():
        total = next(iter(batches.values()))[1]
        if len(batches) == total and all(s == "ok" for s, _ in batches.values()):
            found[contract_id] = run_id
    return found


def unchanged_since(previous: Path, root: Path) -> list[str]:
    """The contracts of an earlier freeze, after checking that their files are unchanged in the annotator folders."""
    old = json.loads((previous / "manifest.json").read_text(encoding="utf-8"))
    changed = []
    for n in ANNOTATORS:
        for f in old["annotators"][f"Annotator {n}"]["files"]:
            name = f["file"].split("/", 1)[1]
            if name != "runlog.jsonl" and sha256_file(annotator_dir(n, root) / name) != f["sha256"]:
                changed.append(f["file"])
    if changed:
        sys.exit("Changed since the earlier freeze, nothing frozen: " + ", ".join(changed))
    return list(old["contracts"])


def freeze(dest: Path, root: Path = ANNOTATIONS, contract_ids: list[str] | None = None, raw_dir: Path = RAW_DIR,
           previous: Path | None = None) -> dict:
    if dest.exists():
        sys.exit(f"{dest} exists; frozen datasets are never changed")
    kept = unchanged_since(previous, root) if previous else []
    ids = sorted(contract_ids or anonymised_ids())
    names = label_names()
    problems = []
    for n in ANNOTATORS:
        for cid in ids:
            path = annotator_dir(n, root) / f"{cid}.jsonl"
            text = read_contract(cid, raw_dir)
            if not path.exists() or not is_complete(path, cid, text, clauses_for(cid, text, root), names):
                problems.append(f"Annotator {n}: {cid}")
    if problems:
        sys.exit("Not complete, nothing frozen: " + ", ".join(problems))
    manifest: dict = {
        "frozen_at": datetime.now(IST).isoformat(timespec="seconds"),
        "git_commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True).stdout.strip(),
        "inputs_json_sha256": sha256_file(INPUTS), "prompt_template_sha256": sha256_file(PROMPT_TEMPLATE),
        "model": json.loads(INPUTS.read_text(encoding="utf-8"))["model"], "contracts": ids, "annotators": {}}
    if previous:
        missing = sorted(set(kept) - set(ids))
        if missing:
            sys.exit(f"Contracts of the earlier freeze are missing: {missing}")
        manifest["previous_freeze"] = {"folder": previous.name, "manifest_sha256": sha256_file(previous / "manifest.json"),
                                       "unchanged_contracts": kept}
    for n in ANNOTATORS:
        src, out = annotator_dir(n, root), dest / f"annotator_{n}"
        out.mkdir(parents=True)
        runs = successful_runs(src / "runlog.jsonl")
        files = []
        for name in [f"{cid}.jsonl" for cid in ids] + ["runlog.jsonl"]:
            shutil.copy2(src / name, out / name)
            entry: dict[str, Any] = {"file": f"annotator_{n}/{name}", "sha256": sha256_file(out / name)}
            if name != "runlog.jsonl":
                entry["records"] = len(read_records(out / name))
                entry["run_id"] = runs[name[:-len(".jsonl")]]
            files.append(entry)
        manifest["annotators"][f"Annotator {n}"] = {
            "files": files, "records": sum(f.get("records", 0) for f in files)}
    (dest / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    for path in sorted(dest.rglob("*"), key=lambda p: len(p.parts), reverse=True):
        path.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH | (stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH
                                                                  if path.is_dir() else 0))
    dest.chmod(0o555)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dest", type=Path, required=True)
    parser.add_argument("--previous", type=Path, help="an earlier freeze whose contract files must be unchanged")
    args = parser.parse_args()
    manifest = freeze(args.dest, previous=args.previous)
    print(json.dumps({k: v for k, v in manifest.items() if k != "annotators"}, indent=1))
    for name, a in manifest["annotators"].items():
        print(f"{name}: {len(a['files']) - 1} contracts, {a['records']} records")


if __name__ == "__main__":
    main()
