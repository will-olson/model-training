"""Offline tests for the standalone public dataset importer."""

import hashlib
import json

import pytest

from codex.scripts import import_public_datasets as imp


def cuad(title, context, answers, question="Find the clause"):
    return {"title": title, "context": context, "question": question,
            "answers": {"text": answers, "answer_start": []}}


def sql(table, question="Find it", answer="SELECT id FROM people"):
    return {"context": table, "question": question, "answer": answer}


def partition_of(parts, prompt_fragment):
    return next(split for split, rows in parts.items()
                if any(prompt_fragment in row["prompt"] for row in rows))


def test_cuad_prefix_is_independent_of_gold_and_exact():
    context = "Beginning. " + "x" * 450 + " Secret answer."
    one = cuad("A", context, ["Secret answer."])
    two = cuad("A", context, [])
    prompt1, target1, _ = imp.cuad_example(one)
    prompt2, target2, _ = imp.cuad_example(two)
    assert prompt1 == prompt2
    assert "Secret answer." not in prompt1
    assert json.loads(target1) == json.loads(target2) == {"quotes": []}
    prompt, target, _ = imp.cuad_example(cuad("A", "A real clause. Other.", ["A real clause."]))
    assert json.loads(target)["quotes"] == ["A real clause."]
    assert json.loads(target)["quotes"][0] in prompt


def test_cuad_rejects_crossing_and_nonverbatim_answers():
    crossing = "x" * 398 + "ab" + "cd"
    with pytest.raises(ValueError, match="crossing_answer"):
        imp.cuad_example(cuad("A", crossing, ["abcd"]))
    with pytest.raises(ValueError, match="nonverbatim_answer"):
        imp.cuad_example(cuad("A", "first second", ["first <omitted> second"]))


def test_cuad_title_and_identical_contract_connect_splits():
    rows = [
        cuad(" Contract One ", "first contract", [], "question one"),
        cuad("contract one", "different copy", [], "question two"),
        cuad("Other title", "different copy", [], "question three"),
    ]
    parts, _ = imp.build_rows("cuad", rows)
    assert len({partition_of(parts, f"question {n}") for n in ("one", "two", "three")}) == 1
    assert len({r["group"] for split in parts.values() for r in split}) == 1


def test_sql_normalizes_schema_and_unions_shared_tables():
    pytest.importorskip("sqlglot")
    a = "CREATE TABLE people (id INT, name TEXT)"
    b = 'create table "PEOPLE" ("name" text, "id" int);'
    assert imp.sql_schema(a)[0] == imp.sql_schema(b)[0]
    rows = [sql(a, "first"), sql(b, "second"),
            sql("CREATE TABLE people (other TEXT); CREATE TABLE city (id INT)", "third"),
            sql("CREATE TABLE city (id INT)", "fourth")]
    parts, _ = imp.build_rows("sql", rows)
    assert len({partition_of(parts, word) for word in ("first", "second", "third", "fourth")}) == 1


@pytest.mark.parametrize("answer", ["DELETE FROM people", "SELECT id FROM people; DROP TABLE people",
                                     "SELECT * INTO backup FROM people"])
def test_sql_rejects_non_query_answers(answer):
    pytest.importorskip("sqlglot")
    with pytest.raises(ValueError, match="unsupported_sql_answer"):
        imp.sql_example(sql("CREATE TABLE people (id INT)", answer=answer))


def test_conflicting_duplicates_are_excluded_and_order_does_not_matter():
    records = [cuad("same", "abc def", ["abc"], "query"),
               cuad("same", "abc def", ["def"], "query"),
               cuad("other", "xyz", ["xyz"], "different")]
    a, rejected = imp.build_rows("cuad", records)
    b, _ = imp.build_rows("cuad", list(reversed(records)))
    assert a == b
    assert rejected["conflicting_targets"] == 2
    assert sum(map(len, a.values())) == 1


def test_budget_filters_and_title_missing():
    records = [cuad("A", "a" * 1000, [], "question"),
               cuad("", "text", [], "question"),
               cuad("C", "text", [], "q" * 1000)]
    parts, rejected = imp.build_rows("cuad", records)
    assert sum(map(len, parts.values())) == 1
    assert rejected == {"byte_budget": 1, "missing_field": 1}


def test_download_hash_and_no_implicit_token(tmp_path, monkeypatch):
    hub = pytest.importorskip("huggingface_hub")
    source = tmp_path / "source"
    source.write_bytes(b"fixture")
    calls = []

    def fake_download(*args, **kwargs):
        calls.append((args, kwargs))
        return str(source)

    monkeypatch.setattr(hub, "hf_hub_download", fake_download)
    monkeypatch.setitem(imp.SOURCES, "fixture", ("test/public", "a" * 40,
                        {"file": hashlib.sha256(b"fixture").hexdigest()}))
    assert imp.checked_download("fixture") == [source]
    assert calls[0][1]["token"] is False
    assert calls[0][1]["revision"] == "a" * 40
    source.write_bytes(b"changed")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        imp.checked_download("fixture")


def test_output_refuses_overwrite_and_recipe_dirs(tmp_path, monkeypatch):
    monkeypatch.setattr(imp, "ROOT", tmp_path)
    with pytest.raises(FileExistsError):
        imp.build(tmp_path, "cuad")
    with pytest.raises(ValueError, match="recipes"):
        imp.build(tmp_path / "recipes" / "new", "cuad")


def test_output_is_reproducible(tmp_path, monkeypatch):
    data = [cuad(f"contract {n}", f"clause {n}", [f"clause {n}"]) for n in range(50)]
    monkeypatch.setattr(imp, "checked_download", lambda _: [])
    monkeypatch.setattr(imp, "cuad_source", lambda _: iter(data))
    first, second = tmp_path / "one", tmp_path / "two"
    imp.build(first, "cuad")
    imp.build(second, "cuad")
    assert {p.name: p.read_bytes() for p in first.iterdir()} == {
        p.name: p.read_bytes() for p in second.iterdir()}
    manifest = json.loads((first / "manifest.json").read_text())
    assert manifest["limits"]["tokenizer_validated"] is False
    assert all(hashlib.sha256((first / name).read_bytes()).hexdigest() == sha
               for name, sha in manifest["output_sha256"].items())
    groups = []
    for split in imp.SPLITS:
        rows = [json.loads(line) for line in (first / f"{split}.jsonl").read_text().splitlines()]
        assert rows
        groups.append({row["group"] for row in rows})
    assert all(not a & b for i, a in enumerate(groups) for b in groups[i + 1:])
