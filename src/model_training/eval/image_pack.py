"""Render frozen text evaluation prompts for external image-input evaluation.

This module never calls an inference provider. The reference file must not be sent
to a provider with the requests, and output directories can contain sensitive data.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

from .validator import SECRET_PATTERN

INSTRUCTION = "Read the document image and perform the task described in it. Return only the requested answer."


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def _parse_rows(data: bytes):
    rows = []
    seen = set()
    try:
        for line in data.decode("utf-8-sig").splitlines():
            if not line.strip():
                continue
            row = json.loads(line, object_pairs_hook=_unique_object)
            if not isinstance(row, dict) or row.get("split") != "eval":
                raise ValueError("Only a separate locked eval dataset is supported")
            if any(not isinstance(row.get(k), str) or not row[k].strip() for k in ("id", "prompt", "target")):
                raise ValueError("Each row requires a nonempty id, prompt and target")
            if row["id"] in seen or SECRET_PATTERN.search(line):
                raise ValueError("Duplicate id or possible secret")
            if len(row["prompt"]) > 16000:
                raise ValueError("Prompt exceeds image pack length limit")
            seen.add(row["id"])
            rows.append(row)
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid UTF-8 JSONL dataset") from exc
    if not rows:
        raise ValueError("Dataset is empty")
    return rows


def _render(text: str):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError as exc:
        raise RuntimeError("Install the images extra to render documents: uv sync --extra images") from exc

    image = Image.new("RGB", (1400, 4096), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=20)
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for character in paragraph:
            candidate = line + character
            if line and draw.textlength(candidate, font=font) > 1320:
                lines.append(line)
                line = character
            else:
                line = candidate
        lines.append(line)
    height = max(80, 80 + len(lines) * 28)
    if height > 4096:
        raise ValueError("Prompt does not fit in one image; no content was truncated")
    for index, line in enumerate(lines):
        draw.text((40, 40 + index * 28), line, font=font, fill="black")
    return image.crop((0, 0, 1400, height))


def create_pack(dataset: Path, expected_sha256: str, output: Path):
    """Render a checksum-pinned locked JSONL into a new private directory."""
    data = dataset.read_bytes()
    actual = hashlib.sha256(data).hexdigest()
    if actual != expected_sha256:
        raise ValueError("Locked dataset checksum mismatch")
    rows = _parse_rows(data)
    # Render before creating files, so an unsupported font or oversized input
    # cannot silently produce a partial pack.
    for row in rows:
        _render(row["prompt"]).close()
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    images_dir = output / "images"
    images_dir.mkdir(mode=0o700)
    requests, references = [], {}
    for index, row in enumerate(rows):
        relative = f"images/{index:05d}.png"
        image = _render(row["prompt"])
        image.save(output / relative, format="PNG")
        image.close()
        os.chmod(output / relative, 0o600)
        requests.append({"id": row["id"], "prompt": INSTRUCTION, "image": relative})
        references[row["id"]] = row["target"]
    files = {
        "requests.jsonl": "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in requests),
        "references.json": json.dumps(references, ensure_ascii=False, sort_keys=True) + "\n",
        "manifest.json": json.dumps({
            "schema": "image-eval-pack-v1",
            "source_sha256": actual,
            "rows": len(rows),
            "intended_models": ["thinkingmachines/Inkling-2-Mini", "thinkingmachines/Inkling-2-Small"],
            "note": "The original prompt is rendered as pixels; no inference was run.",
        }, indent=2) + "\n",
    }
    for name, contents in files.items():
        path = output / name
        path.write_text(contents, encoding="utf-8")
        os.chmod(path, 0o600)
    return len(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True, help="Frozen locked-evaluation JSONL")
    parser.add_argument("--sha256", required=True, help="Independently frozen dataset SHA-256")
    parser.add_argument("--output", type=Path, required=True, help="New, private output directory")
    args = parser.parse_args()
    count = create_pack(args.dataset, args.sha256, args.output)
    print(json.dumps({"rows": count, "output": str(args.output), "inference_run": False}))


if __name__ == "__main__":
    main()
