"""Tests for passage_boundaries.py and for kappa.py on stripped label files.

TEST FIXTURES ONLY. The texts are invented nonsense words, not contracts, and the labels are random and mean nothing.
Everything is written only to pytest's temporary folder.
"""

import json
import random
import subprocess
import sys

import common
import kappa
import passage_boundaries
import pytest
import strip_ls_export as strip

WORDS = "zorvex blimmon quatly frendle oppish tarvoo népta grundle mubble skarn vintoo hespril draxon felmick".split()
IDS = [f"FIXTURE-{i}" for i in range(1, 7)]
TYPES = ["Insurance", "Audit Rights", "Notice period"]


def invented_text(rng):
    sentences = [" ".join(rng.choices(WORDS, k=9)).capitalize() + "." for _ in range(12)]
    return "TEST FIXTURE\r\n\r\n" + " ".join(sentences[:6]) + "\n\n" + " ".join(sentences[6:])


def random_labels(rng, text):
    labels = []
    for _ in range(rng.randrange(0, 5)):  # sometimes none
        start = rng.randrange(0, len(text) - 120)
        labels.append((start, start + rng.randrange(5, 120), rng.choice(TYPES)))
    return labels


def annotation(user, text, labels):
    return {"completed_by": user, "updated_at": f"2026-12-20T10:0{user}:00.000000Z", "was_cancelled": False, "result": [
        {"type": "labels", "value": {"start": s, "end": e, "text": text[s:e], "labels": [t]}} for s, e, t in labels]}


def write_export(path, texts, annotations):
    path.write_text(json.dumps([
        {"data": {"contract_id": i, "text": texts[i], common.FIXTURE_KEY: True}, "annotations": annotations[i]}
        for i in texts]))
    return path


@pytest.fixture
def data(tmp_path):
    """The same invented labels as two exports, as two stripped folders, and as one stripped folder."""
    rng = random.Random(7)
    texts = {i: invented_text(rng) for i in IDS}
    raw = tmp_path / "raw"
    raw.mkdir()
    for i, text in texts.items():
        (raw / f"{i}.txt").write_bytes(text.encode())
    first = {i: random_labels(rng, t) for i, t in texts.items()}
    # The second annotator agrees with about half of the first one's labels and adds others
    second = {i: [x for x in first[i] if rng.random() < 0.5] + random_labels(rng, t)[:2] for i, t in texts.items()}
    by_user = {u: {i: [annotation(u, t, labels[i])] for i, t in texts.items()} for u, labels in ((1, first), (2, second))}
    both = {i: by_user[1][i] + by_user[2][i] for i in IDS}
    paths = {"raw": raw, "passages": tmp_path / "passages", "spans": tmp_path / "spans"}
    for u in (1, 2):
        paths[f"export{u}"] = write_export(tmp_path / f"{u}.json", texts, by_user[u])
        paths[f"spans{u}"] = tmp_path / f"spans{u}"
        strip.strip_export(paths[f"export{u}"], raw, paths[f"spans{u}"])
    strip.strip_export(write_export(tmp_path / "both.json", texts, both), raw, paths["spans"])
    passage_boundaries.write_boundaries([], raw, paths["spans"], paths["passages"])
    return paths


def test_both_paths_give_the_same_kappa(data):
    expected = kappa.from_exports(data["export1"], data["export2"], allow_fixtures=True)
    for folders in ([data["spans1"], data["spans2"]], [data["spans"]]):
        one, two, left_out = kappa.from_stripped(folders, data["passages"])
        assert left_out == []
        for unit in kappa.UNITS:
            result = kappa.agreement(one, two, unit)
            assert result == kappa.agreement(*expected, unit)
            # The comparison must not be trivial: real disagreement, and types nobody used
            assert 0 < result["overall_pooled"]["kappa"] < 1
            assert result["by_type"]["Non-Compete"]["kappa"] is None


def test_passage_files_have_positions_and_no_text(data):
    written = (data["passages"] / f"{IDS[0]}.json").read_text()
    record = json.loads(written)
    text = (data["raw"] / f"{IDS[0]}.txt").read_bytes().decode()
    assert set(record) == {"contract_id", "text_sha256", "passages"}
    assert record["text_sha256"] == strip.text_hash(text)
    assert len(record["passages"]) == 12 and all(set(p) == {"start", "end"} for p in record["passages"])
    covered = [text[p["start"]:p["end"]] for p in record["passages"]]
    assert "".join("".join(covered).split()) == "".join(text.split())  # nothing is lost
    assert not any(w in written.lower() for w in WORDS)


def test_passages_need_the_labelled_text(data, tmp_path):
    raw = data["raw"] / f"{IDS[2]}.txt"
    raw.write_bytes(raw.read_bytes().replace(b"TEST", b"BEST"))  # same length
    with pytest.raises(ValueError, match="SHA-256 does not match"):
        passage_boundaries.write_boundaries([], data["raw"], data["spans"], tmp_path / "new")
    assert not (tmp_path / "new").exists()


def test_single_annotator_contracts_are_left_out_and_listed(data):
    (data["spans2"] / f"{IDS[0]}.json").unlink()
    one, two, left_out = kappa.from_stripped([data["spans1"], data["spans2"]], data["passages"])
    assert left_out == [IDS[0]] and list(one) == list(two) == IDS[1:]
    units = {u: kappa.agreement(one, two, u) for u in kappa.UNITS}
    assert IDS[0] in kappa.report(units, left_out)


def test_mismatched_files_stop(data):
    with pytest.raises(ValueError, match="same annotation"):
        kappa.from_stripped([data["spans1"], data["spans1"]], data["passages"])
    with pytest.raises(ValueError, match="more than one annotator"):
        kappa.from_stripped([data["spans"], data["spans2"]], data["passages"])
    path = data["passages"] / f"{IDS[0]}.json"
    path.write_text(json.dumps(json.loads(path.read_text()) | {"text_sha256": "0"}))
    with pytest.raises(ValueError, match="different texts"):
        kappa.from_stripped([data["spans"]], data["passages"])
    path.unlink()
    with pytest.raises(ValueError, match="passage_boundaries.py"):
        kappa.from_stripped([data["spans"]], data["passages"])


def test_commands_keep_invented_contracts_out_of_results(data, tmp_path, monkeypatch):
    monkeypatch.setenv("RUN_DIR", str(tmp_path))
    result = subprocess.run([sys.executable, kappa.__file__, "stripped", str(data["spans"]), "--passages-dir",
                             str(data["passages"])], capture_output=True, text=True)
    assert result.returncode != 0 and "Not in sources.csv" in result.stderr
    assert not (tmp_path / "kappa.json").exists()
    with pytest.raises(SystemExit, match="Not in sources.csv"):
        passage_boundaries.write_boundaries([], data["raw"], data["spans"], passage_boundaries.PASSAGES_DIR)


def test_command_writes_both_units(data, tmp_path, monkeypatch):
    monkeypatch.setenv("RUN_DIR", str(tmp_path))
    monkeypatch.setattr(kappa, "require_in_corpus", lambda contracts: None)
    monkeypatch.setattr(sys, "argv", ["kappa", "stripped", str(data["spans"]), "--passages-dir", str(data["passages"])])
    kappa.main()
    assert list(json.loads((tmp_path / "kappa.json").read_text())["units"]) == ["contract", "passage"]
    text = (tmp_path / "kappa.md").read_text()
    assert "## Unit: contract" in text and "## Unit: passage" in text and "undefined" in text
