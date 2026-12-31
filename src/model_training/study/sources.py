"""Pinned, opt-in HF training samples. No remote dataset scripts or code execution."""

from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter
from itertools import islice

import httpx
from huggingface_hub import hf_hub_download

from model_training.eval import canonical, digest, validate_rows
from model_training.eval.validator import SECRET_PATTERN

SOURCES = {
    "ultrachat": {
        "repo": "openbmb/UltraChat",
        "revision": "f220fe796ce3ed62fbe1681b45ce6cbc9c6cabe0",
        "file": "train_0.jsonl",
        "license": "MIT metadata; review generated content",
        "use": "Explain a follow-up in context",
    },
    "openhermes": {
        "repo": "teknium/OpenHermes-2.5",
        "revision": "b82037821055c377bed0d495e72e46de3bc72e84",
        "file": "openhermes2_5.json",
        "license": "Mixed sources; require --upstream and rights review",
        "use": "Technical explanation or structured response",
    },
    "alpaca": {
        "repo": "tatsu-lab/alpaca",
        "revision": "dce01c9b08f87459cf36a430d809084718273017",
        "file": "data/train-00000-of-00001-a09b74b3ef9c3b56.parquet",
        "license": "CC BY-NC 4.0; noncommercial control",
        "use": "Single-turn instruction control",
    },
    "infinity": {
        "repo": "BAAI/Infinity-Instruct",
        "revision": "bddc39a8feadbd679c30623197f4e736b7e75b48",
        "file": "Gen/train-00000-of-00015.parquet",
        "license": "Gated; CC BY-SA 4.0 metadata; check terms and --upstream",
        "use": "Conditional technical instruction experiment",
    },
}


def source_spec(source, upstream):
    if source not in SOURCES:
        raise ValueError("Choose " + ", ".join(SOURCES))
    if source in ("openhermes", "infinity"):
        if (
            not upstream
            or SECRET_PATTERN.search(upstream)
            or not re.fullmatch(r"[\w./ :+-]{1,96}", upstream)
            or not upstream.strip()
        ):
            raise ValueError("Choose one reviewed --upstream source label before importing.")
    elif upstream:
        raise ValueError("No upstream selector for this dataset.")
    return dict(SOURCES[source], source=source, upstream=upstream, split="train", transform=1)


def json_prefix(raw, array):
    """Read only complete records from a bounded prefix, discarding a partial tail."""
    text = raw.decode("utf-8-sig", errors="strict").lstrip()
    if not array:
        for line in text.splitlines(keepends=True):
            if line.endswith("\n") and line.strip():
                yield json.loads(line)
        return
    if not text.startswith("["):
        raise ValueError("Expected a JSON array.")
    decoder = json.JSONDecoder()
    pos = 1
    while pos < len(text):
        while pos < len(text) and text[pos] in ", \r\t\n":
            pos += 1
        if pos == len(text) or text[pos] == "]":
            break
        try:
            row, pos = decoder.raw_decode(text, pos)
        except json.JSONDecodeError:
            break
        yield row


def fetch(svc, spec):
    """Bound text downloads and use one pinned Parquet shard for columnar sources."""
    if spec["file"].endswith(".parquet"):
        try:
            from pyarrow.parquet import ParquetFile
        except ImportError:
            raise ValueError(
                "Use uv run --with pyarrow finetune study stage ... for Parquet."
            ) from None
        try:
            path = hf_hub_download(
                spec["repo"],
                spec["file"],
                repo_type="dataset",
                revision=spec["revision"],
                token=svc.auth.require_token() if spec["source"] == "infinity" else False,
            )
            with ParquetFile(path) as table:
                for batch in table.iter_batches(batch_size=128):
                    yield from batch.to_pylist()
        except (httpx.HTTPError, OSError, ValueError, RuntimeError):
            raise ValueError(
                "Cannot read pinned Parquet. Check Hub access, gated terms and file schema."
            ) from None
        return
    url = f"https://huggingface.co/datasets/{spec['repo']}/resolve/{spec['revision']}/{spec['file']}"
    limit = 12 * 1024 * 1024
    raw = bytearray()
    try:
        with httpx.stream(
            "GET", url, headers={"Range": f"bytes=0-{limit - 1}"}, follow_redirects=True, timeout=60
        ) as response:
            response.raise_for_status()
            for chunk in response.iter_bytes(65536):
                raw.extend(chunk)
                if len(raw) >= limit:
                    break
    except httpx.HTTPError:
        raise ValueError("Pinned training shard unavailable. Check network access.") from None
    # UTF-8 may be cut in the middle of a code point at the range boundary.
    import codecs

    text = codecs.getincrementaldecoder("utf-8")().decode(raw, final=False)
    yield from json_prefix(text.encode(), spec["file"].endswith(".json"))


def messages(item, source):
    """Normalize complete alternating conversations. Do not guess speaker roles."""
    if not isinstance(item, dict):
        raise ValueError("schema")  # noqa: TRY004 - common source rejection counter
    if source == "alpaca":
        query, extra = item.get("instruction"), item.get("input", "")
        if not isinstance(query, str) or not isinstance(extra, str):
            raise ValueError("schema")
        turns = [query + ("\n\n" + extra if extra.strip() else ""), item.get("output")]
    elif source == "ultrachat":
        turns = item.get("data")
    else:
        turns = []
        conversation = item.get("conversations", item.get("messages"))
        if not isinstance(conversation, list):
            raise ValueError("schema")
        for i, turn in enumerate(conversation):
            if (
                not isinstance(turn, dict)
                or turn.get("from", turn.get("role"))
                not in (("human", "user"), ("gpt", "assistant"))[i % 2]
            ):
                raise ValueError("role")
            turns.append(turn.get("value", turn.get("content")))
    if (
        not isinstance(turns, list)
        or not turns
        or len(turns) % 2
        or any(not isinstance(t, str) or not t.strip() for t in turns)
    ):
        raise ValueError("schema")
    return [
        {"role": ("user", "assistant")[i % 2], "content": text.strip()} for i, text in enumerate(turns)
    ]


def words(text):
    return re.findall(r"\w+", unicodedata.normalize("NFKC", text).casefold())


def spans(text):
    tokens = words(text)
    return {tuple(tokens[i : i + 8]) for i in range(len(tokens) - 7)}


class Overlap:
    """Block normalized matches and shared eight-word spans, including copied targets."""

    def __init__(self, protected):
        self.seen, self.grams = set(), set()
        for row in protected:
            for text in (row["prompt"], row["target"], row["prompt"].split("Question: ")[-1]):
                self.add(text)
            if "context" in row:
                self.add(json.loads(row["context"])["excerpt"])

    def add(self, text):
        self.seen.add(tuple(words(text)))
        self.grams.update(spans(text))

    def check(self, turns):
        for turn in turns:
            text = turn["content"]
            if tuple(words(text)) in self.seen or not spans(text).isdisjoint(self.grams):
                raise ValueError("overlap")
        for turn in turns:
            self.add(turn["content"])


TEACHING = re.compile(
    r"\b(explain|example|why|clarify|difference|simpler|understand|illustrate|step.by.step|compare|json)\b",
    re.IGNORECASE,
)
UNSAFE = re.compile(
    r"<\||\|>|\[/?INST\]|</?s>|<think>|[\w.+-]+@[\w.-]+\.\w+|https?://|[\x00-\x08\x0b-\x1f\x7f]|[\u202a-\u202e\u2066-\u2069]",
    re.IGNORECASE,
)


def as_row(spec, turns):
    if not 2 <= len(turns) <= 14 or turns[-1]["role"] != "assistant":
        raise ValueError("turns")
    if spec["source"] == "ultrachat" and len(turns) < 4:
        raise ValueError("followup")
    if not TEACHING.search(turns[-2]["content"]):
        raise ValueError("topic")
    if sum(len(t["content"]) for t in turns) > 4000 or len(turns[-1]["content"]) > 1100:
        raise ValueError("length")
    if any(UNSAFE.search(t["content"]) for t in turns):
        raise ValueError("unsafe")
    row = {
        "id": "aux-" + digest(canonical([spec, turns]).encode()),
        "split": "train",
        "prompt": turns[-2]["content"],
        "target": turns[-1]["content"],
        "history": canonical(turns[:-2]),
    }
    try:
        validate_rows([row], "grounded", single=True, allow_rehearsal=True)
    except ValueError:
        raise ValueError("unsafe") from None
    return row


def candidates(spec, stream, protected, count):
    overlap, counts, items = Overlap(protected), Counter(), []
    for offset, item in enumerate(islice(stream, 5000)):
        counts["scanned"] += 1
        if spec["upstream"] and (not isinstance(item, dict) or item.get("source") != spec["upstream"]):
            counts["upstream"] += 1
            continue
        try:
            full = messages(item, spec["source"])
            # One loss-bearing answer per conversation. Include complete prior exchanges.
            turns = full[:4] if spec["source"] == "ultrachat" else full
            row = as_row(spec, turns)
            overlap.check(turns)
            items.append(
                {"offset": offset, "record_sha256": digest(canonical(item).encode()), "row": row}
            )
        except ValueError as exc:
            counts[str(exc)] += 1
        if len(items) == count:
            break
    if not items:
        raise ValueError(
            f"No eligible examples. Check upstream label, schema and filters. {dict(counts)}"
        )
    return items, dict(counts)


def inspect_source(svc, source):
    """Discover eligible upstream labels without printing untrusted examples."""
    if source not in ("openhermes", "infinity"):
        raise ValueError("Choose openhermes or infinity for upstream inspection.")
    spec = dict(SOURCES[source], source=source)
    counts = Counter()
    total = 0
    for item in islice(fetch(svc, spec), 5000):
        total += 1
        if not isinstance(item, dict) or not isinstance(item.get("source"), str):
            continue
        try:
            source_spec(source, item["source"])
            messages(item, source)
        except ValueError:
            continue
        counts[item["source"]] += 1
    if not counts:
        raise ValueError(
            "No supported labeled conversations. Inspect the gated schema before using it."
        )
    return {
        "source": source,
        "revision": spec["revision"],
        "file": spec["file"],
        "scanned": total,
        "labels": dict(counts.most_common(50)),
    }
