"""Retrain the CUAD clause classifier, measure its training energy, and score it on CUAD's test contracts.

Run from backend/:

    venv/bin/python ../research/scripts/record_run.py --name cuad-classifier -- \
        python ../research/scripts/train_classifier.py

Training code and scoring rule are the existing ones (backend/evaluation/). Only training is measured,
including threshold tuning; the download and the scoring are not. CodeCarbon runs in offline mode with
India's grid, so the computer's location is not looked up online. The earlier results in
backend/evaluation/results/ are not read or changed.
"""

import json
import shutil

from codecarbon import OfflineEmissionsTracker
from common import run_dir, sha256

from app.services.ai.clause_classifier import MODEL_FILE
from evaluation.clause_classifier import near_duplicates, score_classifier, train
from evaluation.cuad_eval import _rate, _totals, download_cuad, load_contracts


def recall(scores: list[dict], types: list[str]) -> dict:
    t = _totals(scores, types)
    return {"labelled": t["labelled"], "found": t["found"], "recall": _rate(t["found"], t["labelled"]),
            "findings": t["predicted"], "findings_matching_a_label": t["correct"],
            "share_matching_a_label": _rate(t["correct"], t["predicted"])}


def main() -> None:
    out = run_dir()
    data = {m: sha256(download_cuad(m)) for m in ("train_separate_questions.json", "test.json")}

    tracker = OfflineEmissionsTracker(
        country_iso_code="IND", project_name="lexflow-cuad-classifier", output_dir=str(out), save_to_api=False,
    )
    tracker.start()
    try:
        bundle = train()
    finally:
        emissions = tracker.stop()
    shutil.copy2(MODEL_FILE, out / MODEL_FILE.name)

    test = load_contracts()
    types = bundle["types"]
    scores, _ = score_classifier(bundle, test)
    strict, _ = score_classifier(bundle, test, strict=True)
    duplicate = near_duplicates(test, load_contracts("train_separate_questions.json"))
    metrics = {
        "data_sha256": data,
        "model_sha256": sha256(MODEL_FILE),
        "training_contracts": bundle["training_contracts"],
        "training_passages": bundle["training_passages"],
        "test_contracts": len(test),
        "all_types": recall(scores, types),
        "all_types_strict_matching": recall(strict, types),
        "near_duplicate_test_contracts": int(sum(duplicate)),
        "all_types_without_near_duplicates": recall([s for s, d in zip(scores, duplicate) if not d], types),
        "by_type": {t: {**recall(scores, [t]), "threshold": bundle["settings"][t][0],
                        "max_passages": bundle["settings"][t][1]} for t in types},
        "training_emissions_kg_co2eq": emissions,
        "note": "Share matching a label is a lower bound on precision: CUAD does not label every fitting passage.",
    }
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
