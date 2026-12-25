"""Tests for building the adjudicated dataset and scoring the annotators against it. All contract text here is
invented: TEST FIXTURE."""

import csv
import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "annotation"))

import adjudicate  # noqa: E402
import export_dataset  # noqa: E402
from test_annotation import CID, TEXT  # noqa: E402
from test_annotation_datasets import frozen_inputs  # noqa: E402,F401

FIELDS = ["n", "contract_id", "clause_id", "type", "annotator_1", "annotator_2", "recommended", "reason", "decision",
          "decided_by", "note"]


def write_decisions(path: Path, rows: list[tuple[str, str, str, str]]) -> Path:
    """rows: (type, annotator_1, annotator_2, decision), all for clause 2 of the fixture."""
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        for n, (t, a, b, d) in enumerate(rows, 1):
            w.writerow({"n": n, "contract_id": CID, "clause_id": f"{CID}-P002", "type": t, "annotator_1": a,
                        "annotator_2": b, "recommended": d, "reason": "TEST FIXTURE", "decision": d,
                        "decided_by": "TEST FIXTURE", "note": ""})
    return path


GOOD = [("Termination For Convenience", "yes", "no", "yes"), ("Notice period", "yes", "no", "no")]


def digest(folder: Path) -> dict[str, str]:
    return {str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.rglob("*"))
            if p.is_file() and "passages" not in p.parts}


def test_agreed_answers_are_kept_and_decisions_used(frozen_inputs, tmp_path):  # noqa: F811
    raw, root = frozen_inputs
    decisions = write_decisions(tmp_path / "decisions.csv", GOOD)
    before = digest(root), decisions.read_bytes()
    paths = adjudicate.build(root, decisions, tmp_path / "adjudicated", raw, root)
    assert (digest(root), decisions.read_bytes()) == before  # neither the datasets nor the decisions change
    data = json.loads(paths[0].read_text())
    assert [r["labels"] for r in data["records"]] == [["Governing Law", "Indian governing law"],
                                                      ["Termination For Convenience"], []]
    assert [r["ambiguous"] for r in data["records"]] == [False, True, False]
    assert all(r["confidence"] is None for r in data["records"])
    assert data["records"][1]["start"] == TEXT.index("Either") and "text" not in data["records"][0]


def test_a_disagreement_without_a_decision_stops_the_build(frozen_inputs, tmp_path):  # noqa: F811
    raw, root = frozen_inputs
    decisions = write_decisions(tmp_path / "decisions.csv", GOOD[:1])
    with pytest.raises(ValueError, match="1 clause x type disagreements have no decision"):
        adjudicate.build(root, decisions, tmp_path / "adjudicated", raw, root)
    assert not (tmp_path / "adjudicated").exists()


@pytest.mark.parametrize("rows, message", [
    (GOOD + [("Insurance", "yes", "no", "yes")], "where the annotators agree"),
    ([GOOD[0], ("Notice period", "no", "yes", "no")], "differ from the frozen datasets"),
    ([GOOD[0], ("Notice period", "yes", "no", "maybe")], "not yes or no"),
    (GOOD + GOOD[:1], "More than one decision"),
])
def test_decisions_that_do_not_match_the_datasets_are_refused(frozen_inputs, tmp_path, rows, message):  # noqa: F811
    raw, root = frozen_inputs
    with pytest.raises(ValueError, match=message):
        adjudicate.build(root, write_decisions(tmp_path / "decisions.csv", rows), tmp_path / "adjudicated", raw, root)


def test_existing_files_are_not_replaced(frozen_inputs, tmp_path):  # noqa: F811
    raw, root = frozen_inputs
    decisions = write_decisions(tmp_path / "decisions.csv", GOOD)
    adjudicate.build(root, decisions, tmp_path / "adjudicated", raw, root)
    with pytest.raises(ValueError, match="Not replacing"):
        adjudicate.build(root, decisions, tmp_path / "adjudicated", raw, root)


def test_scores_against_the_adjudicated_labels(frozen_inputs, tmp_path):  # noqa: F811
    raw, root = frozen_inputs
    adjudicate.build(root, write_decisions(tmp_path / "decisions.csv", GOOD), tmp_path / "adjudicated", raw, root)
    committed = tmp_path / "committed"
    export_dataset.export(root, committed, raw)
    result = adjudicate.score([committed / "annotator_1", committed / "annotator_2"], tmp_path / "adjudicated")
    one, two = (result["annotators"][n] for n in adjudicate.NAMES)
    # Adjudicated yes: GL, IGL, TFC. Annotator 1 also gave NP (a false positive); Annotator 2 missed TFC.
    assert (one["pooled"]["tp"], one["pooled"]["fp"], one["pooled"]["fn"]) == (3, 1, 0)
    assert (two["pooled"]["tp"], two["pooled"]["fp"], two["pooled"]["fn"]) == (2, 0, 1)
    assert one["by_type"]["Notice period"]["precision"] == 0.0 and one["by_type"]["Notice period"]["recall"] is None
    assert two["by_type"]["Termination For Convenience"]["recall"] == 0.0
    assert one["pooled"]["f1"] == pytest.approx(2 * 0.75 * 1 / 1.75)
    assert one["by_type"]["Governing Law"]["kappa"] == pytest.approx(1.0)
    text = adjudicate.report(result)
    assert "## Annotator 1" in text and "Errors that both annotators made are not measured" in text


def test_decisions_may_come_from_several_files(frozen_inputs, tmp_path):  # noqa: F811
    raw, root = frozen_inputs
    first = write_decisions(tmp_path / "first.csv", GOOD[:1])
    second = write_decisions(tmp_path / "second.csv", GOOD[1:])
    adjudicate.build(root, [first, second], tmp_path / "split", raw, root)
    adjudicate.build(root, write_decisions(tmp_path / "all.csv", GOOD), tmp_path / "one", raw, root)
    assert (tmp_path / "split" / f"{CID}.json").read_bytes() == (tmp_path / "one" / f"{CID}.json").read_bytes()


def test_a_decision_in_two_files_is_refused(frozen_inputs, tmp_path):  # noqa: F811
    raw, root = frozen_inputs
    first = write_decisions(tmp_path / "first.csv", GOOD)
    second = write_decisions(tmp_path / "second.csv", GOOD[1:])
    with pytest.raises(ValueError, match="More than one decision"):
        adjudicate.build(root, [first, second], tmp_path / "adjudicated", raw, root)
    assert not (tmp_path / "adjudicated").exists()
