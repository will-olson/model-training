import json
from pathlib import Path

import pytest

from model_training.cli.specialize.challenge import score, suite
from model_training.cli.specialize.replay import challenge_report
from model_training.eval import canonical, digest


def test_suite():
    rows = suite()
    assert len(rows) == len({r["prompt"] for r in rows}) == 24
    assert len({r["pair"] for r in rows}) == 12
    for pack in ["data", "pilot", "locked"]:
        prompts = {
            json.loads(line)["prompt"]
            for line in Path(f"recipes/tool-router/{pack}.jsonl")
            .read_text()
            .splitlines()
        }
        assert not prompts.intersection(r["prompt"] for r in rows)
    assert (
        digest(canonical(rows).encode())
        == "74aa4851ffc6c69b970aceff70a120a7c6ac7af077db2302bef6f554b0bc8007"
    )


def test_scoring(tmp_path):
    rows = suite()
    outputs = {
        k: {r["id"]: r["target"] for r in rows} for k in ("base", "control", "adapter")
    }
    assert score(rows, outputs)["summary"]["control"]["correct"] == 24
    outputs["adapter"]["policy-0-1"] = "invalid"
    outputs["adapter"]["limit-0-0"] = outputs["adapter"]["limit-0-0"].replace(
        "13", '"13"'
    )
    result = score(rows, outputs)
    assert result["summary"]["adapter"]["correct"] == 22
    assert result["summary"]["adapter"]["policy_failures"] == 1
    assert "refusals" in result["advice"]
    folder = tmp_path / "adapter"
    folder.mkdir()
    original = json.dumps({"model": "tiny", "revision": "r", "artifacts": {}})
    (folder / "report.json").write_text(original)
    reply = {
        "outputs": outputs,
        "selection": {"selected": "brief"},
        "device": "cpu",
        "dtype": "float32",
        "limit": 128,
        "do_sample": False,
        "worker_sha256": "abc",
    }
    report, path = challenge_report(folder, rows, reply)
    assert path.stat().st_mode & 0o077 == 0
    assert json.loads(path.read_text()) == report
    assert (folder / "report.json").read_text() == original
    del outputs["adapter"]["policy-0-1"]
    with pytest.raises(ValueError):
        score(rows, outputs)
    outputs["adapter"]["extra"] = "{}"
    with pytest.raises(ValueError):
        score(rows, outputs)
    with pytest.raises(ValueError):
        score(rows + rows[:1], outputs)


def test_calibration_is_separate():
    from model_training.cli.specialize.challenge import select_control, selection_rows

    rows = selection_rows()
    assert not {r["prompt"] for r in rows}.intersection(r["prompt"] for r in suite())
    correct = {r["id"]: r["target"] for r in rows}
    wrong = dict.fromkeys(correct, "")
    assert (
        select_control(rows, {"brief": correct, "explicit": wrong})["selected"]
        == "brief"
    )
    with pytest.raises(ValueError):
        select_control(rows, {"brief": {}, "explicit": wrong})
