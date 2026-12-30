from model_training.cli.finetune.evaluators import portfolio_adapter


def test_functional_scoring_does_not_invent_flags_or_pass_without_selection(monkeypatch):
    prepared = {"manifest": {"metric": "python"}, "sandbox_image": "python@sha256:abc"}
    result = {"baseline": 0.2, "candidate": 0.8, "gain": 0.6,
              "interval": [0.3, 0.9], "bootstrap": {"families": 50}, "groups": [],
              "gate": {"decision": "inconclusive"}}
    monkeypatch.setattr(portfolio_adapter.portfolio_code, "compare_predictions", lambda *a, **k: result)
    monkeypatch.setattr(portfolio_adapter, "_flags", lambda *a: (_ for _ in ()).throw(AssertionError("AST flags used")))
    summary, flags = portfolio_adapter.score((None, prepared, []), {"base": {}, "adapter": {}}, {"selected": "base"})
    assert summary["decision"] == "inconclusive"
    assert summary["gate"]["decision"] == "inconclusive"
    assert summary["improved"] is None and summary["regressed"] is None
    assert flags == {}
