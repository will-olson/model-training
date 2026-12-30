"""Reproducible, unreviewed lecture passages from the pinned learning pack.

Public API (also exported from ``model_training.stanford``):

* ``import_corpus(source_dir=None, *, output_dir=DEFAULT_OUTPUT,
  expected_sha256=None, corrections=None) -> dict``
* ``split_lectures(lectures) -> dict[str, list[str]]``
* ``select_excerpt(chunk, start=0, end=None) -> dict``
* ``validate_import(output_dir=DEFAULT_OUTPUT, *, expected_sha256=None) -> dict``

Local sources are a directory containing chunks.jsonl and courses.json, or a
learning-pack checkout containing data/ask/. Their expected SHA-256 digests
must be supplied by the caller; a computed digest alone is not verification.
Output is new and immutable-by-convention: an existing output directory is
never overwritten. Corrections are annotations, never changes to source text.
These passages, roles, issues and corrections are not reviewed or gold.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable, Mapping
from urllib.request import urlopen

COMMIT = "3775734a99061a645300f447d6918ecb17ba8642"
REPOSITORY = "https://github.com/will-olson/aiEngineering-DataML-learningPack"
RAW = f"https://raw.githubusercontent.com/will-olson/aiEngineering-DataML-learningPack/{COMMIT}/data/ask"
PINNED_SHA256 = {
    "chunks.jsonl": "92f1da017d633603faae9cde2135097817d51825c0f40af03acbf8ed45866bca",
    "courses.json": "ab31b1437d87e2ed9fb5d38c82eb3d8af45872181e6ba83bfa096d61d8e4a954",
}
DEFAULT_OUTPUT = Path(__file__).resolve().parents[3] / "data" / "stanford"
SPLITS = ("train", "selection", "locked")
WEIGHTS = (130, 25, 50)
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*\Z")


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _json_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def _path(value: str | Path) -> Path:
    path = Path(value)
    if ".." in path.parts:
        raise ValueError("path traversal is not allowed")
    return path


def _identifier(value: Any, name: str) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ValueError(f"invalid {name}")
    return value


def _read_sources(source_dir: str | Path | None, expected: Mapping[str, str] | None) -> tuple[dict[str, bytes], dict]:
    if source_dir is None:
        if expected is not None and dict(expected) != PINNED_SHA256:
            raise ValueError("GitHub source must use pinned hashes")
        expected = PINNED_SHA256
        blobs = {}
        for name in PINNED_SHA256:
            with urlopen(f"{RAW}/{name}", timeout=60) as response:
                blobs[name] = response.read()
        provenance = {"kind": "github", "repository": REPOSITORY, "commit": COMMIT}
    else:
        directory = _path(source_dir)
        if not directory.is_dir():
            raise ValueError("source directory does not exist")
        nested = directory / "data" / "ask"
        if nested.is_dir():
            directory = nested
        if expected is None:
            raise ValueError("local sources require expected_sha256")
        blobs = {name: (directory / name).read_bytes() for name in PINNED_SHA256}
        provenance = {"kind": "local", "path": str(directory.resolve())}
    if set(expected) != set(PINNED_SHA256):
        raise ValueError("expected_sha256 must contain exactly both source filenames")
    for name, blob in blobs.items():
        if not isinstance(expected[name], str) or _sha(blob) != expected[name].lower():
            raise ValueError(f"source SHA-256 mismatch: {name}")
    provenance["source_sha256"] = {name: _sha(blob) for name, blob in blobs.items()}
    provenance["matches_pinned_commit"] = provenance["source_sha256"] == PINNED_SHA256
    provenance["source_paths"] = [f"data/ask/{name}" for name in PINNED_SHA256]
    return blobs, provenance


def _parse_sources(blobs: Mapping[str, bytes]) -> tuple[list[dict], list[dict]]:
    try:
        courses = json.loads(blobs["courses.json"])
        lines = blobs["chunks.jsonl"].decode("utf-8").splitlines()
        chunks = [json.loads(line) for line in lines]
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("malformed source JSON") from exc
    if not isinstance(courses, list) or not courses or not chunks:
        raise ValueError("sources must contain courses and chunks")
    course_ids: set[str] = set()
    for course in courses:
        if not isinstance(course, dict):
            raise ValueError("malformed course")
        cid = _identifier(course.get("course_id"), "course_id")
        if cid in course_ids:
            raise ValueError("duplicate course_id")
        course_ids.add(cid)
    ids: set[str] = set()
    modules: dict[str, tuple[str, int]] = {}
    lectures: dict[tuple[str, int], str] = {}
    for chunk in chunks:
        if not isinstance(chunk, dict):
            raise ValueError("malformed chunk")
        chunk_id = _identifier(chunk.get("chunk_id"), "chunk_id")
        module = _identifier(chunk.get("module_id"), "module_id")
        course = _identifier(chunk.get("course_id"), "course_id")
        lecture = chunk.get("lecture")
        if chunk_id in ids:
            raise ValueError("duplicate chunk_id")
        ids.add(chunk_id)
        if course not in course_ids or not isinstance(lecture, int) or isinstance(lecture, bool) or lecture < 1:
            raise ValueError("invalid course or lecture")
        if any(not isinstance(chunk.get(k), str) or not chunk[k].strip() for k in ("text", "speaker", "role")):
            raise ValueError("chunk requires nonempty text, speaker and role")
        key = (course, lecture)
        if module in modules and modules[module] != key or key in lectures and lectures[key] != module:
            raise ValueError("inconsistent lecture module")
        modules[module], lectures[key] = key, module
    return courses, chunks


def _allocation(n: int) -> list[int]:
    base = [n * weight // sum(WEIGHTS) for weight in WEIGHTS]
    remainder = n - sum(base)
    order = sorted(range(3), key=lambda i: (-(n * WEIGHTS[i] % sum(WEIGHTS)), i))
    for i in order[:remainder]:
        base[i] += 1
    return base


def split_lectures(lectures: Iterable[tuple[str, str]]) -> dict[str, list[str]]:
    """Assign (course_id, module_id) pairs by whole lecture, deterministically.

    Counts use largest-remainder 130:25:50 globally, then allocate within
    each course using the remaining global quotas. IDs must be unique.
    """
    grouped: dict[str, list[str]] = defaultdict(list)
    seen: set[str] = set()
    for course, module in lectures:
        _identifier(course, "course_id")
        _identifier(module, "module_id")
        if module in seen:
            raise ValueError("duplicate lecture module")
        seen.add(module)
        grouped[course].append(module)
    remaining = _allocation(len(seen))
    left = len(seen)
    result: dict[str, list[str]] = {split: [] for split in SPLITS}
    for course in sorted(grouped):
        modules = sorted(grouped[course], key=lambda x: (_sha(x.encode()), x))
        count = len(modules)
        shares = [count * remaining[i] // left for i in range(3)]
        for i in sorted(range(3), key=lambda j: (-(count * remaining[j] % left), j))[:count - sum(shares)]:
            shares[i] += 1
        position = 0
        for i, split in enumerate(SPLITS):
            result[split].extend(modules[position:position + shares[i]])
            position += shares[i]
            remaining[i] -= shares[i]
        left -= count
    return {key: sorted(value) for key, value in result.items()}


def _corrections(items: Iterable[Mapping[str, Any]], chunks: list[dict]) -> list[dict]:
    index = {c["chunk_id"]: c for c in chunks}
    result = []
    for item in items:
        if not isinstance(item, Mapping):
            raise ValueError("malformed correction")
        correction = dict(item)
        chunk = index.get(correction.get("chunk_id"))
        start, end = correction.get("start"), correction.get("end")
        if (chunk is None or type(start) is not int or type(end) is not int
                or not 0 <= start < end <= len(chunk["text"])
                or correction.get("original") != chunk["text"][start:end]
                or not all(isinstance(correction.get(k), str) and correction[k].strip()
                           for k in ("replacement", "reason", "evidence"))):
            raise ValueError("invalid correction or nonverbatim original")
        correction["review_status"] = "unreviewed"
        result.append(correction)
    return sorted(result, key=lambda x: (x["chunk_id"], x["start"], x["end"], x["replacement"]))


def _annotate(chunk: dict, corrected: set[str]) -> dict:
    issues = ["speaker_role_unverified", "transcript_may_contain_errors"]
    quarantine = []
    if chunk["role"].lower() != "instructor":
        quarantine.append("non_instructor_or_unverified_role")
    if "[inaudible]" in chunk["text"].lower():
        quarantine.append("inaudible")
    if chunk["course_id"].lower() == "cs157":
        quarantine.append("license_not_established")
    if chunk["chunk_id"] in corrected:
        issues.append("annotated_correction")
        quarantine.append("annotated_correction")
    if chunk["course_id"].lower() == "cs106b":
        issues.append("known_instructor_student_mislabel")
    return {**chunk, "source_text_sha256": _sha(chunk["text"].encode("utf-8")),
            "issues": issues, "quarantine": quarantine, "review_status": "unreviewed"}


def select_excerpt(chunk: Mapping[str, Any], start: int = 0, end: int | None = None) -> dict:
    """Return exact character-offset slice and citation; reject quarantined text.

    Offsets are Python Unicode code-point offsets into the unchanged chunk text.
    This validates text integrity, not transcription accuracy or permission.
    """
    text = chunk.get("text")
    if not isinstance(text, str) or _sha(text.encode("utf-8")) != chunk.get("source_text_sha256"):
        raise ValueError("chunk source text hash mismatch")
    if chunk.get("quarantine") != []:
        raise ValueError("chunk is quarantined or lacks quarantine metadata")
    if end is None:
        end = len(text)
    if type(start) is not int or type(end) is not int or not 0 <= start < end <= len(text):
        raise ValueError("invalid excerpt offsets")
    return {"chunk_id": chunk["chunk_id"], "module_id": chunk["module_id"],
            "course_id": chunk["course_id"], "lecture": chunk["lecture"],
            "start": start, "end": end, "text": text[start:end],
            "source_text_sha256": chunk["source_text_sha256"], "review_status": "unreviewed"}


def import_corpus(source_dir: str | Path | None = None, *, output_dir: str | Path = DEFAULT_OUTPUT,
                  expected_sha256: Mapping[str, str] | None = None,
                  corrections: Iterable[Mapping[str, Any]] | None = None) -> dict:
    """Import verified source bytes into a new output directory; return manifest.

    ``corrections`` entries require chunk_id, start, end, original, replacement,
    reason and evidence. They are unreviewed annotations, not applied edits.
    """
    output = _path(output_dir)
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"output already exists: {output}")
    blobs, provenance = _read_sources(source_dir, expected_sha256)
    courses, chunks = _parse_sources(blobs)
    annotations = _corrections(corrections or (), chunks)
    corrected = {item["chunk_id"] for item in annotations}
    processed = [_annotate(c, corrected) for c in sorted(chunks, key=lambda x: x["chunk_id"])]
    modules = {(c["course_id"], c["module_id"]) for c in chunks}
    splits = split_lectures(modules)
    files = {
        "source_chunks.jsonl": blobs["chunks.jsonl"],
        "source_courses.json": blobs["courses.json"],
        "chunks.jsonl": b"".join((json.dumps(c, ensure_ascii=False, sort_keys=True) + "\n").encode() for c in processed),
        "courses.json": _json_bytes(courses),
        "splits.json": _json_bytes(splits),
        "corrections.json": _json_bytes(annotations),
    }
    manifest = {
        "format_version": 1, "provenance": provenance,
        "license": "Not established by this import; verify rights for each source before reuse.",
        "review_status": "unreviewed", "gold": False,
        "known_issues": {
            "speaker_role_unverified": "Source speaker roles are not independently verified; CS106B includes a reported instructor/student mislabel.",
            "transcript_may_contain_errors": "Source transcripts can omit speech or contain factual and mathematical transcription errors.",
            "known_course_transcription_errors": "EE261 and CS223A have reported transcription errors; quotes that touch a recorded correction are rejected.",
            "known_lecture_transcription_error": "EE364A lecture 5 has a reported incorrect mathematical condition; quotes that touch that span are rejected.",
        },
        "lecture_counts": {name: len(splits[name]) for name in SPLITS},
        "chunk_count": len(chunks),
        "quarantined_chunks": sum(bool(c["quarantine"]) for c in processed),
        "quarantine_reasons": dict(sorted(Counter(reason for c in processed for reason in c["quarantine"]).items())),
        "output_sha256": {name: _sha(data) for name, data in files.items()},
    }
    output.mkdir(parents=True, exist_ok=False)
    for name, content in files.items():
        (output / name).write_bytes(content)
    (output / "manifest.json").write_bytes(_json_bytes(manifest))
    return manifest


def validate_import(output_dir: str | Path = DEFAULT_OUTPUT, *,
                    expected_sha256: Mapping[str, str] | None = None) -> dict:
    """Validate file hashes, source fidelity and lecture split integrity.

    Pass independently trusted expected_sha256 for local sources to detect
    changes to both the source files and their recorded manifest hashes.
    """
    directory = _path(output_dir)
    manifest = json.loads((directory / "manifest.json").read_bytes())
    names = {"source_chunks.jsonl", "source_courses.json", "chunks.jsonl", "courses.json",
             "splits.json", "corrections.json"}
    hashes = manifest["output_sha256"]
    if set(hashes) != names:
        raise ValueError("invalid output hash list")
    data = {name: (directory / name).read_bytes() for name in names}
    if any(_sha(data[name]) != hashes[name] for name in names):
        raise ValueError("output SHA-256 mismatch")
    blobs = {"chunks.jsonl": data["source_chunks.jsonl"], "courses.json": data["source_courses.json"]}
    source_hashes = {name: _sha(blob) for name, blob in blobs.items()}
    provenance = manifest["provenance"]
    if source_hashes != provenance["source_sha256"]:
        raise ValueError("source SHA-256 mismatch")
    if expected_sha256 is not None and dict(expected_sha256) != source_hashes:
        raise ValueError("expected source SHA-256 mismatch")
    if provenance["kind"] not in {"github", "local"} or provenance["matches_pinned_commit"] != (source_hashes == PINNED_SHA256):
        raise ValueError("invalid source provenance")
    if provenance["kind"] == "github" and (provenance["commit"] != COMMIT or source_hashes != PINNED_SHA256):
        raise ValueError("pinned source SHA-256 mismatch")
    _, originals = _parse_sources(blobs)
    splits = json.loads(data["splits.json"])
    if not isinstance(splits, dict) or set(splits) != set(SPLITS):
        raise ValueError("invalid splits")
    groups = [splits[name] for name in SPLITS]
    if any(not isinstance(group, list) or len(set(group)) != len(group) for group in groups):
        raise ValueError("invalid split entries")
    if any(set(a) & set(b) for i, a in enumerate(groups) for b in groups[i + 1:]):
        raise ValueError("lecture split overlap")
    expected = split_lectures({(c["course_id"], c["module_id"]) for c in originals})
    if splits != expected or manifest["lecture_counts"] != {s: len(splits[s]) for s in SPLITS}:
        raise ValueError("lecture split mismatch")
    corrections = _corrections(json.loads(data["corrections.json"]), originals)
    corrected = {item["chunk_id"] for item in corrections}
    expected_chunks = [_annotate(c, corrected) for c in sorted(originals, key=lambda x: x["chunk_id"])]
    try:
        actual_chunks = [json.loads(line) for line in data["chunks.jsonl"].splitlines()]
    except json.JSONDecodeError as exc:
        raise ValueError("malformed output chunks") from exc
    if actual_chunks != expected_chunks or manifest["chunk_count"] != len(originals):
        raise ValueError("output chunks do not match source")
    if json.loads(data["courses.json"]) != json.loads(blobs["courses.json"]):
        raise ValueError("output courses do not match source")
    return {"valid": True, "lecture_counts": manifest["lecture_counts"], "chunk_count": len(originals)}
