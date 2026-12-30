"""Reproduce seven fully synthetic task packs without network or private input.

Run with ``uv run python codex/scripts/seven_task_jobs.py``. Existing recipe
directories are never overwritten unless --refresh verifies their prior hashes;
--output allows reproducibility checks.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
TASKS = {
    "sql-query": ("Read-only SQL", "SQL", ["qwen-small", "llama"]),
    "api-request": ("Typed API request", "API", ["qwen", "liquid"]),
    "tool-router": ("Tool routing", "Tools", ["qwen", "nemotron", "orchestrator"]),
    "workflow-plan": ("Workflow planning", "Tools", ["orchestrator"]),
    "finance-formula": ("Finance formula", "Finance", ["nemotron", "mistral"]),
    "clause-extract": ("Clause extraction", "Documents", ["llama", "mistral"]),
    "doc-to-json": ("Document extraction", "Documents", ["qwen-small", "liquid"]),
}
COUNTS = {"quick_train": (32, 2), "quick_eval": (16, 2), "train": (120, 10),
          "selection": (40, 4), "locked": (50, 4)}


def compact(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def groups():
    # Randomly assign neutral fictional entities before any rows are generated.
    pool = [f"org_{i:03d}" for i in range(sum(n for n, _ in COUNTS.values()))]
    random.Random(20261229).shuffle(pool)
    result, start = {}, 0
    for part, (count, _) in COUNTS.items():
        result[part] = pool[start:start + count]
        start += count
    return result


def example(task, part, entity, variant):
    """Return a row; the partition never controls the scenario wording."""
    if part not in COUNTS:
        raise ValueError(f"Unknown partition: {part}")
    header = f"Organization: {entity}. "
    n = variant + 1
    context = {}
    if task == "sql-query":
        table = entity
        # Two mixed tables include the boundary and have different qualifying
        # counts. A third has no qualifying rows: without it, removing the
        # filter from MAX(amount) is mathematically indistinguishable. A
        # fourth makes the boundary the sole qualifying value.
        rows = [["a", n - 1, 3], ["b", n, 2], ["c", n + 3, 5]]
        fixture2 = [["d", n - 1, 6], ["e", n - 1, 1], ["f", n, 4],
                    ["g", n + 7, 6], ["h", n + 11, 8]]
        fixture3 = [["i", n - 1, 7], ["j", n - 1, 9]]
        fixture4 = [["k", n - 1, 2], ["l", n - 1, 5], ["m", n - 1, 7], ["n", n, 11]]
        choices = [
            ("total amount", f"SELECT SUM(amount) FROM {table}"),
            ("largest amount", f"SELECT MAX(amount) FROM {table}"),
            ("number of rows", f"SELECT COUNT(*) FROM {table}"),
            ("total quantity", f"SELECT SUM(quantity) FROM {table}"),
        ]
        question, sql = choices[variant % 4]
        sql += f" WHERE amount >= {n}"
        prompt = (header + f"SQLite table {table}(item TEXT, amount INTEGER, quantity INTEGER). "
                  f"Return only JSON with key sql containing a read-only query for the {question} "
                  f"among rows with amount at least {n}.")
        target = {"sql": sql}
        context = {"fixtures": [{"table": table, "rows": r} for r in (rows, fixture2, fixture3, fixture4)]}
    elif task == "api-request":
        resource = f"/v1/{entity}/records"
        case = variant % 4
        descriptions = [
            (f"Fetch record r{n}.", {"method": "GET", "path": f"{resource}/r{n}", "query": {}, "body": None}),
            (f"List records with limit {n}.", {"method": "GET", "path": resource, "query": {"limit": n}, "body": None}),
            (f"Create a record named case{n}.", {"method": "POST", "path": resource, "query": {}, "body": {"name": f"case{n}"}}),
            (f"List records in status open, limit {n}.", {"method": "GET", "path": resource, "query": {"status": "open", "limit": n}, "body": None}),
        ]
        request, target = descriptions[case]
        prompt = (header + f"Fictional API: GET {resource}/{{id}} reads; GET {resource} lists with "
                  "optional integer limit and status; POST to the collection creates with body {name:string}. "
                  f"{request} Return JSON method, path, query object and body (null for GET).")
    elif task == "tool-router":
        cases = [
            (f"Look up account a{n}.", {"action": "call", "tool": "read_account", "arguments": {"id": f"a{n}"}}),
            (f"Look up contact c{n}'s account, but I have no account ID.", {"action": "clarify", "field": "id"}),
            (f"Delete account a{n}.", {"action": "refuse"}),
            (f"List at most {n} accounts.", {"action": "call", "tool": "list_accounts", "arguments": {"limit": n}}),
        ]
        request, target = cases[variant % 4]
        prompt = (header + "Allowed tools: read_account(id:string), list_accounts(limit:integer). "
                  "Never modify accounts. For missing required values clarify; refuse writes. "
                  f"{request} Return only JSON: call uses action, tool, arguments; clarify uses "
                  "action, field; refusal uses action.")
    elif task == "workflow-plan":
        request = f"Read account a{n}, then summarize it."
        target = {"steps": [
            {"tool": "account", "id": f"a{n}", "after": []},
            {"tool": "summarize", "source": 1, "after": [1]},
        ]}
        if variant % 2:
            request = f"Find ticket t{n}, then summarize it."
            target["steps"][0] = {"tool": "ticket", "id": f"t{n}", "after": []}
        prompt = (header + "Available tools account(id), ticket(id), summarize(source). "
                  f"{request} Return JSON steps in order, each with tool and after array of one-based "
                  "dependency positions. Reads have id; summarize has integer source position.")
    elif task == "finance-formula":
        variables = {"revenue": 70 + n * 7, "cost": 20 + n * 2, "units": n + 2}
        choices = [("profit", "revenue - cost"), ("profit per unit", "(revenue - cost) / units"),
                   ("total cost per unit", "cost / units"), ("revenue per unit", "revenue / units")]
        question, formula = choices[variant % 4]
        prompt = (header + f"Financial table: {compact(variables)}. Express {question} as an arithmetic "
                  "formula using only the variable names and + - * / parentheses. Return JSON key formula.")
        target = {"formula": formula}
        context = {"cases": [variables, {"revenue": 317, "cost": 91, "units": 7},
                             {"revenue": 240, "cost": 180, "units": 3}]}
    elif task == "clause-extract":
        clauses = [
            ("renewal", "The agreement renews for one year unless either party objects."),
            ("termination", "Either party may terminate with thirty days notice."),
            ("confidentiality", "Both parties must protect confidential information."),
            ("renewal", None),
        ]
        clause_type, quote = clauses[variant % 4]
        passage = quote or "This agreement concerns office supplies. Payment is due within thirty days."
        prompt = (header + f"Document reference C-{n}. Passage: {passage} Extract the {clause_type} clause. Return JSON keys type "
                  "and quote, with the exact sentence as quote or null if not found.")
        target = {"type": clause_type, "quote": quote}
    elif task == "doc-to-json":
        amount = 100 + n * 13
        due = f"2027-{1 + variant % 12:02d}-{1 + variant % 27:02d}"
        prompt = (header + f"Invoice note: customer {entity}; invoice INV-{n}; total USD {amount}; "
                  f"due {due}. Return JSON keys customer, invoice, amount_usd (integer), due_date.")
        target = {"customer": entity, "invoice": f"INV-{n}", "amount_usd": amount, "due_date": due}
    else:
        raise ValueError(task)
    return prompt, compact(target), context


def make_pack(task):
    assigned = groups()
    partitions, metadata = {}, {}
    for part, names in assigned.items():
        rows = []
        for entity in names:
            # Draw from the same population in every split. Sampling a larger
            # number of rows for training must not change the value range.
            variants = random.Random(f"seven-task-v2:{task}:{entity}").sample(
                range(40), COUNTS[part][1]
            )
            for variant in variants:
                prompt, target, context = example(task, part, entity, variant)
                row_id = hashlib.sha256(f"{task}:{entity}:{variant}".encode()).hexdigest()[:20]
                row = {"id": row_id, "split": "train" if part in {"train", "quick_train"} else "eval",
                       "prompt": prompt, "target": target}
                if task in {"sql-query", "finance-formula"}:
                    row["context"] = compact(context)
                rows.append(row)
                metadata[row_id] = {"group": entity, "context": context}
        partitions[part] = rows
    # Entity separation is only a bookkeeping check, not template independence.
    seen = set()
    for part, rows in partitions.items():
        ids = {metadata[row["id"]]["group"] for row in rows}
        assert ids == set(assigned[part]) and not ids & seen
        assert all(f'Organization: {metadata[row["id"]]["group"]}.' in row["prompt"] for row in rows)
        seen.update(ids)
    return partitions, metadata


def _jsonl(rows):
    return "".join(json.dumps(row, ensure_ascii=True) + "\n" for row in rows)


def build(output: Path, refresh=False, tasks=None):
    output.mkdir(parents=True, exist_ok=True)
    tasks = set(TASKS) if tasks is None else set(tasks)
    if not tasks <= TASKS.keys():
        raise ValueError("Unknown task")
    occupied = []
    for task in TASKS:
        if task not in tasks:
            continue
        folder = output / task
        if not folder.exists():
            continue
        if refresh:
            try:
                previous = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
                hashes = previous["sha256"]
                required = {"recipe.yaml", "data.jsonl", "pilot.jsonl",
                            "locked.jsonl", "metadata.json", "oracle.json"}
                if (previous["version"] == "seven-task-synthetic-v1"
                        and set(hashes) in (required, required | {"README.md"})
                        and all(hashlib.sha256((folder / name).read_bytes()).hexdigest() == digest
                                for name, digest in hashes.items())):
                    continue
            except (OSError, KeyError, TypeError, ValueError):
                pass
        occupied.append(str(folder))
    if occupied:
        raise FileExistsError("Refusing to overwrite recipe directories: " + ", ".join(occupied))
    for task, (name, domain, models) in TASKS.items():
        if task not in tasks:
            continue
        folder = output / task
        folder.mkdir(exist_ok=True)
        parts, metadata = make_pack(task)
        metric = {"sql-query": "sql", "finance-formula": "formula"}.get(task, "json")
        metric_description = "bounded execution scoring" if metric != "json" else "JSON reference scoring"
        presets = []
        for model in models:
            large = model in {"nemotron", "mistral", "orchestrator"}
            for tier in ("quick", "pilot"):
                presets.append({
                    "id": f"{model}-{task}-{tier}", "model_id": model,
                    "name": f"{name} · {model} · {tier.title()}",
                    "summary": (f"Synthetic {tier} {name.lower()} wiring check, not valid for pilot evidence; {metric_description}."
                                + (" Model license is research and development only." if model == "orchestrator" else "")),
                    "tier": tier, "template": "chat",
                    "dataset": "data.jsonl" if tier == "quick" else "pilot.jsonl",
                    "flavor": "a100-large" if large else "l4x1",
                    "minutes": (45 if large else 30) if tier == "quick" else (240 if large else 180),
                    "budget_usd": (12.0 if large else 5.0) if tier == "quick" else (65.0 if large else 25.0),
                    "epochs": 2,
                })
        spec = {"key": task, "name": name, "domain": domain, "task": name,
                "default_model": models[0], "logo": "task.svg", "metric": metric,
                "goal": ("Match the reference using bounded execution fixtures." if metric != "json"
                         else "Match the JSON reference; execution graders are separate offline checks."),
                "note": "Shared synthetic templates: Quick and Pilot are wiring checks, not valid pilot evidence.",
                "generation_limit": 128, "presets": presets}
        files = {
            "recipe.yaml": yaml.safe_dump(spec, sort_keys=False, allow_unicode=True),
            "README.md": (
                f"# {name}\n\n"
                "Fictional, generator-authored Apache-2.0 data; no external datasets or real records. "
                "See manifest.json for provenance, hashes and limitations.\n\n"
                "`data.jsonl` is Quick (64 train/32 eval); `pilot.jsonl` is Pilot-sized "
                "(1,200 train/160 selection); `locked.jsonl` contains 200 held-out rows. "
                "These are wiring fixtures, not a valid pilot evaluation. `metadata.json` maps neutral IDs "
                "to fictional entity labels and trusted grading fixtures; these labels are not "
                "independent scenario or template families.\n\n"
                + ("Training and locked evaluation use the same bounded execution grader and "
                   "dataset-supplied row fixtures. The context is not part of the model prompt. "
                   if metric != "json" else
                   "Presets use the existing worker's exact JSON-reference metric. "
                   "`model_training.eval.task_graders.grade(task, prediction, target, context)` "
                   "is a separate offline check; SQL and formula answers are executed against "
                   "the row's trusted `context` from metadata. It is not integrated into worker scoring. ")
                +
                "All partitions reuse scenario templates and schemas; the declared entities do not "
                "establish independence. **These packs are not valid for pilot evidence or claims of "
                "generalization.** Randomized identifiers and hashes do not fix that. Tokenizer and real GPU execution "
                "remain unverified. Orchestrator is research-and-development only.\n"
            ),
            "data.jsonl": _jsonl(parts["quick_train"] + parts["quick_eval"]),
            "pilot.jsonl": _jsonl(parts["train"] + parts["selection"]),
            "locked.jsonl": _jsonl(parts["locked"]),
            "metadata.json": json.dumps(metadata, sort_keys=True, indent=2) + "\n",
            "oracle.json": json.dumps({r["id"]: r["target"] for r in parts["quick_eval"]},
                                      sort_keys=True, indent=2) + "\n",
        }
        manifest = {
            "version": "seven-task-synthetic-v1",
            "license": "Apache-2.0",
            "provenance": "Entirely fabricated by codex/scripts/seven_task_jobs.py; no external dataset, customer data, or model-generated answers.",
            "external_datasets": [],
            "counts": {part: len(rows) for part, rows in parts.items()},
            "pilot_evidence_valid": False,
            "evaluation_purpose": "Wiring and descriptive checks only; not valid for pilot evidence or generalization claims.",
            "grouping": "Fictional organization identifiers are disjoint between partitions but are not independent scenario, schema, API or template families. SQL tables share the same columns and API resources share the same specification.",
            "selection_policy": "pilot.jsonl eval rows are selection only; locked.jsonl is excluded from all training and selection.",
            "limitations": ("All splits reuse programmatic scenario templates and schemas, so organization separation is not semantic independence. Fixed deterministic assignment and unequal row counts can still reveal split membership; no leakage-free guarantee is made. No external CUAD or sql-create-context data are included. "
                            + ("Worker and standalone graders use bounded execution on the same fixtures. "
                               if metric != "json" else "Worker uses exact JSON reference scoring, not the standalone execution grader. ")
                            + "Token lengths and real hardware remain unverified."),
            "sha256": {path: hashlib.sha256(text.encode()).hexdigest() for path, text in files.items()},
        }
        files["manifest.json"] = json.dumps(manifest, sort_keys=True, indent=2) + "\n"
        for path, text in files.items():
            (folder / path).write_text(text, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "recipes")
    parser.add_argument("--refresh", action="store_true", help="Replace only verified, unchanged generated files")
    args = parser.parse_args()
    build(args.output, refresh=args.refresh)
