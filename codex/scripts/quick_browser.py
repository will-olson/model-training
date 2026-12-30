"""Optional Playwright smoke test. Use a fake Hub and a temporary run registry."""

import json
from pathlib import Path
import shutil
import socket
import tempfile
import threading
from unittest.mock import patch

import uvicorn
from playwright.sync_api import sync_playwright

from model_training.api import create_app
from model_training.eval import paired
from tests.conftest import build_test_service, FakeHfApi


class BrowserHub(FakeHfApi):
    def snapshot_download(self, *args, **kwargs):
        super().snapshot_download(*args, **kwargs)
        path = Path(kwargs["local_dir"]) / "report.json"
        report = json.loads(path.read_text())
        ids = json.loads(self.registry.oracle_path(report["recipe"]).read_text())
        report.update(
            paired({k: int(i < 8) for i, k in enumerate(ids)}, {k: int(i < 24) for i, k in enumerate(ids)})
        )
        path.write_text(json.dumps(report))


def check(url, hub):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page(viewport={"width": 375, "height": 840})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url)
        page.wait_for_selector(".q-stats")
        assert page.is_visible("#q-pilot")
        for width in [320, 375, 768, 1280]:
            page.set_viewport_size({"width": width, "height": 900})
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), width
        page.select_option("#q-model", "inkling-mini")
        page.wait_for_selector("#q-pack")
        page.select_option("#q-model", "qwen-small")
        page.fill("#q-token", "hf_fakebrowser123456789")
        page.click("#q-connect")
        page.click("#q-start")
        page.wait_for_function("""document.querySelector('#q-start').innerText.includes('Confirm')""")
        assert not hub.submitted_jobs
        page.click("#q-start")
        page.wait_for_selector("#q-results h2")
        assert len(hub.submitted_jobs) == 1 and "75.0%" in page.inner_text("#q-results")
        assert "/tester/mt-intent-" in page.get_by_text("Open Hub adapter").get_attribute("href")
        assert "/datasets/tester/" in page.get_by_text("Open Hub dataset").get_attribute("href")
        page.get_by_text("Review another seed").click()
        page.wait_for_function("""document.querySelector('#q-review').innerText.includes('Seed 43')""")
        page.click("#mode-link")
        page.wait_for_selector(".studio-price")
        assert page.locator(".model-card").count() == 7
        assert page.locator('[data-job="qwen-small-intent"]').get_attribute("aria-pressed") == "true"
        # Verify every Quick pairing is also reachable under the same model in Studio.
        menu = page.request.get(url + "/api/v1/guided").json()
        for model in menu:
            if model["external"]:
                continue
            page.click(f'[data-model="{model["id"]}"]')
            for job in model["jobs"]:
                page.click(f'[data-job="{job["id"]}"]')
                page.wait_for_selector(".studio-price")
                assert job["id"] in page.text_content("#cli-mirror-code")
                assert model["repo"] in page.inner_text(".studio-review")
        page.click('[data-model="nemotron"]')
        page.wait_for_selector(".studio-price")
        assert page.locator(".job-card").count() == 4
        assert page.locator("#f-variant option").count() == 3
        page.select_option("#f-variant", "nemotron-dpo-crm")
        page.wait_for_selector(".studio-price")
        assert "DPO" in page.inner_text(".studio-review")
        page.click("#arm-launch-btn")
        page.wait_for_selector("#confirm-launch-btn")
        page.click('[data-job="nemotron-invoice"]')
        page.wait_for_selector(".studio-price")
        assert not page.locator("#confirm-launch-btn").count()
        assert "total_cents" in page.inner_text("#job-example code")
        assert "nemotron-invoice" in page.text_content("#cli-mirror-code")
        page.click('[data-model="mistral"]')
        page.wait_for_selector(".studio-price")
        assert "mistral-invoice" in page.text_content("#cli-mirror-code")
        assert "mistralai/" in page.inner_text(".studio-review")
        page.click(".other-jobs summary")
        page.select_option("#other-task", "intent")
        page.wait_for_selector(".studio-price")
        custom = page.text_content("#cli-mirror-code")
        assert "--recipe intent" in custom and "--model mistral" in custom and "--preset" not in custom
        page.click('[data-model="qwen"]')
        page.click('[data-job="qwen-course-u02"]')
        page.wait_for_selector("#f-through")
        assert not page.locator("#custom-ds-file").count()
        page.click('[data-model="orchestrator"]')
        page.click('[data-job="orchestrator-tools"]')
        page.wait_for_selector(".studio-price")
        assert "orchestrator-tools" in page.text_content("#cli-mirror-code")
        for width in [320, 375, 768, 1061, 1280]:
            page.set_viewport_size({"width": width, "height": 900})
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), width
        page.set_viewport_size({"width": 375, "height": 840})
        page.select_option("#f-model", "llama")
        page.wait_for_selector(".studio-price")
        assert "llama-tools" in page.text_content("#cli-mirror-code")
        assert page.locator("#f-model").input_value() == "llama"
        page.click("#mode-link")
        page.wait_for_selector("#q-model")
        page.wait_for_selector(".q-stats")
        assert page.input_value("#q-job") == "llama-tools"
        assert len(hub.submitted_jobs) == 1 and not errors, errors
        browser.close()


def main():
    with tempfile.TemporaryDirectory() as folder, socket.socket() as sock:
        service, hub = build_test_service(Path(folder), BrowserHub())
        hub.registry = service.registry
        sock.bind(("127.0.0.1", 0))
        sock.listen()
        server = uvicorn.Server(uvicorn.Config(create_app(service), log_level="error"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            check(f"http://127.0.0.1:{sock.getsockname()[1]}", hub)
        finally:
            server.should_exit = True
            thread.join(timeout=5)


if __name__ == "__main__":
    with (
        patch.dict("os.environ", {"HF_TOKEN": ""}),
        patch("model_training.core.auth.hf_get_cached_token", return_value=None),
    ):
        main()
