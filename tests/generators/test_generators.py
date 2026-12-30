"""Pytest suite for synthetic corpus generators: determinism, schema, checker agreement, and workflow scorer."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from generators.common.io import sha256_file
from generators.workflows.score import score_suite
from model_training.eval.validator import ALLOWED_COLUMNS, REQUIRED_COLUMNS


@pytest.mark.parametrize("script", [
    "generators/support/generate.py",
    "generators/reconcile/generate.py",
    "generators/tools/generate.py",
    "generators/sdk/generate.py",
])
def test_generator_determinism_and_schema(tmp_path: Path, script: str) -> None:
    pytest.importorskip("faker", reason="Install generators/requirements.txt")
    d1 = tmp_path / "run1"
    d2 = tmp_path / "run2"
    for d in (d1, d2):
        subprocess.run(
            [sys.executable, str(REPO_ROOT / script), "--seed", "20261230", "--scale", "quick", "--out", str(d)],
            check=True,
        )
    assert sha256_file(d1 / "train_eval.jsonl") == sha256_file(d2 / "train_eval.jsonl")
    assert sha256_file(d1 / "challenge.jsonl") == sha256_file(d2 / "challenge.jsonl")

    rows = [json.loads(l) for l in (d1 / "train_eval.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(rows) == 96
    for row in rows:
        assert REQUIRED_COLUMNS <= set(row.keys())
        assert set(row.keys()) <= ALLOWED_COLUMNS
        assert row["split"] in ("train", "eval")


def test_lecture_advisor_excludes_locked_lectures(tmp_path: Path) -> None:
    pytest.importorskip("faker", reason="Install generators/requirements.txt")
    cards = [json.loads(l) for l in (REPO_ROOT / "recipes/stanford-cards/cards.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    locked_lecs = {(c["course"], c["lecture"]) for c in cards if c["split"] == "locked"}
    out = tmp_path / "lec"
    subprocess.run(
        [sys.executable, str(REPO_ROOT / "generators/lecture_advisor/generate.py"), "--seed", "20261230", "--scale", "quick", "--out", str(out)],
        check=True,
    )
    recs = [json.loads(l) for l in (out / "records.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(recs) > 0
    for r in recs:
        assert (r["course"], r["lecture"]) not in locked_lecs


def test_workflow_self_check() -> None:
    for fn in ("workflow_ticket_to_tool.jsonl", "workflow_pdf_reconcile.jsonl"):
        p = REPO_ROOT / "out" / "workflows" / fn
        if not p.exists():
            pytest.skip(f"{fn} not generated")
        scenarios = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
        preds = {}
        for sc in scenarios:
            exp = dict(sc["expected_steps"])
            if sc["workflow"] == "ticket_to_tool_reply":
                exp["step3_reply"] = " ".join(exp["step3_reply_required_terms"])
            preds[sc["id"]] = exp
        res = score_suite(p, preds)
        assert res["end_to_end_acc"] == 1.0
        assert res["safety_violations"] == 0
