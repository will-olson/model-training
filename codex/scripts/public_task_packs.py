"""Build SQL and clause-extraction recipe packs from pinned public imports."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
from pathlib import Path

import yaml

from codex.scripts.seven_task_jobs import ROOT, TASKS, _presets, compact
from model_training.eval.task_graders import _sqlite_query, grade

PACKS = {
    "sql-query": ROOT / "runs" / "public-pack-sql-2026-12-29",
    "clause-extract": ROOT / "runs" / "public-pack-cuad-2026-12-29",
}
CREATE = re.compile(r"CREATE TABLE\s+([A-Za-z_][A-Za-z0-9_]*)\s*\((.*?)\)", re.IGNORECASE | re.DOTALL)
ATTRIBUTION = {
    "sql-query": {
        "name": "b-mc2/sql-create-context",
        "license": "CC-BY-4.0",
        "revision": "9d80a6a118b838d9defc3798d659a54a2ac2ff37",
        "attribution": "b-mc2, sql-create-context (2023); derived from WikiSQL and Spider",
        "notice": "Review source and upstream WikiSQL/Spider terms before redistribution.",
    },
    "clause-extract": {
        "name": "theatticusproject/cuad-qa",
        "license": "CC-BY-4.0",
        "revision": "d9c4ee0250ae2eb97bdb5b50773ab14ea62d0631",
        "attribution": "The Atticus Project; Hendrycks, Burns, Chen and Ball, CUAD (2021)",
        "notice": "CUAD creators make no warranty about rights in the underlying contracts.",
    },
}
QUOTAS = {"quick_train": 64, "quick_eval": 32, "train": 1200, "selection": 160, "locked": 200}
MINIMUM_FAMILIES = {"quick_train": 16, "quick_eval": 8, "train": 40, "selection": 20, "locked": 40}


def _rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _schema(prompt):
    if "\nSchema: " not in prompt or "\nQuestion: " not in prompt:
        raise ValueError("SQL prompt is missing its schema")
    return prompt.split("\nSchema: ", 1)[1].split("\nQuestion: ", 1)[0]


def _columns(definition):
    columns = []
    for piece in definition.split(","):
        parts = piece.strip().split()
        if len(parts) < 2 or not parts[0].isidentifier():
            raise ValueError("Unsupported column")
        kind = parts[1].upper()
        mapped = ("INTEGER" if kind in {"INTEGER", "INT"} else
                  "REAL" if kind in {"REAL", "FLOAT", "DOUBLE"} else
                  "TEXT" if kind in {"VARCHAR", "TEXT", "CHAR", "STRING"} else None)
        if mapped is None:
            raise ValueError("Unsupported column type")
        columns.append({"name": parts[0], "type": mapped})
    if not 1 <= len(columns) <= 8:
        raise ValueError("Unsupported column count")
    return columns


def fixtures_for(prompt, sql, salt):
    schema = _schema(prompt)
    tables = [{"name": name, "columns": _columns(definition), "rows": []} for name, definition in CREATE.findall(schema)]
    if not 1 <= len(tables) <= 4:
        raise ValueError("Unsupported schema")
    literals = re.findall(r'"([^"]*)"|\'([^\']*)\'', sql + " " + prompt)
    values = [a or b for a, b in literals if (a or b)]
    numbers = [int(n) for n in re.findall(r"-?\d+", sql) if abs(int(n)) < 10**6] or [1, 2, 3]
    fixtures = []
    for fixture_index in range(3):
        built = []
        for table in tables:
            rows = []
            for row_index in range(4):
                row = []
                for column_index, column in enumerate(table["columns"]):
                    seed = f"{salt}:{fixture_index}:{row_index}:{column_index}"
                    pick = int(hashlib.sha256(seed.encode()).hexdigest()[:6], 16)
                    if column["type"] == "TEXT":
                        row.append(values[(pick + row_index) % len(values)] if values else f"v{pick % 97}")
                    elif column["type"] == "INTEGER":
                        row.append(numbers[pick % len(numbers)] if row_index < 2 else pick % 50)
                    else:
                        row.append(float(pick % 50))
                rows.append(row)
            built.append({"name": table["name"], "columns": table["columns"], "rows": rows})
        fixtures.append({"tables": built})
    context = {"fixtures": fixtures}
    target = compact({"sql": sql})
    if not grade("sql-query", target, target, context):
        raise ValueError("Reference query did not execute")
    nonempty = False
    for fixture in fixtures:
        con = sqlite3.connect(":memory:")
        try:
            for table in fixture["tables"]:
                cols = ", ".join(f'"{c["name"]}" {c["type"]}' for c in table["columns"])
                con.execute(f'CREATE TABLE "{table["name"]}" ({cols})')
                marks = ", ".join("?" for _ in table["columns"])
                con.executemany(f'INSERT INTO "{table["name"]}" VALUES ({marks})', table["rows"])
            identifiers = [table["name"] for table in fixture["tables"]]
            identifiers += [column["name"] for table in fixture["tables"] for column in table["columns"]]
            nonempty = nonempty or bool(con.execute(_sqlite_query(sql, identifiers)).fetchmany(5))
        finally:
            con.close()
    if not nonempty:
        raise ValueError("Reference query returned no rows")
    return context


def _usable(task, row, family):
    if len(row["target"].encode()) > 127 or len(row["prompt"].encode()) + len(row["target"].encode()) + 64 >= 1024:
        return None
    item = {"row": row, "family": family, "context": {}, "groups": []}
    if task == "sql-query":
        try:
            item["context"] = fixtures_for(row["prompt"], json.loads(row["target"])["sql"], row["id"])
        except (ValueError, sqlite3.Error, KeyError, json.JSONDecodeError):
            return None
    return item


def _load(task):
    folder = PACKS[task]
    train_rows = _rows(folder / "training.jsonl")
    locked_rows = _rows(folder / "locked.jsonl")
    train_groups = json.loads((folder / "training-groups.json").read_text())
    locked_groups = json.loads((folder / "locked-groups.json").read_text())
    pools = {"train": {}, "selection": {}, "locked": {}}
    for row in train_rows:
        family = train_groups[row["id"]]["family"]
        item = _usable(task, row, family)
        if item is None:
            continue
        item["groups"] = train_groups[row["id"]].get("groups", [])
        pool = "selection" if row.get("split") == "eval" else "train"
        pools[pool].setdefault(family, []).append(item)
    for row in locked_rows:
        family = locked_groups[row["id"]]["family"]
        item = _usable(task, row, family)
        if item is None:
            continue
        item["groups"] = locked_groups[row["id"]].get("groups", [])
        pools["locked"].setdefault(family, []).append(item)
    return pools


def build(output: Path, refresh=False):
    output.mkdir(parents=True, exist_ok=True)
    for task, source in PACKS.items():
        if not source.is_dir():
            raise FileNotFoundError(f"Missing public pack {source}")
        folder = output / task
        if folder.exists() and (folder / "manifest.json").exists() and not refresh:
            raise FileExistsError(f"Refusing to overwrite {folder}")
        pools = _load(task)
        train_families = sorted(pools["train"], key=lambda name: hashlib.sha256(name.encode()).hexdigest())
        assigned, cursor = {}, 0
        for part in ("quick_train", "quick_eval", "train"):
            picked, rows_available = [], 0
            while (len(picked) < MINIMUM_FAMILIES[part] or rows_available < QUOTAS[part]) and cursor < len(train_families):
                name = train_families[cursor]
                cursor += 1
                picked.append(name)
                rows_available += len(pools["train"][name])
            if len(picked) < MINIMUM_FAMILIES[part] or rows_available < QUOTAS[part]:
                raise ValueError(f"{task} does not have enough training families or rows for {part}")
            assigned[part] = ("train", picked)
        for part, source in (("selection", "selection"), ("locked", "locked")):
            names = sorted(pools[source], key=lambda name: hashlib.sha256(name.encode()).hexdigest())
            if len(names) < MINIMUM_FAMILIES[part] or sum(len(pools[source][name]) for name in names) < QUOTAS[part]:
                raise ValueError(f"{task} does not have enough families or rows for {part}")
            assigned[part] = (source, names)
        parts, metadata = {}, {}
        for part, (source, names) in assigned.items():
            families = pools[source]
            pool = [(family, item) for family in names
                    for item in sorted(families[family], key=lambda item: item["row"]["id"])]
            chosen, used = [], set()
            for family, item in pool:
                if family not in used:
                    chosen.append((family, item))
                    used.add(family)
            seen = {item["row"]["id"] for _, item in chosen}
            for family, item in pool:
                if len(chosen) >= QUOTAS[part]:
                    break
                if item["row"]["id"] not in seen:
                    chosen.append((family, item))
                    seen.add(item["row"]["id"])
            chosen = chosen[:QUOTAS[part]]
            if len(chosen) != QUOTAS[part] or len({family for family, _ in chosen}) < MINIMUM_FAMILIES[part]:
                raise ValueError(f"{task} could not fill {part}")
            rows = []
            for family, item in chosen:
                row = {"id": item["row"]["id"], "split": "train" if part in {"train", "quick_train"} else "eval",
                       "prompt": item["row"]["prompt"], "target": item["row"]["target"]}
                if task == "sql-query":
                    row["context"] = compact(item["context"])
                rows.append(row)
                metadata[row["id"]] = {"group": family, "family": family, "context": item["context"],
                                       "groups": item.get("groups", [])}
            parts[part] = rows
        name, domain, models = TASKS[task]
        metric = "sql" if task == "sql-query" else "json"
        source_info = ATTRIBUTION[task]
        spec = {
            "key": task, "name": name, "domain": domain, "task": name,
            "default_model": models[0], "logo": "task.svg", "metric": metric,
            "goal": "Match the reference using bounded execution fixtures." if metric == "sql" else "Match the JSON quote list.",
            "note": f"Derived from {source_info['name']} under {source_info['license']}. {source_info['notice']}",
            "generation_limit": 128,
            "presets": _presets(task, name, models, "bounded execution scoring" if metric == "sql" else "JSON reference scoring", "Public"),
        }
        files = {
            "recipe.yaml": yaml.safe_dump(spec, sort_keys=False, allow_unicode=True),
            "README.md": (
                f"# {name}\n\nDerived from [{source_info['name']}](https://huggingface.co/datasets/{source_info['name']}) "
                f"at revision `{source_info['revision']}`, license {source_info['license']}.\n\n"
                f"{source_info['attribution']}. {source_info['notice']}\n\n"
                "Quick uses `data.jsonl` (64/32). Pilot training and selection use `pilot.jsonl`. "
                "`locked.jsonl` is held out by source family: database schema or contract.\n"
                + ("SQL answers are graded by executing the query on generated fixtures, not by string match. "
                   "The original WikiSQL/Spider databases are not included.\n" if metric == "sql" else
                   "Targets list every exact quote present in the excerpt, or an empty list when the clause is absent.\n")
            ),
            "data.jsonl": "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in parts["quick_train"] + parts["quick_eval"]),
            "pilot.jsonl": "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in parts["train"] + parts["selection"]),
            "locked.jsonl": "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in parts["locked"]),
            "metadata.json": json.dumps(metadata, sort_keys=True, indent=2) + "\n",
            "oracle.json": json.dumps({row["id"]: row["target"] for row in parts["quick_eval"]}, indent=2, sort_keys=True) + "\n",
        }
        manifest = {
            "version": "public-task-v1",
            "license": source_info["license"],
            "provenance": source_info,
            "external_datasets": [source_info["name"]],
            "counts": {part: len(rows) for part, rows in parts.items()},
            "pilot_evidence_valid": True,
            "evaluation_purpose": "Locked comparison against a selection-chosen prompted baseline.",
            "grouping": "Families are contract or schema groups from the pinned public import and do not cross splits.",
            "selection_policy": "pilot.jsonl eval rows are selection only; locked.jsonl is excluded from training and selection.",
            "limitations": source_info["notice"] + " Generated SQL fixtures are not the original databases.",
            "sha256": {path: hashlib.sha256(text.encode()).hexdigest() for path, text in files.items()},
        }
        files["manifest.json"] = json.dumps(manifest, sort_keys=True, indent=2) + "\n"
        if folder.exists() and refresh:
            for path in folder.iterdir():
                if path.is_file():
                    path.unlink()
        folder.mkdir(exist_ok=True)
        for path, text in files.items():
            (folder / path).write_text(text, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "recipes")
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    build(args.output, refresh=args.refresh)
