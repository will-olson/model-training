from generators.audit_independent.spec_pins import check_spec_pins


def test_committed_audit_specs_match_declared_historical_pins():
    results = check_spec_pins()
    assert results
    assert all(result["matches"] for result in results.values())
    assert results["kestrel_reconcile"]["path"].startswith("historical/")


def test_missing_and_altered_spec_do_not_pass(tmp_path):
    assert not any(row["matches"] for row in check_spec_pins(tmp_path).values())
    (tmp_path / "support_policy_v2.yaml").write_text("changed")
    result = check_spec_pins(tmp_path)["vespera_support"]
    assert result["observed"] is not None
    assert not result["matches"]


def test_reproducer_refuses_an_existing_output_directory(tmp_path):
    import subprocess
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    marker = tmp_path / "existing.txt"
    marker.write_text("leave intact")
    result = subprocess.run(
        [sys.executable, str(root / "codex/scripts/reproduce_bot_data.py"),
         "vespera-support", "--out", str(tmp_path)],
        capture_output=True, text=True,
    )
    if "No module named 'faker'" in result.stderr:
        import pytest
        pytest.skip("Install generators/requirements.txt")
    assert result.returncode == 2
    assert "already exists" in result.stderr
    assert marker.read_text() == "leave intact"


def test_rederive_rejects_a_mismatched_declared_spec(monkeypatch):
    import pytest
    from generators.audit_independent import api, spec_pins

    monkeypatch.setattr(spec_pins, "check_spec_pins", lambda: {"vespera_support": {"matches": False}})
    with pytest.raises(ValueError, match="specification pin mismatch"):
        api.rederive("support_escalation", {"prompt": "", "target": ""})
