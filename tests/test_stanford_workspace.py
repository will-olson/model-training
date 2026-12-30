"""Stanford datasets, lecture isolation, mode switch and theme contrast."""

import json
from pathlib import Path

from fastapi.testclient import TestClient

from model_training.api import create_app
from model_training.eval import load_rows
from model_training.recipes import RecipeRegistry
from model_training.stanford.gate import grouped_verdict, lecture_id
from model_training.stanford.workspace import check_cards, load_cards, search
from tests.conftest import build_test_service

ROOT = Path(__file__).resolve().parents[1]


def contrast(foreground, background):
    def channel(value):
        value = value / 255
        return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4

    def luminance(color):
        rgb = [channel(int(color[i:i + 2], 16)) for i in (1, 3, 5)]
        return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]

    lighter, darker = sorted((luminance(foreground), luminance(background)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def test_cards_are_lecture_separated_and_quotes_match():
    cards = load_cards()
    assert len(cards) == 615
    lectures = {}
    excerpts = set()
    for card in cards:
        key = f"{card['course']}/{card['lecture']}"
        lectures.setdefault(key, card["split"])
        assert lectures[key] == card["split"]
        assert card["quote"] in card["source"]["text"]
        assert "[inaudible]" not in card["quote"].casefold()
        assert card["source"]["text"] not in excerpts
        excerpts.add(card["source"]["text"])
        if card["course"] == "cs157":
            raise AssertionError("CS157 must stay excluded")
    assert len(lectures) == 205
    report = check_cards()
    assert report["review_status"] == "ai_drafted_not_human_verified"
    assert report["rows"]["lecture-check"] == {"pilot": 1395, "locked": 450}


def test_quick_and_pilot_datasets_match_the_grounded_metric():
    registry = RecipeRegistry()
    for key, limit in (("lecture-check", 128), ("lecture-advisor", 256)):
        spec = registry.get(key)
        assert spec.collection == "stanford"
        assert spec.metric == "grounded"
        assert spec.generation_limit == limit
        rows = load_rows(registry.dataset_path(key), spec.metric)
        assert {row["split"] for row in rows} == {"train", "eval"}
        assert sum(row["split"] == "train" for row in rows) == 64
        assert sum(row["split"] == "eval" for row in rows) == 32
        locked = list((ROOT / "recipes" / key / "locked.jsonl").read_text().splitlines())
        assert len(locked) == 450
        train_lectures = {lecture_id(row["id"]) for row in rows if row["split"] == "train"}
        locked_lectures = {lecture_id(json.loads(line)["id"]) for line in locked}
        assert not train_lectures & locked_lectures


def test_lecture_grouped_pass_rule():
    flags = {}
    for lecture in range(30):
        for item in range(3):
            flags[f"cs229-l{lecture:02d}-c{item + 1}--lecture-check--supported"] = [0, 1]
            flags[f"cs229-l{lecture:02d}-c{item + 1}--lecture-check--not_covered"] = [1, 1]
    verdict = grouped_verdict(flags)
    assert verdict["decision"] == "pass"
    weaker = {key: [1, 0] if key.endswith("supported") else value for key, value in flags.items()}
    assert grouped_verdict(weaker)["decision"] == "fail"


def test_mode_switch_and_theme_contrast():
    html = (ROOT / "src/model_training/web/index.html").read_text()
    assert 'data-mode="quick"' in html and 'data-mode="stanford"' in html and 'data-mode="studio"' in html
    css = (ROOT / "src/model_training/web/stanford.css").read_text()
    assert "#7a1f2b" in css and "#2f6b4a" in css
    assert contrast("#ffffff", "#7a1f2b") >= 4.5
    assert contrast("#fffaf8", "#1b1013") >= 4.5
    assert contrast("#34191f", "#ffffff") >= 4.5


def test_stanford_status_search_and_review_endpoints(tmp_path, monkeypatch):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.setattr("model_training.core.auth.hf_get_cached_token", lambda: None)
    svc, api = build_test_service(tmp_path)
    client = TestClient(create_app(svc))
    status = client.get("/api/v1/stanford/status")
    assert status.status_code == 200
    assert status.json()["cards"]["count"] == 615
    found = client.post("/api/v1/stanford/search", json={"query": "gradient descent learning"})
    assert found.status_code == 200
    assert found.json()["results"]
    review = client.get("/api/v1/stanford/review")
    assert review.status_code == 200
    assert len(review.json()["cards"]) == 150
    menu = client.get("/api/v1/guided?collection=stanford").json()
    ids = {job["id"] for model in menu for job in model["jobs"]}
    assert "qwen-lecture-check-quick" in ids
    general = client.get("/api/v1/guided").json()
    general_ids = {job["id"] for model in general for job in model["jobs"]}
    assert "qwen-lecture-check-quick" not in general_ids
    assert not api.submitted_jobs
    hits = search("convex optimality")
    assert hits["results"]
