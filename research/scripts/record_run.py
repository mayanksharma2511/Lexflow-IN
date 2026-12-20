"""Run a command and record what produced its output.

    backend/venv/bin/python research/scripts/record_run.py --name NAME -- python my_script.py --option 1

Run it from the folder the command needs. Creates research/results/NAME/<start time>/ with:

- run.json: command, folder, start and end time, exit code, git commit, uncommitted files,
  Python version, platform and installed packages;
- output.txt: everything the command printed;
- any files the command writes to the folder named in the RUN_DIR environment variable.

"python" as the command means the interpreter running this script, so the recorded packages are the
ones used. Failed runs are recorded too. Environment variables are not saved, but the command and its
output are: never pass a secret on the command line or print one.
"""

import argparse
import json
import os
import platform
import re
import subprocess
import sys
from datetime import datetime
from importlib.metadata import distributions
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RESULTS = REPO / "research" / "results"


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, check=True).stdout.rstrip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--name", required=True, help="short name for the experiment, e.g. cuad-classifier")
    parser.add_argument("--results-dir", type=Path, default=RESULTS)
    parser.add_argument("command", nargs=argparse.REMAINDER, help="-- followed by the command")
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("give the command to run after --")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", args.name):
        parser.error("--name may only contain letters, digits, - and _")

    start = datetime.now().astimezone()
    cwd = Path.cwd()
    record = {
        "name": args.name,
        "command": command,
        "folder": str(cwd.relative_to(REPO)) if cwd.is_relative_to(REPO) else str(cwd),
        "started": start.isoformat(timespec="seconds"),
        "git_commit": git("rev-parse", "HEAD"),
        "uncommitted_files": git("status", "--porcelain").splitlines(),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "packages": dict(sorted((d.metadata["Name"], d.version) for d in distributions())),
    }
    if record["uncommitted_files"]:
        print("Warning: uncommitted changes, so the commit alone does not identify this code.", file=sys.stderr)

    folder = args.results_dir.resolve() / args.name / start.strftime("%Y-%m-%dT%H%M%S")
    folder.mkdir(parents=True)
    to_run = [sys.executable, *command[1:]] if command[0] in ("python", "python3") else command
    exit_code = None  # stays null in run.json if the run is interrupted or cannot start
    try:
        with (folder / "output.txt").open("w") as output:
            process = subprocess.Popen(to_run, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                       env={**os.environ, "RUN_DIR": str(folder), "PYTHONUNBUFFERED": "1"})
            assert process.stdout is not None
            for line in process.stdout:
                print(line, end="", flush=True)
                output.write(line)
            exit_code = process.wait()
    finally:
        record["finished"] = datetime.now().astimezone().isoformat(timespec="seconds")
        record["exit_code"] = exit_code
        (folder / "run.json").write_text(json.dumps(record, indent=2) + "\n")
    print(f"Recorded in {folder}", file=sys.stderr)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
