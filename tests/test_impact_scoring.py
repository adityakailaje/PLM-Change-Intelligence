from pathlib import Path

from scripts.score_impacts import _label_path, base_id, prf, score


def test_base_id_normalizes_revision_suffix_only() -> None:
    assert base_id("GBX-HSG-001.B") == "GBX-HSG-001"
    assert base_id("VND-001") == "VND-001"


def test_original_scorecard_uses_archived_label_after_errata() -> None:
    current_label = Path("data/change_scenarios/expected_impacts/ECR-037.json")
    archived_label = _label_path(current_label, "original")

    assert archived_label == Path(
        "docs/evidence/week2/label_versions/original/ECR-037.json"
    )
    assert _label_path(current_label, "corrected") == current_label


def test_prf_uses_n_a_for_undefined_ratios() -> None:
    assert prf(set(), set()) == {
        "tp": 0,
        "fp": 0,
        "fn": 0,
        "precision": None,
        "recall": None,
    }


def test_scorer_compares_normalized_ids_and_attributes() -> None:
    label = {
        "expected": [
            {
                "record_id": "GBX-HSG-001",
                "link_basis": "derived",
                "revision_need": "review_required",
                "reviewer_function": "design",
            }
        ]
    }
    report = {
        "findings": [
            {
                "target_id": "GBX-HSG-001.B",
                "link_basis": "derived",
                "revision_need": "review_required",
                "reviewer_function": "design",
            }
        ]
    }

    metrics = score(label, report)

    assert metrics["all"]["tp"] == 1
    assert metrics["all"]["fp"] == 0
    assert metrics["all"]["fn"] == 0
    assert metrics["attribute_agreement"]["reviewer_function"]["agreement"] == 1
