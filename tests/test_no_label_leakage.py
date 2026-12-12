from pathlib import Path


def test_application_code_does_not_read_labels_or_hardcode_scenario_ids() -> None:
    repository_root = Path(__file__).resolve().parents[1]
    app_root = repository_root / "app"
    protected_ids = {
        line.strip()
        for line in (repository_root / "data/change_scenarios/protected_ids.txt")
        .read_text(encoding="utf-8")
        .splitlines()
        if line.strip() and not line.startswith("#")
    }

    for source_path in app_root.rglob("*.py"):
        source = source_path.read_text(encoding="utf-8")
        assert "expected_impacts" not in source, source_path
        assert "defect_manifest" not in source, source_path
        for record_id in protected_ids:
            assert record_id not in source, f"{source_path} hard-codes {record_id}"
