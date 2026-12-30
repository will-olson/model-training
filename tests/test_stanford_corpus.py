import hashlib
import json

import pytest

from model_training.stanford import import_corpus, select_excerpt, split_lectures, validate_import
from model_training.stanford.corpus import PINNED_SHA256


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write_source(path, chunks, courses=None):
    path.mkdir()
    blobs = {
        "chunks.jsonl": "".join(json.dumps(c, ensure_ascii=False) + "\n" for c in chunks).encode(),
        "courses.json": json.dumps(courses or [{"course_id": "cs106b"}]).encode(),
    }
    for name, blob in blobs.items():
        (path / name).write_bytes(blob)
    return {name: digest(blob) for name, blob in blobs.items()}


def chunk(n=1, **changes):
    row = {
        "chunk_id": f"chunk-{n}", "module_id": f"module-{n}",
        "course_id": "cs106b", "lecture": n, "role": "instructor",
        "speaker": "Instructor", "text": "Exact café text. Next sentence.",
        "weight": 1.0,
    }
    row.update(changes)
    return row


def test_deterministic_import_and_verbatim_excerpt(tmp_path):
    source = tmp_path / "source"
    hashes = write_source(source, [chunk(2), chunk(1), chunk(3, role="student")])
    one, two = tmp_path / "one", tmp_path / "two"
    result = import_corpus(source, output_dir=one, expected_sha256=hashes)
    import_corpus(source, output_dir=two, expected_sha256=hashes)
    assert {p.name: p.read_bytes() for p in one.iterdir()} == {
        p.name: p.read_bytes() for p in two.iterdir()
    }
    assert result["review_status"] == "unreviewed" and not result["gold"]
    assert not result["provenance"]["matches_pinned_commit"]
    assert "Not established" in result["license"]
    rows = [json.loads(line) for line in (one / "chunks.jsonl").read_text().splitlines()]
    assert rows[0]["text"] == chunk(1)["text"]
    assert "known_instructor_student_mislabel" in rows[0]["issues"]
    assert select_excerpt(rows[0], 6, 10)["text"] == "café"
    assert select_excerpt(rows[0])["text"] == chunk(1)["text"]
    with pytest.raises(ValueError, match="quarantined"):
        select_excerpt(rows[2])
    assert validate_import(one, expected_sha256=hashes)["chunk_count"] == 3
    with pytest.raises(ValueError, match="expected source SHA-256 mismatch"):
        validate_import(one, expected_sha256=PINNED_SHA256)


def test_exact_full_split_counts_and_order_independent():
    lectures = [(f"course{i % 9}", f"lecture{i:03}") for i in range(205)]
    split = split_lectures(lectures)
    assert split == split_lectures(reversed(lectures))
    assert [len(split[s]) for s in ("train", "selection", "locked")] == [130, 25, 50]
    assert len(set().union(*map(set, split.values()))) == 205
    with pytest.raises(ValueError, match="duplicate lecture"):
        split_lectures([lectures[0], lectures[0]])


@pytest.mark.parametrize("row", [
    chunk(1, chunk_id="../outside"),
    chunk(1, module_id="../outside"),
    chunk(1, course_id="../outside"),
    chunk(1, lecture=True),
    chunk(1, text=""),
    chunk(1, role=""),
])
def test_rejects_malformed_and_traversal(tmp_path, row):
    source = tmp_path / "source"
    hashes = write_source(source, [row])
    with pytest.raises(ValueError):
        import_corpus(source, output_dir=tmp_path / "out", expected_sha256=hashes)
    assert not (tmp_path / "out").exists()
    with pytest.raises(ValueError, match="traversal"):
        import_corpus(source, output_dir=tmp_path / "x" / ".." / "out", expected_sha256=hashes)


def test_duplicate_and_inconsistent_lectures_rejected(tmp_path):
    source = tmp_path / "source"
    hashes = write_source(source, [chunk(1), chunk(1)])
    with pytest.raises(ValueError, match="duplicate chunk"):
        import_corpus(source, output_dir=tmp_path / "out", expected_sha256=hashes)
    hashes = write_source(tmp_path / "source2", [chunk(1), chunk(2, module_id="module-1")])
    with pytest.raises(ValueError, match="inconsistent lecture"):
        import_corpus(tmp_path / "source2", output_dir=tmp_path / "out", expected_sha256=hashes)


def test_hash_checks_and_no_overwrite(tmp_path):
    source = tmp_path / "source"
    hashes = write_source(source, [chunk()])
    with pytest.raises(ValueError, match="require expected"):
        import_corpus(source, output_dir=tmp_path / "out")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        import_corpus(source, output_dir=tmp_path / "out", expected_sha256=PINNED_SHA256)
    import_corpus(source, output_dir=tmp_path / "out", expected_sha256=hashes)
    with pytest.raises(FileExistsError):
        import_corpus(source, output_dir=tmp_path / "out", expected_sha256=hashes)
    (tmp_path / "out" / "source_chunks.jsonl").write_text("tampered")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        validate_import(tmp_path / "out")


def test_corrections_never_modify_source_and_quarantine(tmp_path):
    source = tmp_path / "source"
    hashes = write_source(source, [chunk()])
    correction = {"chunk_id": "chunk-1", "start": 6, "end": 10, "original": "café",
                  "replacement": "coffee", "reason": "example", "evidence": "manual note"}
    out = tmp_path / "out"
    import_corpus(source, output_dir=out, expected_sha256=hashes, corrections=[correction])
    record = json.loads((out / "chunks.jsonl").read_text())
    assert record["text"] == chunk()["text"]
    assert "annotated_correction" in record["quarantine"]
    assert json.loads((out / "corrections.json").read_text())[0]["review_status"] == "unreviewed"
    with pytest.raises(ValueError, match="quarantined"):
        select_excerpt(record)
    assert validate_import(out)["valid"]
    correction["original"] = "wrong"
    with pytest.raises(ValueError, match="nonverbatim"):
        import_corpus(source, output_dir=tmp_path / "bad", expected_sha256=hashes,
                      corrections=[correction])


def test_risk_quarantine_and_excerpt_integrity(tmp_path):
    source = tmp_path / "source"
    courses = [{"course_id": c} for c in ("cs106b", "ee261", "ee364a", "cs157")]
    rows = [chunk(1, text="lost [INAUDIBLE] text"),
            chunk(2, course_id="ee261"),
            chunk(5, course_id="ee364a"),
            chunk(9, course_id="cs157")]
    hashes = write_source(source, rows, courses)
    out = tmp_path / "out"
    import_corpus(source, output_dir=out, expected_sha256=hashes)
    by_id = {row["chunk_id"]: row for row in map(json.loads, (out / "chunks.jsonl").read_text().splitlines())}
    for chunk_id in ("chunk-1", "chunk-9"):
        with pytest.raises(ValueError, match="quarantined"):
            select_excerpt(by_id[chunk_id])
    assert select_excerpt(by_id["chunk-2"])["text"] == chunk(2, course_id="ee261")["text"]
    assert select_excerpt(by_id["chunk-5"])["text"] == chunk(5, course_id="ee364a")["text"]
    record = {"text": "modified", "source_text_sha256": digest(b"original"), "quarantine": []}
    with pytest.raises(ValueError, match="hash mismatch"):
        select_excerpt(record)


def test_overlap_detected_even_if_output_hash_updated(tmp_path):
    source = tmp_path / "source"
    hashes = write_source(source, [chunk(i) for i in range(1, 10)])
    out = tmp_path / "out"
    import_corpus(source, output_dir=out, expected_sha256=hashes)
    splits = json.loads((out / "splits.json").read_text())
    splits["locked"].append(splits["train"][0])
    serialized = json.dumps(splits).encode()
    (out / "splits.json").write_bytes(serialized)
    manifest = json.loads((out / "manifest.json").read_text())
    manifest["output_sha256"]["splits.json"] = digest(serialized)
    (out / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="overlap"):
        validate_import(out)
