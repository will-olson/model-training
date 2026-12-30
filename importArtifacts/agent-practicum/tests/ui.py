from playwright.sync_api import sync_playwright
from pathlib import Path
import os, json

with sync_playwright() as p:
    b = p.chromium.launch(
        executable_path=os.getenv("CHROMIUM") or None, args=["--no-sandbox", "--disable-gpu"]
    )
    page = b.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(Path("index.html").resolve().as_uri())
    for w in (390, 1366):
        page.set_viewport_size(dict(width=w, height=970))
        page.evaluate("k='qwen';go(0)")
        page.screenshot(path=f"/tmp/overview{w}.png", full_page=True)
        for i in range(8):
            page.locator("nav button").nth(i).click()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (w, i)
            if i in (2, 3, 4, 6):
                for j in range(5):
                    page.locator(".logos button").nth(j).click()
                    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                        w,
                        i,
                        j,
                    )
            if i == 3:
                page.locator("#dataset").set_input_files("kits/nemotron/data.jsonl")
                page.wait_for_function(
                    "document.querySelector('#audit').textContent.includes('passed')"
                )
            if i == 4:
                page.locator(".logos button").nth(1).click()
                assert "nemotron" in page.locator("#cmd").inner_text()
            if i == 5:
                page.locator("#report").set_input_files("tests/fixture.json")
                page.wait_for_function(
                    "document.querySelector('#res').textContent.includes('Improved')"
                )
            if i == 6:
                page.locator("#answer").fill(
                    page.evaluate("K[k].rows.filter(r=>r.split==='eval')[0].target")
                )
                page.locator("#grade").click()
                assert "Matches" in page.locator("#feedback").text_content()
        print(w, "all pages passed")
    assert not errors, errors
    b.close()
