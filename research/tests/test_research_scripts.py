"""Tests for the research scripts.

TEST FIXTURES ONLY. The short texts below are nonsense words, not contracts, and their labels mean nothing. They carry
TEST_FIXTURE in their data, the scripts refuse them, and they are written only to pytest's temporary folder. The one
test on real data uses CUAD's own contracts and labels.
"""

import hashlib
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

import common
import kappa
import numpy as np
import pytest
import transfer_eval
from sklearn.metrics import cohen_kappa_score

from app.services.ai.prompts import CLAUSE_TYPES
from evaluation import cuad_eval
from evaluation.cuad_eval import DATA_FILE, load_contracts

A = "TEST FIXTURE alpha alpha alpha alpha alpha alpha."
B = "TEST FIXTURE bravo bravo bravo bravo bravo bravo."
TEXT = f"{A}\n\n{B}"
FIRST, SECOND = (0, len(A)), (len(A) + 2, len(TEXT))


def task(contract_id, labels, text=TEXT, fixture=True):
    result = [{"type": "labels", "value": {"start": s, "end": e, "text": text[s:e], "labels": [t]}} for t, (s, e) in labels]
    data = {"contract_id": contract_id, "text": text} | ({common.FIXTURE_KEY: True} if fixture else {})
    return {"data": data, "annotations": [{"result": result}]}


def export(path, tasks):
    path.write_text(json.dumps(tasks))
    return path


def load(path, tasks):
    return common.load_export(export(path, tasks), allow_fixtures=True)


# ----- Types: the mapping, guide, config and classifier must agree -----

def test_types_agree_everywhere():
    mapping = common.load_mapping()
    types = common.incontract_types()
    assert len(types) == len(set(types)) == 20
    assert types[:14] == list(CLAUSE_TYPES)
    assert len([r for r in mapping if r["cuad_type"]]) == 41
    assert all(r["reason"] for r in mapping)
    assert {r["status"] for r in mapping} == {"shared", "india_only", "cuad_only"}
    guide = (common.CORPUS / "annotation_guide.md").read_text()
    assert re.findall(r"^\| \d+ \| ([^|]+) \|", guide, re.M) == types
    config = ET.parse(common.CORPUS / "label_studio_config.xml")
    assert [x.get("value") for x in config.iter("Label")] == types


# ----- Reading exports -----

def test_export_is_read(tmp_path):
    [c] = load(tmp_path / "x.json", [task("FIXTURE-1", [("Insurance", FIRST), ("Notice period", SECOND)])])
    assert c["gold"] == {"Insurance": [FIRST], "Notice period": [SECOND]}


def test_fixtures_are_refused_by_default(tmp_path):
    with pytest.raises(ValueError, match="test fixture"):
        common.load_export(export(tmp_path / "x.json", [task("FIXTURE-1", [])]))


@pytest.mark.parametrize("change, message", [
    (lambda t: t["annotations"].append({"result": []}), "expected exactly 1"),
    (lambda t: t["annotations"].clear(), "expected exactly 1"),
    (lambda t: t["annotations"][0]["result"][0]["value"].update(text="something else"), "not the text"),
    (lambda t: t["annotations"][0]["result"][0]["value"].update(end=10_000), "outside"),
    (lambda t: t["annotations"][0]["result"][0]["value"].update(labels=["Nonsense"]), "unknown clause type"),
])
def test_bad_exports_stop(tmp_path, change, message):
    t = task("FIXTURE-1", [("Insurance", FIRST)])
    change(t)
    with pytest.raises(ValueError, match=message):
        load(tmp_path / "x.json", [t])


# ----- Kappa -----

def test_kappa_worked_example_and_sklearn():
    # 20 both yes, 5 + 10 disagree, 15 both no: observed 0.7, expected 0.5, kappa 0.4
    a = np.array([1] * 25 + [0] * 25, dtype=bool)
    b = np.array([1] * 20 + [0] * 5 + [1] * 10 + [0] * 15, dtype=bool)
    assert kappa.cohen_kappa(a, b) == pytest.approx(0.4)
    rng = np.random.default_rng(0)
    for _ in range(20):
        a, b = rng.random(50) < 0.4, rng.random(50) < 0.4
        assert kappa.cohen_kappa(a, b) == pytest.approx(cohen_kappa_score(a, b))


def test_kappa_undefined_when_type_never_used():
    assert kappa.cohen_kappa(np.zeros(5, dtype=bool), np.zeros(5, dtype=bool)) is None


def exports(tmp_path, first, second):
    return kappa.from_exports(export(tmp_path / "1.json", first), export(tmp_path / "2.json", second), allow_fixtures=True)


def test_kappa_is_defined_for_one_yes_in_many():
    a = np.zeros(1_000_000, dtype=bool)
    b = a.copy()
    a[0] = True
    assert kappa.cohen_kappa(a, b) == pytest.approx(0)
    assert kappa.cohen_kappa(a, a) == pytest.approx(1)


def test_agreement_depends_on_unit(tmp_path):
    one, two = exports(tmp_path, [task("FIXTURE-1", [("Insurance", FIRST)]), task("FIXTURE-2", [])],
                       [task("FIXTURE-2", []), task("FIXTURE-1", [("Insurance", SECOND)])])
    units = {u: kappa.agreement(one, two, u) for u in kappa.UNITS}
    assert units["contract"]["by_type"]["Insurance"]["kappa"] == pytest.approx(1.0)
    insurance = units["passage"]["by_type"]["Insurance"]
    assert (insurance["items"], insurance["first_yes"], insurance["second_yes"]) == (4, 1, 1)
    assert insurance["kappa"] == pytest.approx(-1 / 3)
    assert units["passage"]["by_type"]["Audit Rights"]["kappa"] is None
    text = kappa.report(units, [])
    assert "| Audit Rights | 2 | 0 | 0 | 0 | 100% | undefined |" in text
    assert "| Audit Rights | 4 | 0 | 0 | 0 | 100% | undefined |" in text


def test_passage_unit_uses_the_cuad_overlap_rule(tmp_path):
    assert kappa._overlaps is cuad_eval._overlaps
    half = len(B) // 2
    spans = {
        "one character into the next passage": ((FIRST[0], SECOND[0] + 1), [True, False]),
        "just under half of the next passage": ((FIRST[0], SECOND[0] + half - 1), [True, False]),
        "half of the next passage": ((FIRST[0], SECOND[0] + len(B) - half), [True, True]),
        "a short span inside one passage": ((SECOND[0] + 5, SECOND[0] + 12), [False, True]),
    }
    j = common.incontract_types().index("Insurance")
    for name, (span, expected) in spans.items():
        labelled = [task("FIXTURE-1", [("Insurance", span)])]
        one, _ = exports(tmp_path, labelled, labelled)
        assert kappa.decisions(one["FIXTURE-1"], common.incontract_types(), "passage")[:, j].tolist() == expected, name


def test_agreement_needs_the_same_contracts(tmp_path):
    with pytest.raises(ValueError, match="different contracts"):
        exports(tmp_path, [task("FIXTURE-1", [])], [task("FIXTURE-2", [])])
    one, two = exports(tmp_path, [task("FIXTURE-1", [])], [task("FIXTURE-1", [], text=TEXT + " x")])
    with pytest.raises(ValueError, match="different text"):
        kappa.agreement(one, two, "contract")


def test_command_refuses_fixtures_and_unrecorded_runs(tmp_path, monkeypatch):
    files = [str(export(tmp_path / f"{i}.json", [task("FIXTURE-1", [("Insurance", span)])]))
             for i, span in enumerate([FIRST, SECOND])]
    command = [sys.executable, kappa.__file__, "exports", *files]
    monkeypatch.delenv("RUN_DIR", raising=False)
    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode != 0 and "record_run.py" in result.stderr
    monkeypatch.setenv("RUN_DIR", str(tmp_path))
    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode != 0 and "test fixture" in result.stderr
    assert not (tmp_path / "kappa.json").exists()


def test_contracts_must_be_in_sources():
    with pytest.raises(SystemExit, match="FIXTURE-1"):
        common.require_in_corpus([{"title": "FIXTURE-1"}])


# ----- Bootstrap -----

def test_bootstrap_interval():
    c = np.array([[1, 1]] * 60 + [[0, 1]] * 40 + [[0, 0]] * 10)
    r = transfer_eval.summarise(c)
    assert (r["contracts"], r["contracts_with_label"], r["recall"]) == (110, 100, 0.6)
    # Close to the normal approximation, 0.6 +/- 1.96 * sqrt(0.6 * 0.4 / 100)
    assert r["ci95"] == pytest.approx([0.504, 0.696], abs=0.03)
    assert transfer_eval.summarise(c) == r  # same seed, same interval


def test_bootstrap_edge_cases():
    assert transfer_eval.summarise(np.array([[0, 0]] * 3))["recall"] is None
    assert transfer_eval.summarise(np.array([[1, 1]] * 3))["zero_width"]
    assert transfer_eval.summarise(np.array([[1, 1], [0, 0]]))["ci95"] == [1.0, 1.0]  # empty samples are left out


def test_difference():
    high, low = np.array([[1, 1]] * 90 + [[0, 1]] * 10), np.array([[1, 1]] * 50 + [[0, 1]] * 50)
    d = transfer_eval.difference(low, high)
    assert d["difference"] == pytest.approx(-0.4)
    assert d["ci95"][0] < -0.4 < d["ci95"][1] < 0
    assert transfer_eval.difference(np.array([[0, 0]]), high) is None


def test_report_has_only_shared_types():
    shared = transfer_eval.groups()["shared"]
    assert len(shared) == 14 and transfer_eval.groups()["india"] == common.incontract_types()[14:]
    # Invented scores for two test contracts; never written to research/results.
    scores = [{t: {"labelled": True, "found": i == 0, "predicted": int(i == 0)} for t in shared} for i in range(2)]
    results = transfer_eval.evaluate(scores, None)
    assert list(results) == ["All shared types", *shared]
    assert results["All shared types"]["recall"] == 0.5
    text = transfer_eval.report("TEST FIXTURE", 2, results, None)
    assert "undecided" not in text.lower()
    assert text.count("| shared |") == 14


def test_unknown_mapping_status_is_refused(monkeypatch):
    rows = common.load_mapping()
    rows[0] = {**rows[0], "status": "undecided"}
    monkeypatch.setattr(transfer_eval, "load_mapping", lambda: rows)
    with pytest.raises(ValueError, match="undecided"):
        transfer_eval.groups()


# ----- The export path on real data: CUAD's own labels in Label Studio's format -----

@pytest.mark.skipif(not DATA_FILE.exists(), reason="CUAD is not downloaded")
def test_cuad_survives_the_label_studio_format(tmp_path):
    cuad = load_contracts()
    tasks = [task(c["title"], [(t, s) for t, spans in c["gold"].items() for s in spans], c["text"], fixture=False)
             for c in cuad]
    assert common.load_export(export(tmp_path / "cuad.json", tasks)) == cuad


# ----- The committed annotation datasets (load_annotations) -----

def annotation_file(folder, contract_id, records, text=TEXT):
    folder.mkdir(exist_ok=True)
    data = {"contract_id": contract_id, "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            "text_length": len(text), "records": records}
    (folder / f"{contract_id}.json").write_text(json.dumps(data))
    return data


def rec(clause, span, labels):
    return {"clause_id": clause, "start": span[0], "end": span[1], "labels": labels, "confidence": None,
            "ambiguous": False}


@pytest.fixture
def annotations(tmp_path, monkeypatch):
    texts, folder = tmp_path / "anonymised", tmp_path / "adjudicated"
    texts.mkdir()
    (texts / "FIXTURE-1.txt").write_text(TEXT, encoding="utf-8")
    monkeypatch.setattr(common, "anonymised_ids", lambda: {"FIXTURE-1"})
    annotation_file(folder, "FIXTURE-1", [rec("FIXTURE-1-P001", FIRST, ["Insurance", "Audit Rights"]),
                                          rec("FIXTURE-1-P002", SECOND, ["Insurance"])])
    return folder, texts


def test_load_annotations_gives_the_load_export_form(annotations):
    folder, texts = annotations
    [c] = common.load_annotations(folder, texts)
    assert c == {"title": "FIXTURE-1", "text": TEXT, "gold": {"Insurance": [FIRST, SECOND], "Audit Rights": [FIRST]}}
    assert transfer_eval.clause_counts([c], ["Insurance", "Audit Rights", "Exclusivity"]) == {
        "Insurance": 2, "Audit Rights": 1, "Exclusivity": 0}


@pytest.mark.parametrize("change, message", [
    (lambda d: d.update(text_sha256="0" * 64), "different text"),
    (lambda d: d.update(text_length=d["text_length"] + 1), "different text"),
    (lambda d: d["records"][0].update(end=len(TEXT) + 5), "outside the text"),
    (lambda d: d["records"][0].update(labels=["Not A Type"]), "unknown clause type"),
    (lambda d: d.update(contract_id="FIXTURE-2"), "is for contract"),
])
def test_load_annotations_stops_on_any_mismatch(annotations, change, message):
    folder, texts = annotations
    path = folder / "FIXTURE-1.json"
    data = json.loads(path.read_text())
    change(data)
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match=message):
        common.load_annotations(folder, texts)


def test_load_annotations_requires_cleared_contracts(annotations, monkeypatch):
    folder, texts = annotations
    monkeypatch.setattr(common, "anonymised_ids", set)
    with pytest.raises(SystemExit, match="anonymised = yes"):
        common.load_annotations(folder, texts)


def test_report_counts_labelled_clauses_and_flags_few():
    shared, india = transfer_eval.groups()["shared"], transfer_eval.groups()["india"]
    scores = [{t: {"labelled": True, "found": i == 0, "predicted": int(i == 0)} for t in shared} for i in range(2)]
    results = transfer_eval.evaluate(scores, None)
    clauses = {t: 5 for t in shared + india} | {shared[0]: 4}
    text = transfer_eval.report("TEST FIXTURE", 2, results, {t: 1 for t in india}, clauses, "Labels: TEST FIXTURE.")
    assert f"| {shared[0]} | shared | 4 (fewer than 5) |" in text
    assert f"| {shared[1]} | shared | 5 |" in text and f"| All shared types |  | {5 * 13 + 4} |" in text
    assert "Labels: TEST FIXTURE." in text


# ----- transfer_failures.py -----

def test_transfer_failures_lists_misses_and_near_misses(annotations, monkeypatch):
    import transfer_failures as tf
    folder, texts = annotations
    contracts = common.load_annotations(folder, texts)  # Insurance on both passages, Audit Rights on the first
    bundle = {"types": ["Insurance", "Audit Rights", "Exclusivity"],
              "settings": {"Insurance": (0.9, 1), "Audit Rights": (0.8, 1), "Exclusivity": (0.8, 2)}}
    probs = np.array([[0.85, 0.95, 0.0], [0.30, 0.10, 0.0]])  # Insurance: best 0.85, close below 0.9
    monkeypatch.setattr(tf, "passages", lambda text: [FIRST, SECOND])
    monkeypatch.setattr(tf, "probabilities", lambda b, t: probs)  # passages x the bundle's types
    monkeypatch.setattr(tf, "score_classifier", lambda b, cs: (
        [{"Insurance": {"found": False}, "Audit Rights": {"found": True}}], 0.0))
    result = tf.analyse(bundle, contracts, folder, ("Insurance", "Audit Rights", "Exclusivity"))
    ins = result["Insurance"]
    assert (ins["threshold"], ins["top_k"]) == (0.9, 1)
    [row] = ins["contracts"]
    assert [x["clause_id"] for x in row["labelled_clauses"]] == ["FIXTURE-1-P001", "FIXTURE-1-P002"]
    assert row["best"] == {"score": 0.85, "start": FIRST[0], "end": FIRST[1]} and not row["found"]
    assert ins["summary"] == {"contracts_with_label": 1, "found": 0, "missed": 1, "missed_close": 1,
                              "missed_close_on_labelled_clause": 1, "missed_with_a_passage_over_threshold": 0}
    assert result["Audit Rights"]["summary"]["found"] == 1
    assert result["Exclusivity"]["contracts"] == []  # no contract has the type
    text = tf.report(result)
    assert "| Insurance | 0.9 | 1 | 1 | 0 | 1 | 1 | 1 | 0 |" in text and "0.850" in text
    tf.check_no_text([{"contract_id": "x", "text": text}], {"FIXTURE-1": TEXT})  # no contract text
    assert A in tf.private_report(result, contracts)


def test_close_means_at_most_0_1_below_the_threshold():
    import transfer_failures as tf
    assert tf.close(0.8, 0.9) and tf.close(0.85, 0.9)
    assert not tf.close(0.79, 0.9) and not tf.close(0.9, 0.9) and not tf.close(None, 0.9)


def test_only_keeps_the_named_contracts_and_refuses_unknown_ones():
    contracts = [{"title": "FIXTURE-1"}, {"title": "FIXTURE-2"}, {"title": "FIXTURE-3"}]
    assert transfer_eval.only(contracts, None) == contracts
    assert transfer_eval.only(contracts, ["FIXTURE-3", "FIXTURE-1"]) == [contracts[0], contracts[2]]
    with pytest.raises(ValueError, match="FIXTURE-9"):
        transfer_eval.only(contracts, ["FIXTURE-1", "FIXTURE-9"])


def test_precision_and_f1_at_contract_level():
    t = "Insurance"
    # Invented scores for four test contracts; never written to research/results.
    scores = [{t: {"labelled": True, "found": True, "predicted": 1}},    # correct
              {t: {"labelled": True, "found": False, "predicted": 2}},   # labelled, but the prediction is elsewhere
              {t: {"labelled": False, "found": False, "predicted": 1}},  # predicted without a label
              {t: {"labelled": True, "found": False, "predicted": 0}}]   # missed
    q = transfer_eval.precision_f1(transfer_eval.pf_counts(scores, [t]))
    assert (q["found"], q["labelled"], q["predicted"]) == (1, 3, 3)
    assert (q["false_positives_without_label"], q["false_positives_labelled_but_missed"]) == (1, 1)
    assert q["precision"] == pytest.approx(1 / 3) and q["f1"] == pytest.approx(2 * 1 / (3 + 3))
    assert q["precision_ci95"][0] <= q["precision"] <= q["precision_ci95"][1]
    assert q == transfer_eval.precision_f1(transfer_eval.pf_counts(scores, [t]))  # same seed, same interval
    none = transfer_eval.precision_f1(np.array([[0, 2, 0, 0]]))
    assert none["precision"] is None and none["f1"] == 0.0
