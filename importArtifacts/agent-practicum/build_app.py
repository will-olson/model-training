import base64, json
from pathlib import Path

root = Path(__file__).parent


def uri(path):
    mime = "svg+xml" if path.suffix == ".svg" else "png"
    return "data:image/" + mime + ";base64," + base64.b64encode(path.read_bytes()).decode()


kits = {}
for k, logo in zip(
    ["qwen", "nemotron", "llama", "liquid", "inkling"],
    ["qwen-color.svg", "nvidia-color.svg", "meta-color.svg", "liquid.svg", "thinking.png"],
):
    p = root / "kits" / k
    item = json.loads((p / "profile.json").read_text())
    item["rows"] = [json.loads(r) for r in (p / "data.jsonl").read_text().splitlines()]
    for row in item["rows"]:
        if "image" in row:
            row["source"] = uri(p / row["image"])
    item["logo"] = uri(root / "assets" / logo)
    kits[k] = item
(root / "index.html").write_text(
    (root / "app.template.html")
    .read_text()
    .replace("__KITS__", json.dumps(kits).replace("</", "<\\/"))
)
