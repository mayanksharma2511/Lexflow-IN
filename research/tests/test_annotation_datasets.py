"""Tests for freezing, exporting, agreement and disagreements of the independent annotation datasets.
All contract text here is invented: TEST FIXTURE."""

import json
import stat
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "annotation"))

import disagreements  # noqa: E402
import export_dataset  # noqa: E402
import freeze  # noqa: E402
import kappa  # noqa: E402
from test_annotation import CID, TEXT, good_records  # noqa: E402


def write_jsonl(path: Path, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")


@pytest.fixture
def frozen_inputs(tmp_path):
    raw = tmp_path / "anonymised"
    raw.mkdir()
    (raw / f"{CID}.txt").write_text(TEXT, encoding="utf-8")
    root = tmp_path / "annotations"
    one, two = good_records(), good_records()
    two[1]["labels"] = []  # Annotator 2 gives no label to clause 2
    two[1].update(start=one[1]["start"], end=one[1]["end"], ambiguous=True, ambiguity_reason="TEST FIXTURE reason.")
    for n, records in ((1, one), (2, two)):
        write_jsonl(root / f"annotator_{n}" / f"{CID}.jsonl", records)
        (root / f"annotator_{n}" / "runlog.jsonl").write_text(json.dumps(
            {"contract_id": CID, "run_id": f"RUN{n}", "batch": 1, "batches": 1, "status": "ok"}) + "\n")
    return raw, root


def test_freeze_copies_writes_a_manifest_and_makes_files_read_only(frozen_inputs, tmp_path):
    raw, root = frozen_inputs
    dest = tmp_path / "frozen"
    manifest = freeze.freeze(dest, root, [CID], raw)
    try:
        entry = manifest["annotators"]["Annotator 1"]["files"][0]
        assert entry["records"] == 3 and entry["run_id"] == "RUN1"
        assert entry["sha256"] == freeze.sha256_file(root / "annotator_1" / f"{CID}.jsonl")
        assert manifest["model"] and manifest["inputs_json_sha256"]
        for path in dest.rglob("*"):
            assert not path.stat().st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH)
        with pytest.raises(SystemExit):  # never frozen twice into the same place
            freeze.freeze(dest, root, [CID], raw)
    finally:
        for path in [dest, *dest.rglob("*")]:
            path.chmod(stat.S_IRWXU)


def test_freeze_refuses_an_incomplete_dataset(frozen_inputs, tmp_path):
    raw, root = frozen_inputs
    write_jsonl(root / "annotator_2" / f"{CID}.jsonl", good_records()[:2])  # clause 3 has no decision
    with pytest.raises(SystemExit, match="Annotator 2"):
        freeze.freeze(tmp_path / "frozen", root, [CID], raw)
    assert not (tmp_path / "frozen").exists()


def test_export_keeps_offsets_and_labels_only(frozen_inputs, tmp_path):
    raw, root = frozen_inputs
    out = tmp_path / "committed"
    paths = export_dataset.export(root, out, raw)
    assert len(paths) == 2
    data = json.loads((out / "annotator_1" / f"{CID}.json").read_text())
    assert set(data) == {"contract_id", "text_sha256", "text_length", "records"}
    assert set(data["records"][0]) == {"clause_id", "start", "end", "labels", "confidence", "ambiguous"}
    assert data["text_length"] == len(TEXT)
    assert "Wexil" not in json.dumps(data)


def test_export_refuses_to_write_anything_on_a_leak(frozen_inputs, tmp_path, monkeypatch):
    raw, root = frozen_inputs
    monkeypatch.setattr(export_dataset, "KEPT", (*export_dataset.KEPT, "text"))  # a field that quotes the contract
    out = tmp_path / "committed"
    with pytest.raises(ValueError, match="Contract text"):
        export_dataset.export(root, out, raw)
    assert not out.exists()


def test_kappa_reads_the_annotation_datasets_by_clause_and_contract(frozen_inputs, tmp_path):
    raw, root = frozen_inputs
    out = tmp_path / "committed"
    export_dataset.export(root, out, raw)
    one, two = kappa.from_annotations([out / "annotator_1", out / "annotator_2"])
    units = {u: kappa.agreement(one, two, u) for u in kappa.ANNOTATION_UNITS}
    gl = units["clause"]["by_type"]["Governing Law"]
    assert (gl["items"], gl["first_yes"], gl["second_yes"], gl["kappa"]) == (3, 1, 1, pytest.approx(1.0))
    notice = units["clause"]["by_type"]["Notice period"]
    assert (notice["first_yes"], notice["second_yes"], notice["kappa"]) == (1, 0, pytest.approx(0.0))
    assert units["contract"]["by_type"]["Notice period"]["items"] == 1
    text = kappa.report(units, [], "clause")
    assert "Annotator 1: yes | Annotator 2: yes" in text and "Main unit: clause" in text


def test_kappa_refuses_datasets_with_different_clauses(frozen_inputs, tmp_path):
    raw, root = frozen_inputs
    out = tmp_path / "committed"
    export_dataset.export(root, out, raw)
    path = out / "annotator_2" / f"{CID}.json"
    data = json.loads(path.read_text())
    data["records"] = data["records"][:2]
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="different clause IDs"):
        kappa.from_annotations([out / "annotator_1", out / "annotator_2"])


def test_disagreements_list_types_and_ambiguity_without_text(frozen_inputs, tmp_path):
    raw, root = frozen_inputs
    out = tmp_path / "committed"
    export_dataset.export(root, out, raw)
    found = disagreements.rows(disagreements.load(out / "annotator_1"), disagreements.load(out / "annotator_2"))
    assert [(r["clause_id"], r["only_1"], r["only_2"], r["ambiguous"]) for r in found] == [
        (f"{CID}-P002", ["Notice period", "Termination For Convenience"], [], ["Annotator 2"])]
    text = disagreements.report(found, 1)
    assert "Clause-type disagreements (a type given by only one annotator): 2" in text
    disagreements.check_no_text([{"contract_id": "x", "text": text}], {CID: TEXT})  # no contract text


def synthetic(changed: int, contracts: int = 6, clauses: int = 10) -> tuple[dict, dict]:
    """Both annotators give Governing Law to clause 0 of each contract, except that Annotator 2 moves it to clause 1
    in the first `changed` contracts."""
    one: dict[str, dict] = {}
    two: dict[str, dict] = {}
    for c in range(contracts):
        ids = [f"IN-X-{c}-P{k:03d}" for k in range(clauses)]
        one[str(c)] = {"text_sha256": str(c), "clause_labels": {i: {"Governing Law"} if k == 0 else set()
                                                               for k, i in enumerate(ids)}}
        two[str(c)] = {"text_sha256": str(c), "clause_labels": {i: {"Governing Law"} if k == (1 if c < changed else 0)
                                                               else set() for k, i in enumerate(ids)}}
    return one, two


def test_bootstrap_interval_is_reproducible_and_contains_the_pooled_kappa():
    one, two = synthetic(changed=2)
    point = kappa.agreement(one, two, "clause")["overall_pooled"]["kappa"]
    ci = kappa.bootstrap_pooled(one, two, "clause", resamples=500, seed=2027)
    assert ci == kappa.bootstrap_pooled(one, two, "clause", resamples=500, seed=2027)
    assert ci["low"] <= point <= ci["high"] and ci["low"] < ci["high"]
    assert (ci["resamples"], ci["seed"], ci["contracts"], ci["level"]) == (500, 2027, 6, 0.95)
    assert (kappa.BOOTSTRAP_RESAMPLES, kappa.BOOTSTRAP_SEED) == (2000, 2027)


def test_bootstrap_interval_collapses_when_the_annotators_agree_everywhere():
    one, two = synthetic(changed=0)
    ci = kappa.bootstrap_pooled(one, two, "clause", resamples=100)
    assert ci["low"] == pytest.approx(1.0) and ci["high"] == pytest.approx(1.0) and ci["undefined_resamples"] == 0


def test_report_shows_the_bootstrap_interval():
    one, two = synthetic(changed=2)
    units = {u: kappa.agreement(one, two, u) for u in kappa.ANNOTATION_UNITS}
    for u in units:
        units[u]["overall_pooled_ci"] = kappa.bootstrap_pooled(one, two, u, resamples=200)
    assert kappa.report(units, [], "clause").count("Pooled kappa, 95% bootstrap interval:") == 2


def test_disagreements_put_differing_clauses_before_ambiguous_only_ones():
    rows = [{"contract_id": "A", "clause_id": "A-P001", "only_1": [], "only_2": [], "both": [], "ambiguous": ["Annotator 1"],
             "spans_1": [], "spans_2": []},
            {"contract_id": "B", "clause_id": "B-P001", "only_1": ["Insurance"], "only_2": [], "both": [], "ambiguous": [],
             "spans_1": [(0, 5, ["Insurance"])], "spans_2": []}]
    found = disagreements.ordered(rows)
    assert [r["clause_id"] for r in found] == ["B-P001", "A-P001"]
    text = disagreements.report(found, 2)
    part1, part2 = text.index("## Part 1"), text.index("## Part 2")
    assert part1 < text.index("B-P001") < part2 < text.index("A-P001")


def unlock(folder: Path) -> None:
    for path in [folder, *folder.rglob("*")]:
        path.chmod(stat.S_IRWXU)


def test_a_later_freeze_needs_the_earlier_files_unchanged(frozen_inputs, tmp_path):
    raw, root = frozen_inputs
    first, second, third = tmp_path / "frozen_1", tmp_path / "frozen_2", tmp_path / "frozen_3"
    try:
        freeze.freeze(first, root, [CID], raw)
        before = {p: p.read_bytes() for p in first.rglob("*") if p.is_file()}
        manifest = freeze.freeze(second, root, [CID], raw, previous=first)
        assert manifest["previous_freeze"] == {"folder": "frozen_1", "unchanged_contracts": [CID],
                                               "manifest_sha256": freeze.sha256_file(first / "manifest.json")}
        assert {p: p.read_bytes() for p in first.rglob("*") if p.is_file()} == before  # only read
        records = good_records()
        records[0]["confidence"] = 0.5  # an earlier contract changed after the first freeze
        write_jsonl(root / "annotator_1" / f"{CID}.jsonl", records)
        with pytest.raises(SystemExit, match="Changed since the earlier freeze"):
            freeze.freeze(third, root, [CID], raw, previous=first)
        assert not third.exists()
    finally:
        for folder in (first, second):
            if folder.exists():
                unlock(folder)


def test_export_leaves_identical_files_and_refuses_differing_ones(frozen_inputs, tmp_path):
    raw, root = frozen_inputs
    out = tmp_path / "committed"
    assert len(export_dataset.export(root, out, raw)) == 2
    assert export_dataset.export(root, out, raw) == []  # same output again: nothing written
    path = out / "annotator_2" / f"{CID}.json"
    path.write_text(path.read_text().replace('"confidence": 0.9', '"confidence": 0.1'))
    with pytest.raises(SystemExit, match="differ"):
        export_dataset.export(root, out, raw)
