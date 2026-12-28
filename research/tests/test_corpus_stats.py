"""corpus_stats.py on made-up contracts (no corpus text is used)."""

import csv
import hashlib
import json

import corpus_stats
import pytest


def _write(tmp_path, texts: dict[str, str], clause_ids: dict[str, list[str]]):
    text_dir, ann_dir = tmp_path / "text", tmp_path / "ann"
    text_dir.mkdir()
    ann_dir.mkdir()
    for cid, text in texts.items():
        (text_dir / f"{cid}.txt").write_text(text, encoding="utf-8")
        records = [{"clause_id": c, "start": 0, "end": 1, "labels": [], "confidence": 1.0, "ambiguous": False}
                   for c in clause_ids[cid]]
        (ann_dir / f"{cid}.json").write_text(json.dumps({
            "contract_id": cid, "text_sha256": hashlib.sha256(text.encode()).hexdigest(),
            "text_length": len(text), "records": records}), encoding="utf-8")
    return text_dir, ann_dir


def _rows():
    return [{"contract_id": "T-1", "contract_type": "lease", "source": "https://www.sec.gov/a.htm",
             "doc_kind": "signed", "anonymised": "yes"},
            {"contract_id": "T-2", "contract_type": "loan", "source": "https://bank.example/b.pdf",
             "doc_kind": "standard_format", "anonymised": "yes"}]


def test_counts_words_by_white_space_and_distinct_clauses(tmp_path):
    texts = {"T-1": "The Lessee [NAME] shall pay\nrent.", "T-2": "  one\ttwo  "}
    text_dir, ann_dir = _write(tmp_path, texts, {"T-1": ["T-1-P001", "T-1-P002", "T-1-P002"], "T-2": ["T-2-P001"]})
    per = [corpus_stats.contract_stats(r, text_dir, ann_dir) for r in _rows()]
    assert [(c["words"], c["clauses"], c["source_host"]) for c in per] == [(6, 2, "www.sec.gov"), (2, 1, "bank.example")]
    s = corpus_stats.summarise(per)
    assert (s["contracts"], s["words"], s["clauses"]) == (2, 8, 3)
    assert s["by_kind"]["lease"] == {"contracts": 1, "words": 6, "clauses": 2}
    assert s["by_doc_kind"]["standard_format"]["contracts"] == 1
    assert "T-1 | lease | signed | www.sec.gov | 6 | 2" in corpus_stats.report(s, per)


def test_only_cleared_rows_are_used(tmp_path):
    path = tmp_path / "sources.csv"
    rows = _rows() + [{**_rows()[0], "contract_id": "T-3", "anonymised": "no"}]
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    assert [r["contract_id"] for r in corpus_stats.cleared_rows(path)] == ["T-1", "T-2"]


def test_mismatched_text_or_missing_file_stops(tmp_path):
    text_dir, ann_dir = _write(tmp_path, {"T-1": "a b"}, {"T-1": ["T-1-P001"]})
    (text_dir / "T-1.txt").write_text("a b c", encoding="utf-8")
    with pytest.raises(ValueError, match="different text"):
        corpus_stats.contract_stats(_rows()[0], text_dir, ann_dir)
    with pytest.raises(ValueError, match="no annotation file"):
        corpus_stats.contract_stats(_rows()[1], text_dir, ann_dir)
