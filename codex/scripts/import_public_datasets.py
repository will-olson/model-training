"""Import pinned public CUAD and sql-create-context data into a new directory.

See codex/artifacts/public-dataset-import.md for usage, terms and limitations.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path
import unicodedata

ROOT = Path(__file__).resolve().parents[2]
CUAD_REV = "d9c4ee0250ae2eb97bdb5b50773ab14ea62d0631"
CUAD_CARD_REV = "6d9a118fb629814c4384a1e63cfc84f5c01894b3"
SQL_REV = "9d80a6a118b838d9defc3798d659a54a2ac2ff37"
SOURCES = {
    "cuad": ("theatticusproject/cuad-qa", CUAD_REV, {
        "default/test/0000.parquet": "f5ab125d0b96fa942d6e86b782e01feb5155f28a37684cbf7d1e260656c91130",
        "default/train/0000.parquet": "0f0b3c241a3efbf7882465ab456d7bab0eae62d8526b3a52d9f36a4a56f42fa7",
        "default/train/0001.parquet": "ec9b141749ae186ff10149530b77afe856264ab6c93db0f44c8e6048249e1305",
        "default/train/0002.parquet": "dd06329e07dcb6202379d624430955ebc9d54ae3fb50af06dcda98d33c42d2be",
    }),
    "sql": ("b-mc2/sql-create-context", SQL_REV, {
        "sql_create_context_v4.json": "280961458ccb74731104ae9af715797a0332327a33a210120a6884085a5c03f0",
    }),
}
SPLITS = ("train", "selection", "locked")
MAX_BYTES = 768
MAX_TARGET_BYTES = 128
CUAD_PREFIX_BYTES = 400


def digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def compact(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def normal_name(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def checked_download(dataset: str) -> list[Path]:
    # Explicit token=False avoids both configured credentials and implicit Hub auth.
    from huggingface_hub import hf_hub_download

    repo, revision, files = SOURCES[dataset]
    paths = []
    for name, expected in files.items():
        path = Path(hf_hub_download(repo, name, repo_type="dataset", revision=revision, token=False))
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"SHA-256 mismatch for {repo}/{name}")
        paths.append(path)
    return paths


def cuad_source(paths):
    import pyarrow.parquet as pq

    for path in paths:
        for batch in pq.ParquetFile(path).iter_batches(batch_size=32):
            yield from batch.to_pylist()


def sql_source(paths):
    data = json.loads(paths[0].read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("Unexpected SQL source format")
    yield from data


def sql_schema(context: str):
    """Canonicalize parsed CREATE TABLE definitions, never executing input."""
    import sqlglot
    from sqlglot import exp

    try:
        statements = sqlglot.parse(context, error_level=sqlglot.ErrorLevel.RAISE)
        definitions = []
        tables = []
        for stmt in statements:
            if not isinstance(stmt, exp.Create) or stmt.args.get("kind") != "TABLE":
                raise ValueError("not CREATE TABLE")
            schema = stmt.this
            if not isinstance(schema, exp.Schema) or not isinstance(schema.this, exp.Table):
                raise ValueError("unsupported schema")
            columns = schema.expressions
            if not columns or any(not isinstance(col, exp.ColumnDef) for col in columns):
                raise ValueError("unsupported table definition")
            table = schema.this
            # Case folding quoted identifiers over-groups on case-sensitive dialects;
            # that is safer than splitting possibly identical tables.
            table_name = normal_name(table.name)

            def fold_identifiers(node):
                if isinstance(node, exp.Identifier):
                    node.set("this", normal_name(node.name))
                    node.set("quoted", False)
                return node

            canonical_cols = sorted(normal_name(col.copy().transform(fold_identifiers).sql())
                                    for col in columns)
            tables.append(table_name)
            definitions.append((table_name, canonical_cols))
        if not definitions or len(set(tables)) != len(tables):
            raise ValueError("empty or duplicated table")
        return compact(sorted(definitions)), sorted(tables)
    except (sqlglot.errors.SqlglotError, ValueError, TypeError, AttributeError) as exc:
        raise ValueError("Unsupported SQL schema") from exc


def prefix_bytes(text: str, limit: int) -> str:
    return text.encode("utf-8")[:limit].decode("utf-8", errors="ignore")


def cuad_example(row):
    title, context, question = (row.get(k) for k in ("title", "context", "question"))
    if not all(isinstance(v, str) and v.strip() for v in (title, context, question)):
        raise ValueError("missing_field")
    answer_obj = row.get("answers")
    if not isinstance(answer_obj, dict) or not isinstance(answer_obj.get("text"), list):
        raise ValueError("invalid_answers")
    answers = answer_obj["text"]
    if any(not isinstance(a, str) or not a or a not in context for a in answers):
        raise ValueError("nonverbatim_answer")
    passage = prefix_bytes(context, CUAD_PREFIX_BYTES)
    # A boundary-crossing annotation cannot safely be called absent.
    for answer in answers:
        start = context.find(answer)
        while start >= 0:
            if start < len(passage) < start + len(answer):
                raise ValueError("crossing_answer")
            start = context.find(answer, start + 1)
    present = sorted(set(a for a in answers if a in passage))
    prompt = ("Extract every exact relevant quote from this contract excerpt. "
              "Return JSON with key quotes, an array of strings (empty if none).\nQuestion: "
              + question + "\nExcerpt: " + passage)
    target = compact({"quotes": present})
    group_keys = ["title:" + normal_name(title), "content:" + digest(context)]
    return prompt, target, group_keys


def sql_example(row):
    context, question, answer = (row.get(k) for k in ("context", "question", "answer"))
    if not all(isinstance(v, str) and v.strip() for v in (context, question, answer)):
        raise ValueError("missing_field")
    schema, tables = sql_schema(context)
    import sqlglot
    from sqlglot import exp

    try:
        queries = sqlglot.parse(answer, error_level=sqlglot.ErrorLevel.RAISE)
        if (len(queries) != 1 or not isinstance(queries[0], exp.Query)
                or any(queries[0].find(kind) for kind in
                       (exp.DML, exp.DDL, exp.Command, exp.Into))):
            raise ValueError("not a read-only query")
    except (sqlglot.errors.SqlglotError, ValueError, TypeError) as exc:
        raise ValueError("unsupported_sql_answer") from exc
    prompt = ("Write the SQL query for the question using the schema. "
              "Return JSON with key sql.\nSchema: " + context + "\nQuestion: " + question)
    return prompt, compact({"sql": answer}), ["schema:" + digest(schema)] + ["table:" + t for t in tables]


class Components:
    def __init__(self):
        self.parent = {}

    def root(self, key):
        self.parent.setdefault(key, key)
        while self.parent[key] != key:
            self.parent[key] = self.parent[self.parent[key]]
            key = self.parent[key]
        return key

    def add(self, keys):
        roots = [self.root(k) for k in keys]
        root = min(roots)
        for other in roots:
            self.parent[other] = root


def build_rows(dataset, source):
    converter = cuad_example if dataset == "cuad" else sql_example
    candidates = []
    rejected = Counter()
    components = Components()
    for row in source:
        try:
            prompt, target, keys = converter(row)
            if len((prompt + target).encode("utf-8")) > MAX_BYTES:
                raise ValueError("byte_budget")
            if len(target.encode("utf-8")) > MAX_TARGET_BYTES:
                raise ValueError("target_byte_budget")
        except ValueError as exc:
            rejected[str(exc)] += 1
            continue
        # Identical prompts always share a partition, even if source keys differ.
        keys.append("prompt:" + digest(prompt))
        components.add(keys)
        candidates.append((prompt, target, keys[0]))

    # Component ID is derived from all its keys, not insertion order.
    members = defaultdict(list)
    for key in components.parent:
        members[components.root(key)].append(key)
    group_ids = {root: digest(compact(sorted(keys))) for root, keys in members.items()}
    outcomes = defaultdict(set)
    for prompt, target, _ in candidates:
        outcomes[prompt].add(target)
    parts = {split: [] for split in SPLITS}
    seen = set()
    for prompt, target, key in candidates:
        if len(outcomes[prompt]) != 1:
            rejected["conflicting_targets"] += 1
            continue
        row_id = digest(compact([dataset, prompt, target]))
        if row_id in seen:
            rejected["duplicate"] += 1
            continue
        seen.add(row_id)
        group = group_ids[components.root(key)]
        bucket = int(digest("public-import-v1:" + group)[:16], 16) % 10
        split = "train" if bucket < 8 else "selection" if bucket == 8 else "locked"
        parts[split].append({"id": row_id, "split": "train" if split == "train" else "eval",
                             "prompt": prompt, "target": target, "group": group})
    for rows in parts.values():
        rows.sort(key=lambda r: r["id"])
    # Fail closed if our assignment ever violates group or prompt isolation.
    for i, a in enumerate(SPLITS):
        for b in SPLITS[i + 1:]:
            if ({r["group"] for r in parts[a]} & {r["group"] for r in parts[b]}
                    or {r["prompt"] for r in parts[a]} & {r["prompt"] for r in parts[b]}):
                raise AssertionError("split leakage")
    return parts, dict(sorted(rejected.items()))


def build(output: Path, dataset: str):
    output = output.resolve()
    recipes = (ROOT / "recipes").resolve()
    if output == recipes or recipes in output.parents:
        raise ValueError("Output must not be in recipes/")
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite {output}")
    paths = checked_download(dataset)
    source = cuad_source(paths) if dataset == "cuad" else sql_source(paths)
    parts, rejected = build_rows(dataset, source)
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    hashes = {}
    for split, rows in parts.items():
        text = "".join(compact(row) + "\n" for row in rows)
        path = output / f"{split}.jsonl"
        path.write_text(text, encoding="utf-8")
        os.chmod(path, 0o600)
        hashes[f"{split}.jsonl"] = digest(text)
    repo, revision, files = SOURCES[dataset]
    manifest = {
        "format": "public-dataset-import-v1", "dataset": dataset,
        "source": {"repo": repo, "revision": revision, "files_sha256": files,
                   "license": "CC-BY-4.0", "license_url": "https://creativecommons.org/licenses/by/4.0/",
                   "url": "https://huggingface.co/datasets/" + repo,
                   "card_revision": CUAD_CARD_REV if dataset == "cuad" else SQL_REV,
                   "attribution": ("The Atticus Project; Hendrycks, Burns, Chen and Ball, CUAD (2021)"
                                   if dataset == "cuad" else
                                   "b-mc2, sql-create-context (2023); derived from WikiSQL and Spider")},
        "counts": {name: len(rows) for name, rows in parts.items()},
        "groups": {name: len({r["group"] for r in rows}) for name, rows in parts.items()},
        "rejected": rejected, "output_sha256": hashes,
        "limits": {"prompt_plus_target_utf8_bytes": MAX_BYTES, "target_utf8_bytes": MAX_TARGET_BYTES,
                   "cuad_prefix_utf8_bytes": CUAD_PREFIX_BYTES,
                   "tokenizer_validated": False},
        "notice": ("Derived from CUAD by The Atticus Project et al.; underlying contract rights are not guaranteed."
                   if dataset == "cuad" else
                   "Derived from b-mc2/sql-create-context, itself derived from WikiSQL and Spider."),
        "changes": ("Filtered examples; replaced full contracts with a fixed, answer-independent prefix and "
                    "derived excerpt labels." if dataset == "cuad" else
                    "Filtered, regrouped and formatted schema, question and SQL as JSONL."),
        "grouping": ("Connected components of normalized contract titles, exact full-contract hashes, and prompts."
                     if dataset == "cuad" else
                     "Connected components of normalized parsed schemas, table names, and prompts."),
        "limitations": "Byte filtering is not tokenizer validation; group counts and split sizes are not guaranteed.",
    }
    manifest_path = output / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.chmod(manifest_path, 0o600)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", choices=sorted(SOURCES), required=True)
    parser.add_argument("--output", type=Path, required=True, help="New directory outside recipes/")
    args = parser.parse_args()
    print(json.dumps(build(args.output, args.dataset), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
