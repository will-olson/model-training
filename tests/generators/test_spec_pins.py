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
