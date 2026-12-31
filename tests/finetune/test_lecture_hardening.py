from types import SimpleNamespace

import pytest

from model_training.cli.finetune.evaluators import grounded


def test_contract_binds_actual_gate_and_selection_code(tmp_path, monkeypatch):
    task = SimpleNamespace()
    before = grounded.contract_extras(task)
    replacement = tmp_path / "gate.py"
    replacement.write_text("changed gate")
    monkeypatch.setattr(grounded.gate, "__file__", str(replacement))
    after = grounded.contract_extras(task)
    assert before["gate"] != after["gate"]
    assert before["selection_code"] == after["selection_code"]
    assert before["selection_code"] != before["grader"]


def test_source_bound_card_audit_fails_when_excerpt_changed():
    # The corpus integration test covers pinned source bytes; this separate
    # test covers a fabricated card excerpt even if its own local hash exists.
    from model_training.cli.finetune.corpus import source_bindings

    card = {"id": "card", "course": "cs229", "lecture": "l01", "split": "train",
            "source": {"text": "fabricated"}}
    chunks = [{"course_id": "cs229", "lecture": 1, "text": "authentic lecture"}]
    with pytest.raises(ValueError, match="not verbatim"):
        source_bindings([card], chunks)
    card["source"]["text"] = "authentic"
    chunks[0]["quarantine"] = ["non_instructor_or_unverified_role"]
    counts = source_bindings([card], chunks)
    assert counts["quarantine_flags_by_card"]["non_instructor_or_unverified_role"] == 1


def test_review_scorecard_reports_only_paired_applicable_labels():
    from model_training.stanford.scorecard import DIMENSIONS, scorecard
    empty = dict.fromkeys(DIMENSIONS)
    case = {"id": "case", "lecture": "cs229/l01", "reviewer": "reviewer-a",
            "base": dict(empty, supported=False), "adapter": dict(empty, supported=True)}
    report = scorecard({"regime": "provided_excerpt", "dataset_sha256": "a" * 64, "cases": [case]})
    assert report["dimensions"]["supported"]["improved"] == 1
    assert report["dimensions"]["citation_correct"]["paired"] == 0
    assert report["status"] == "user_supplied_annotations_unverified"
    case["base"]["supported"] = 1
    with pytest.raises(ValueError, match="true, false or null"):
        scorecard({"regime": "provided_excerpt", "dataset_sha256": "a" * 64, "cases": [case]})


def test_overlap_counts_cross_split_pairs_only():
    from model_training.cli.finetune.corpus import cross_split_overlap
    cards = [{"split": split, "source": {"text": "one two three four five"}}
             for split in ("train", "train", "locked")]
    report = cross_split_overlap(cards)
    assert report["exact_pairs"] == 2 and report["near_pairs"] == 2


def test_scorecard_cli_reads_local_annotations(tmp_path):
    import json
    from typer.testing import CliRunner
    from model_training.cli.finetune.app import app
    from model_training.stanford.scorecard import DIMENSIONS

    marks = dict.fromkeys(DIMENSIONS)
    payload = {"regime": "provided_excerpt", "dataset_sha256": "b" * 64,
               "cases": [{"id": "q1", "lecture": "cs229/l01", "reviewer": "r1",
                          "base": dict(marks, supported=False),
                          "adapter": dict(marks, supported=True)}]}
    path = tmp_path / "review.json"
    path.write_text(json.dumps(payload))
    result = CliRunner().invoke(app, ["lecture-scorecard", str(path), "--json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["data"]["dimensions"]["supported"]["improved"] == 1


def test_blinded_review_score_rejects_tampering(monkeypatch):
    from model_training.stanford import review_packet
    from model_training.stanford.scorecard import DIMENSIONS

    monkeypatch.setattr(review_packet.secrets, "randbelow", lambda _: 0)
    case = {"id": "cs229-l01-c1--lecture-advisor--answer", "prompt": "question",
            "reference": "reference", "baseline": "base answer", "adapter": "adapted answer"}
    packet, key = review_packet.blind([case])
    assert packet["cases"][0]["A"] == "base answer"
    fields = dict.fromkeys(DIMENSIONS)
    annotations = {"reviewer": "reviewer-1", "cases": [{"id": case["id"],
                   "A": dict(fields, supported=False), "B": dict(fields, supported=True)}]}
    result = review_packet.summarize(packet, key, annotations)
    assert result["coverage_complete"] and result["dimensions"]["supported"]["improved"] == 1
    packet["cases"][0]["A"] = "tampered"
    with pytest.raises(ValueError, match="packet changed"):
        review_packet.summarize(packet, key, annotations)


def test_review_packet_cli_creates_private_files(tmp_path, monkeypatch):
    from typer.testing import CliRunner
    from model_training.cli.finetune import app, launch
    from model_training.cli.finetune import catalog, storage

    folder = tmp_path / "run" / "finetune"
    folder.mkdir(parents=True)
    (folder / "verification.json").write_text("verified")
    record = SimpleNamespace(run_id="run")
    monkeypatch.setattr(app, "get_service", lambda: object())
    monkeypatch.setattr(launch, "local", lambda *_: record)
    monkeypatch.setattr(catalog, "identify", lambda _: (SimpleNamespace(key="lecture-advisor"), "pilot"))
    monkeypatch.setattr(storage, "directory", lambda *_: folder)
    monkeypatch.setattr(app, "examples", lambda *_: {"examples": [
        {"id": "cs229-l01-c1--lecture-advisor--answer", "prompt": "p", "reference": "r",
         "baseline": "before", "adapter": "after"}]})
    result = CliRunner().invoke(app.app, ["lecture-review-pack", "run"])
    assert result.exit_code == 0, result.output
    paths = list((folder / "review-packets").iterdir())
    assert len(paths) == 1
    assert (paths[0] / "key.json").stat().st_mode & 0o077 == 0
    assert storage.read(paths[0] / "packet.json")["cases"][0]["id"].startswith("cs229")
