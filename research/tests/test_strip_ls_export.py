"""Tests for strip_ls_export.py.

TEST FIXTURES ONLY. The texts are invented nonsense words, not contracts, and their labels mean nothing. They carry
TEST_FIXTURE in their data and are written only to pytest's temporary folder.
"""

import copy
import json
import sys

import common
import pytest
import strip_ls_export as strip

ID = "FIXTURE-1"
ONE = "Zorvex blimmon quatly frendle oppish tarvoo “wexil” népta grundle."
TWO = "Mubble skarn vintoo hespril\ndraxon felmick yorbit cantle wimsor plonk."
TEXT = f"TEST FIXTURE\r\n\r\n{ONE}\n\n{TWO}\n"
SPAN_ONE = (TEXT.index(ONE), TEXT.index(ONE) + len(ONE))
SPAN_TWO = (TEXT.index(TWO), TEXT.index(TWO) + len(TWO))


def result(span, label, text=TEXT):
    return {"id": "aB3xYz", "from_name": "clause", "to_name": "text", "type": "labels", "origin": "manual",
            "value": {"start": span[0], "end": span[1], "text": text[span[0]:span[1]], "labels": [label]},
            "meta": {"text": [f"note quoting {ONE}"]}}


def annotation(user, results, number=1):
    return {"id": number, "completed_by": user, "result": results, "was_cancelled": False, "ground_truth": False,
            "created_at": "2026-12-20T10:00:00.000000Z", "updated_at": "2026-12-20T10:05:00.000000Z",
            "draft_created_at": None, "lead_time": 12.5, "prediction": {}, "result_count": len(results),
            "unique_id": "00000000-0000-0000-0000-000000000000", "import_id": None, "last_action": None, "task": 1,
            "project": 1, "updated_by": 1, "parent_prediction": None, "parent_annotation": None, "last_created_by": None}


def task(annotations, contract_id=ID, text=TEXT):
    return {"id": 1, "annotations": annotations, "file_upload": "fixture.json", "drafts": [], "predictions": [],
            "data": {"contract_id": contract_id, "text": text, common.FIXTURE_KEY: True}, "meta": {"source": ONE},
            "created_at": "2026-12-20T10:00:00.000000Z", "updated_at": "2026-12-20T10:05:00.000000Z", "inner_id": 1,
            "total_annotations": len(annotations), "cancelled_annotations": 0, "total_predictions": 0,
            "comment_count": 1, "unresolved_comment_count": 1, "last_comment_updated_at": None, "project": 1,
            "updated_by": 1, "comment_authors": [], "comments": [{"text": TWO}]}


@pytest.fixture
def run(tmp_path, monkeypatch):
    """Runs the command on the given tasks. Returns the output folder."""
    raw, out = tmp_path / "raw", tmp_path / "spans"
    raw.mkdir()

    def _run(tasks, *options, text=TEXT):
        for t in tasks:
            (raw / f"{t['data']['contract_id']}.txt").write_bytes(text.encode())
        export = tmp_path / "export.json"
        export.write_text(json.dumps(tasks))
        monkeypatch.setattr(sys, "argv", ["strip", str(export), "--raw-dir", str(raw), "--out", str(out), *options])
        strip.main()
        return out

    _run.raw, _run.out = raw, out
    return _run


def clean_task():
    note = {"id": "n", "from_name": "note", "to_name": "text", "type": "textarea", "value": {"text": [TWO]}}
    return task([annotation(1, [result(SPAN_ONE, "Insurance"), result(SPAN_TWO, "Notice period"), note])])


def test_clean_export(run):
    written = (run([clean_task()]) / f"{ID}.json").read_text()
    record = json.loads(written)
    assert record == {
        "contract_id": ID, "text_sha256": strip.text_hash(TEXT), "text_length": len(TEXT),
        "annotations": [{"annotator": 1, "completed_at": "2026-12-20T10:05:00.000000Z", "spans": [
            {"start": SPAN_ONE[0], "end": SPAN_ONE[1], "label": "Insurance"},
            {"start": SPAN_TWO[0], "end": SPAN_TWO[1], "label": "Notice period"}]}],
    }
    for word in (ONE + " " + TWO).split():
        assert word not in written
    assert [(s["annotator"], s["text"]) for s in strip.load_spans(ID, run.raw, run.out)] == [(1, ONE), (1, TWO)]


@pytest.mark.parametrize("leak", [ONE, TWO, TWO.replace("\n", "\\n"), ONE[5:35], f"see: {TWO[:30]}"])
def test_leaked_text_is_refused(run, monkeypatch, leak):
    original = strip.strip_task

    def leaky(t, text):
        record = original(t, text)
        record["annotations"][0]["spans"][0]["text"] = leak
        return record

    monkeypatch.setattr(strip, "strip_task", leaky)
    with pytest.raises(SystemExit) as error:
        run([clean_task()])
    message = str(error.value.code)  # a message as the exit code means exit status 1
    assert "Contract text from FIXTURE-1" in message and "Zorvex" not in message and "Mubble" not in message
    assert not run.out.exists()


def test_leak_limit_is_30_characters():
    record = {"contract_id": ID, "x": ONE[:29]}
    strip.check_no_text([record], {ID: TEXT})
    with pytest.raises(ValueError, match="Contract text"):
        strip.check_no_text([record | {"x": ONE[:30]}], {ID: TEXT})


def test_one_leak_stops_every_file(run, monkeypatch):
    original = strip.strip_task
    monkeypatch.setattr(strip, "strip_task", lambda t, text: original(t, text) | (
        {"x": ONE} if t["data"]["contract_id"] == "FIXTURE-2" else {}))
    with pytest.raises(SystemExit):
        run([clean_task(), task([], "FIXTURE-2")])
    assert not run.out.exists()


def test_loader_refuses_changed_text(run):
    run([clean_task()])
    raw = run.raw / f"{ID}.txt"
    raw.write_bytes(TEXT.replace("Zorvex", "Zorvix").encode())  # same length
    with pytest.raises(ValueError, match="SHA-256 does not match"):
        strip.load_spans(ID, run.raw, run.out)
    raw.write_bytes((TEXT + "x").encode())
    with pytest.raises(ValueError, match="characters"):
        strip.load_spans(ID, run.raw, run.out)


def test_all_annotators_are_kept(run):
    second = {"id": 2, "email": "fixture@example.com", "first_name": "Fixture", "last_name": "Person"}
    skipped = annotation(3, [result(SPAN_ONE, "Audit Rights")], 3) | {"was_cancelled": True}
    out = run([task([annotation(1, [result(SPAN_ONE, "Insurance")]),
                     annotation(second, [result(SPAN_ONE, "Insurance"), result(SPAN_TWO, "Audit Rights")], 2), skipped])])
    written = (out / f"{ID}.json").read_text()
    assert [(a["annotator"], s["start"], s["label"]) for a in json.loads(written)["annotations"] for s in a["spans"]] == [
        (1, SPAN_ONE[0], "Insurance"), (2, SPAN_ONE[0], "Insurance"), (2, SPAN_TWO[0], "Audit Rights")]
    assert "example.com" not in written and "Person" not in written


def test_reviewed_but_labelled_nothing_is_recorded(run):
    out = run([task([annotation(1, []), annotation(2, [result(SPAN_ONE, "Insurance")], 2)])])
    assert json.loads((out / f"{ID}.json").read_text())["annotations"] == [
        {"annotator": 1, "completed_at": "2026-12-20T10:05:00.000000Z", "spans": []},
        {"annotator": 2, "completed_at": "2026-12-20T10:05:00.000000Z",
         "spans": [{"start": SPAN_ONE[0], "end": SPAN_ONE[1], "label": "Insurance"}]}]


def test_one_annotator_cannot_appear_twice(run):
    with pytest.raises(SystemExit, match="more than one annotation"):
        run([task([annotation(1, []), annotation(1, [], 2)])])


LABEL = "Arbitration seat and jurisdiction"


@pytest.mark.parametrize("heading", [LABEL, f'"{LABEL}"', f'"label": "{LABEL}"'])
def test_label_name_in_the_contract_is_not_a_leak(run, heading):
    assert len(LABEL) > strip.LEAK_CHARS and LABEL in strip.config_labels()
    text = f"TEST FIXTURE\n{heading}\n{ONE}\n"
    span = (text.index(ONE), text.index(ONE) + len(ONE))
    out = run([task([annotation(1, [result(span, LABEL, text)])], text=text)], text=text)
    assert json.loads((out / f"{ID}.json").read_text())["annotations"][0]["spans"][0]["label"] == LABEL


@pytest.mark.parametrize("leak", [f"{LABEL} zorvex", f"1. {LABEL}", LABEL[:30], ONE])
def test_text_around_a_label_name_is_still_a_leak(leak):
    text = f"TEST FIXTURE 1. {LABEL} zorvex. {ONE}"
    record = {"contract_id": ID, "label": LABEL}
    strip.check_no_text([record], {ID: text})
    with pytest.raises(ValueError, match="Contract text"):
        strip.check_no_text([record | {"x": leak}], {ID: text})


def _change(path, value):
    t = copy.deepcopy(clean_task())
    target = t
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    return t


VALUE = ("annotations", 0, "result", 0, "value")


@pytest.mark.parametrize("path, value, message", [
    (("data", "text"), TEXT + "x", "differs from the private text"),
    ((*VALUE, "start"), SPAN_ONE[0] + 1, "not the text that was labelled"),
    ((*VALUE, "end"), 10_000, "outside the text"),
    ((*VALUE, "labels"), ["Nonsense"], "not one of the 20"),
    (("annotations", 0, "completed_by"), None, "no annotator ID"),
    (("annotations", 0, "updated_at"), "Zorvex", "no valid updated_at"),
])
def test_bad_exports_are_refused(run, path, value, message):
    with pytest.raises(SystemExit, match=message):
        run([_change(path, value)])
    assert not run.out.exists()


def test_existing_files_need_overwrite(run):
    run([clean_task()])
    with pytest.raises(SystemExit, match="--overwrite"):
        run([clean_task()])
    run([clean_task()], "--overwrite")


def test_fixtures_and_unsafe_ids_stay_out_of_the_repo(tmp_path):
    export = tmp_path / "export.json"
    export.write_text(json.dumps([clean_task()]))
    with pytest.raises(ValueError, match="fixtures"):
        strip.strip_export(export, tmp_path, strip.SPANS_DIR)
    with pytest.raises(ValueError, match="Invalid contract ID"):
        strip.read_text("../secret", tmp_path)
