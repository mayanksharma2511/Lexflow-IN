"""Tests for the annotation pipeline (research/annotation/). All contract text here is invented: TEST FIXTURE."""

import json
import re
import stat
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "annotation"))

import annotation_common as ac  # noqa: E402
import run_annotator as ra  # noqa: E402
from passage_boundaries import clause_list  # noqa: E402
from validate import check_contract, summarise  # noqa: E402

CID = "IN-TST-001"
TEXT = ("TEST FIXTURE. This Wexil Agreement shall be governed by the laws of India.\n\n"
        "Either party may terminate this Wexil Agreement by giving thirty days' notice in writing.\n\n"
        "The Glimby shall deliver Wuzzles every Monday at the Snorbury depot of the Wexil.")
NAMES = ac.label_names()


def clauses() -> dict:
    return clause_list(CID, TEXT)


def record(clause: dict, labels: list[str], span: str | None = None, **kw) -> dict:
    start, end = clause["start"], clause["end"]
    if span is not None:
        start = TEXT.index(span, start)
        end = start + len(span)
    r = {"contract_id": CID, "clause_id": clause["clause_id"], "start": start, "end": end, "text": TEXT[start:end],
         "labels": labels, "justification": "TEST FIXTURE reason.", "confidence": 0.9, "ambiguous": False,
         "ambiguity_reason": ""}
    r.update(kw)
    return r


def good_records() -> list[dict]:
    c = clauses()["clauses"]
    return [record(c[0], ["Governing Law", "Indian governing law"]),
            record(c[1], ["Termination For Convenience", "Notice period"]),
            record(c[2], [])]


def kinds(records: list[dict]) -> list[str]:
    return [v["kind"] for v in check_contract(CID, records, TEXT, clauses(), NAMES)]


# Fixed inputs

def test_fixture_has_three_clauses():
    assert len(clauses()["clauses"]) == 3
    assert clauses()["clauses"][0]["clause_id"] == "IN-TST-001-P001"


def test_prompt_template_copies_the_guide_word_for_word():
    squash = lambda s: " ".join(s.split())  # noqa: E731  (the guide wraps lines; the words must be the same)
    guide = ac.GUIDE.read_text(encoding="utf-8")
    prompt = squash(ac.PROMPT_TEMPLATE.read_text(encoding="utf-8"))
    rows = re.findall(r"^\| \d+ \| [^|]+? \| ([^|]+?) \|", guide, re.M)
    pieces = [p for row in rows for p in row.split("<br>**Clarification:** ")]
    pieces += re.findall(r"^\d\. (.+)$", guide.split("## 3.")[1].split("## 4.")[0], re.M)
    pieces += [m.strip() for m in re.findall(r"\*\*Decision \(22 Dec 2026\):\*\* (.+?)(?=\n\d\. |\n\n)", guide, re.S)]
    assert len(pieces) == 14 + 12 + 7 + 7
    missing = [p for p in pieces if squash(p) not in prompt]
    assert not missing


def test_schemas_use_the_20_config_labels_and_the_validator_fields():
    record_schema = json.loads(ac.RECORD_SCHEMA.read_text(encoding="utf-8"))
    response = json.loads(ac.RESPONSE_SCHEMA.read_text(encoding="utf-8"))
    assert len(NAMES) == 20
    assert record_schema["properties"]["labels"]["items"]["enum"] == NAMES
    assert response["properties"]["decisions"]["items"]["properties"]["labels"]["items"]["enum"] == NAMES
    assert record_schema["required"] == ac.FIELDS


def test_inputs_json_matches_the_fixed_inputs():
    recorded = ac.check_fixed_inputs()
    assert recorded["model"] == ra.MODEL


# Validator

def test_valid_records_have_no_violations():
    assert kinds(good_records()) == []


@pytest.mark.parametrize("change, kind", [
    (lambda rs: rs[0].update(text="TEST FIXTURE. Changed."), "text differs from anonymised text"),
    (lambda rs: rs[0].update(end=rs[1]["end"]), "span outside clause"),
    (lambda rs: rs[0].update(labels=["Governing Law", "Indian governing law", "Wexil Clause"]), "invalid label"),
    (lambda rs: rs[0].update(confidence=1.5), "confidence outside [0, 1]"),
    (lambda rs: rs[0].update(ambiguous=True, ambiguity_reason=" "), "ambiguous without a reason"),
    (lambda rs: rs.pop(2), "no decision for clause"),
    (lambda rs: rs.append(dict(rs[2])), "more than one decision set"),
    (lambda rs: rs.append(record(clauses()["clauses"][1], [])), "more than one decision set"),
    (lambda rs: rs[0].pop("confidence"), "fields"),
    (lambda rs: rs[0].update(confidence="high"), "types"),
    (lambda rs: rs[0].update(clause_id="IN-TST-001-P009"), "unknown clause"),
])
def test_each_violation_is_reported(change, kind):
    records = good_records()
    change(records)
    assert kind in kinds(records)


@pytest.mark.parametrize("index, labels, rule", [
    (0, ["Indian governing law"], "Indian governing law without Governing Law"),
    (0, ["Governing Law"], "Governing Law naming India without Indian governing law"),
    (1, ["Notice period"], "Notice period without Termination For Convenience"),
    (1, ["Termination For Convenience"], "Termination For Convenience with notice without Notice period"),
])
def test_multi_label_rules_are_reported_not_fixed(index, labels, rule):
    records = good_records()
    records[index]["labels"] = labels
    found = check_contract(CID, records, TEXT, clauses(), NAMES)
    assert [v["detail"] for v in found] == [rule]
    assert records[index]["labels"] == labels  # unchanged


def test_summary_counts(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / f"{CID}.txt").write_text(TEXT, encoding="utf-8")
    folder = ac.annotator_dir(1, tmp_path)
    folder.mkdir()
    (folder / f"{CID}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in good_records()), encoding="utf-8")
    s = summarise(1, root=tmp_path, raw_dir=raw)
    assert (s["clauses"], s["labelled_clauses"], s["ambiguous"], s["violations"]) == (3, 2, 0, 0)
    assert s["labels_per_type"]["Notice period"] == 1 and s["labels_per_type"]["Insurance"] == 0


# Isolation

def test_guard_blocks_the_other_annotators_folder(tmp_path):
    other = ac.annotator_dir(2, tmp_path) / "x.jsonl"
    with pytest.raises(ac.IsolationError):
        ac.guard(other, 1, tmp_path)
    with pytest.raises(ac.IsolationError):
        ac.guard(ac.annotator_dir(1, tmp_path) / ".." / "annotator_2" / "x.jsonl", 1, tmp_path)
    assert ac.guard(ac.annotator_dir(1, tmp_path) / "x.jsonl", 1, tmp_path)
    with pytest.raises(ac.IsolationError):
        ac.guard(ac.annotator_dir(1, tmp_path), 2, tmp_path)


FAKE_CLI = '''
import json, os, re, sys
if "--version" in sys.argv:
    print("0.0.0 (TEST FIXTURE)"); sys.exit(0)
state = os.environ["FAKE_STATE"]
calls = int(open(state).read()) + 1 if os.path.exists(state) else 1
open(state, "w").write(str(calls))
prompt = sys.stdin.read()
if os.environ.get("FAKE_EXIT"):
    print("Error: TEST FIXTURE failure", file=sys.stderr); sys.exit(int(os.environ["FAKE_EXIT"]))
if calls <= int(os.environ.get("FAKE_BAD_CALLS", "0")):
    print("not json"); sys.exit(0)
ids = re.findall(r"^\\[(IN-TST-001-P\\d{3})\\]$", prompt, re.M)
text = {i: prompt.split(f"[{i}]\\n")[1].split("\\n\\n[")[0].rstrip("\\n") for i in ids}
plan = {ids[0]: ["Governing Law", "Indian governing law"], ids[1]: ["Termination For Convenience", "Notice period"]}
decisions = [{"clause_id": i, "text": text[i] if plan.get(i) else "", "labels": plan.get(i, []),
              "justification": "TEST FIXTURE.", "confidence": 0.8, "ambiguous": False, "ambiguity_reason": ""}
             for i in ids]
print(json.dumps({"is_error": False, "subtype": "success", "session_id": "TEST-FIXTURE", "total_cost_usd": 0,
                  "modelUsage": {os.environ["FAKE_MODEL"]: {}}, "structured_output": {"decisions": decisions}}))
'''


@pytest.fixture
def setup(tmp_path, monkeypatch):
    raw = tmp_path / "anonymised"
    raw.mkdir()
    (raw / f"{CID}.txt").write_text(TEXT, encoding="utf-8")
    root = tmp_path / "annotations"
    fake = tmp_path / "fake_cli.py"
    fake.write_text(FAKE_CLI, encoding="utf-8")
    monkeypatch.setenv("FAKE_STATE", str(tmp_path / "calls"))
    monkeypatch.setenv("FAKE_MODEL", ra.MODEL)
    return raw, root, [sys.executable, str(fake)]


def test_runner_writes_only_its_own_folder_and_never_reads_the_other(setup):
    raw, root, cli = setup
    other = ac.annotator_dir(2, root)
    other.mkdir(parents=True)
    (other / f"{CID}.jsonl").write_text("TEST FIXTURE: must not be read\n", encoding="utf-8")
    other.chmod(0)  # any read of Annotator 2's folder would fail
    try:
        entry = ra.annotate(1, CID, root=root, raw_dir=raw, cli=cli)
    finally:
        other.chmod(stat.S_IRWXU)
    assert entry["status"] == "ok" and entry["attempt"] == 1
    written = sorted(re.sub(r"\.\d{8}T\d{6}Z\.", ".RUN.", str(p.relative_to(root))) for p in root.rglob("*") if p.is_file())
    assert written == ["annotator_1/IN-TST-001.jsonl", "annotator_1/raw/IN-TST-001.RUN.attempt1.json",
                       "annotator_1/runlog.jsonl", "annotator_2/IN-TST-001.jsonl", "passages/IN-TST-001.json"]
    records = [json.loads(x) for x in (root / "annotator_1" / f"{CID}.jsonl").read_text().splitlines()]
    assert kinds(records) == []
    log = json.loads((root / "annotator_1" / "runlog.jsonl").read_text())
    assert log["model_requested"] == ra.MODEL and log["models_reported"] == [ra.MODEL]
    assert log["input_text_sha256"] == ac.sha256_text(TEXT) and log["tool_version"] == "0.0.0 (TEST FIXTURE)"


def test_runner_retries_parse_failures_at_most_twice_and_logs_every_attempt(setup, monkeypatch):
    raw, root, cli = setup
    monkeypatch.setenv("FAKE_BAD_CALLS", "2")
    assert ra.annotate(1, CID, root=root, raw_dir=raw, cli=cli)["attempt"] == 3
    log = [json.loads(x) for x in (root / "annotator_1" / "runlog.jsonl").read_text().splitlines()]
    assert [e["status"] for e in log] == ["parse_failure", "parse_failure", "ok"]


def test_runner_gives_up_after_three_attempts_and_writes_no_records(setup, monkeypatch):
    raw, root, cli = setup
    monkeypatch.setenv("FAKE_BAD_CALLS", "9")
    entry = ra.annotate(2, CID, root=root, raw_dir=raw, cli=cli)
    assert entry["status"] == "parse_failure" and entry["attempt"] == 3
    assert not (root / "annotator_2" / f"{CID}.jsonl").exists()


def test_runner_rejects_another_model_and_never_overwrites(setup, monkeypatch):
    raw, root, cli = setup
    monkeypatch.setenv("FAKE_MODEL", "some-other-model")
    entry = ra.annotate(1, CID, root=root, raw_dir=raw, cli=cli)
    assert (entry["status"], entry["attempt"]) == ("model_mismatch", 1)  # not retried
    assert not (root / "annotator_1" / f"{CID}.jsonl").exists()
    monkeypatch.setenv("FAKE_MODEL", ra.MODEL)
    assert ra.annotate(1, CID, root=root, raw_dir=raw, cli=cli)["status"] == "ok"
    with pytest.raises(FileExistsError):
        ra.annotate(1, CID, root=root, raw_dir=raw, cli=cli)


def test_a_failing_tool_is_logged_and_not_retried(setup, monkeypatch):
    raw, root, cli = setup
    monkeypatch.setenv("FAKE_EXIT", "1")
    entry = ra.annotate(1, CID, root=root, raw_dir=raw, cli=cli)
    assert (entry["status"], entry["attempt"]) == ("session_error", 1)
    assert not (root / "annotator_1" / f"{CID}.jsonl").exists()


def test_response_schema_has_no_schema_key():  # the tool rejects "$schema" in --json-schema
    assert "$schema" not in json.loads(ac.RESPONSE_SCHEMA.read_text(encoding="utf-8"))


def test_session_has_no_tools_and_no_local_configuration():
    args = ra.session_args("S", "{}")
    assert args[args.index("--tools") + 1] == ""
    assert args[args.index("--model") + 1] == ra.MODEL
    for flag in ("--strict-mcp-config", "--safe-mode", "--no-session-persistence", "--disable-slash-commands"):
        assert flag in args
    assert args[args.index("--setting-sources") + 1] == ""
