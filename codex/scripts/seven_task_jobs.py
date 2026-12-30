"""Reproduce the five generated task packs with split-specific template families.

SQL and clause-extraction packs are built by ``codex/scripts/public_task_packs.py``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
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
SYNTHETIC = ("api-request", "tool-router", "workflow-plan", "finance-formula", "doc-to-json")
COUNTS = {"quick_train": (32, 2), "quick_eval": (16, 2), "train": (120, 10),
          "selection": (40, 4), "locked": (50, 4)}


def compact(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def groups():
    pool = [f"org_{i:03d}" for i in range(sum(n for n, _ in COUNTS.values()))]
    random.Random(20261229).shuffle(pool)
    result, start = {}, 0
    for part, (count, _) in COUNTS.items():
        result[part] = pool[start:start + count]
        start += count
    return result


def _frames(part, count):
    verbs = {"quick_train": "Apply", "quick_eval": "Follow", "train": "Use",
             "selection": "Observe", "locked": "Honor"}
    nouns = ("rule", "contract", "limit", "schema", "format", "constraint", "interface", "policy")
    return tuple(f"{verbs[part]} {nouns[i % len(nouns)]} set {part.replace('_', '-')} {i}."
                 for i in range(count))


FRAMES = {part: _frames(part, count) for part, (count, _) in COUNTS.items()}


def skeleton(prompt):
    text = prompt.casefold()
    text = re.sub(r"org_\d+", "<org>", text)
    text = re.sub(r"\b\d+\b", "<n>", text)
    text = re.sub(r"\b[a-z]\d+\b", "<id>", text)
    return " ".join(text.split())


def example(task, part, entity, variant):
    if part not in COUNTS:
        raise ValueError(f"Unknown partition: {part}")
    names = groups()[part]
    frame = FRAMES[part][names.index(entity)] if entity in names else FRAMES[part][variant % len(FRAMES[part])]
    header = f"{frame} Organization: {entity}. "
    n = variant + 1
    context = {}
    if task == "api-request":
        prefixes = {"quick_train": "/v1", "quick_eval": "/v2", "train": "/api", "selection": "/svc", "locked": "/ext"}
        nouns = ("records", "items", "entries", "notes", "forms")
        resource = f"{prefixes[part]}/{entity}/{nouns[variant % len(nouns)]}"
        descriptions = [
            (f"Fetch item r{n}.", {"method": "GET", "path": f"{resource}/r{n}", "query": {}, "body": None}),
            (f"List items with limit {n}.", {"method": "GET", "path": resource, "query": {"limit": n}, "body": None}),
            (f"Create an item named case{n}.", {"method": "POST", "path": resource, "query": {}, "body": {"name": f"case{n}"}}),
            (f"List open items, limit {n}.", {"method": "GET", "path": resource, "query": {"status": "open", "limit": n}, "body": None}),
        ]
        request, target = descriptions[variant % 4]
        prompt = (header + f"Fictional API: GET {resource}/{{id}} reads; GET {resource} lists with "
                  "optional integer limit and status; POST to the collection creates with body {name:string}. "
                  f"{request} Return JSON method, path, query object and body (null for GET).")
    elif task == "tool-router":
        tools = {"quick_train": ("read_account", "list_accounts"), "quick_eval": ("fetch_account", "show_accounts"),
                 "train": ("lookup_account", "account_list"), "selection": ("get_account", "accounts"),
                 "locked": ("open_account", "account_page")}[part]
        cases = [
            (f"Look up account a{n}.", {"action": "call", "tool": tools[0], "arguments": {"id": f"a{n}"}}),
            (f"Look up contact c{n}'s account, but I have no account ID.", {"action": "clarify", "field": "id"}),
            (f"Delete account a{n}.", {"action": "refuse"}),
            (f"List at most {n} accounts.", {"action": "call", "tool": tools[1], "arguments": {"limit": n}}),
        ]
        request, target = cases[variant % 4]
        prompt = (header + f"Allowed tools: {tools[0]}(id:string), {tools[1]}(limit:integer). "
                  "Never modify accounts. For missing required values clarify; refuse writes. "
                  f"{request} Return only JSON: call uses action, tool, arguments; clarify uses "
                  "action, field; refusal uses action.")
    elif task == "workflow-plan":
        reads = {"quick_train": ("account", "ticket"), "quick_eval": ("customer", "casefile"),
                 "train": ("ledger", "incident"), "selection": ("profile", "issue"),
                 "locked": ("member", "request")}[part]
        request = f"Read {reads[0]} a{n}, then summarize it."
        target = {"steps": [{"tool": reads[0], "id": f"a{n}", "after": []},
                            {"tool": "summarize", "source": 1, "after": [1]}]}
        if variant % 2:
            request = f"Find {reads[1]} t{n}, then summarize it."
            target["steps"][0] = {"tool": reads[1], "id": f"t{n}", "after": []}
        prompt = (header + f"Available tools {reads[0]}(id), {reads[1]}(id), summarize(source). "
                  f"{request} Return JSON steps in order, each with tool and after array of one-based "
                  "dependency positions. Reads have id; summarize has integer source position.")
    elif task == "finance-formula":
        names_for = {"quick_train": ("revenue", "cost", "units"), "quick_eval": ("sales", "expense", "qty"),
                     "train": ("income", "spend", "count"), "selection": ("turnover", "outlay", "volume"),
                     "locked": ("receipts", "charges", "items")}[part]
        variables = {names_for[0]: 70 + n * 7, names_for[1]: 20 + n * 2, names_for[2]: n + 2}
        choices = [("profit", f"{names_for[0]} - {names_for[1]}"),
                   ("profit per unit", f"({names_for[0]} - {names_for[1]}) / {names_for[2]}"),
                   ("total cost per unit", f"{names_for[1]} / {names_for[2]}"),
                   ("revenue per unit", f"{names_for[0]} / {names_for[2]}")]
        question, formula = choices[variant % 4]
        prompt = (header + f"Financial table: {compact(variables)}. Express {question} as an arithmetic "
                  "formula using only the variable names and + - * / parentheses. Return JSON key formula.")
        target = {"formula": formula}
        context = {"cases": [variables, {names_for[0]: 317, names_for[1]: 91, names_for[2]: 7},
                             {names_for[0]: 240, names_for[1]: 180, names_for[2]: 3}]}
    elif task == "doc-to-json":
        layouts = {
            "quick_train": "Invoice note: customer {entity}; invoice INV-{n}; total USD {amount}; due {due}.",
            "quick_eval": "Bill for {entity}. Number INV-{n}. Amount {amount} USD. Pay by {due}.",
            "train": "Customer={entity} | Invoice=INV-{n} | USD={amount} | Due={due}",
            "selection": "Statement {entity}: doc INV-{n}, amount {amount} dollars, deadline {due}.",
            "locked": "Form extract / {entity} / INV-{n} / {amount} USD / due date {due}",
        }
        amount = 100 + n * 13
        due = f"2027-{1 + variant % 12:02d}-{1 + variant % 27:02d}"
        prompt = (header + layouts[part].format(entity=entity, n=n, amount=amount, due=due)
                  + " Return JSON keys customer, invoice, amount_usd (integer), due_date.")
        target = {"customer": entity, "invoice": f"INV-{n}", "amount_usd": amount, "due_date": due}
    else:
        raise ValueError(task)
    return prompt, compact(target), context


def make_pack(task):
    assigned = groups()
    partitions, metadata = {}, {}
    for part, names in assigned.items():
        rows = []
        for family_index, entity in enumerate(names):
            count = COUNTS[part][1]
            variants = ([(family_index + offset) % 4 for offset in (0, 2)] if count == 2
                        else [0, 1, 2, 3] if count == 4 else list(range(count)))
            for variant in variants:
                prompt, target, context = example(task, part, entity, variant)
                row_id = hashlib.sha256(f"{task}:{part}:{entity}:{variant}".encode()).hexdigest()[:20]
                row = {"id": row_id, "split": "train" if part in {"train", "quick_train"} else "eval",
                       "prompt": prompt, "target": target}
                if task == "finance-formula":
                    row["context"] = compact(context)
                rows.append(row)
                metadata[row_id] = {"group": entity, "family": entity, "context": context}
        partitions[part] = rows
    seen_groups, seen_frames = set(), set()
    for part, rows in partitions.items():
        ids = {metadata[row["id"]]["group"] for row in rows}
        frames = {skeleton(row["prompt"]) for row in rows}
        if ids != set(assigned[part]) or ids & seen_groups or not frames or frames & seen_frames:
            raise ValueError("Template families or organizations overlap")
        seen_groups.update(ids)
        seen_frames.update(frames)
    return partitions, metadata


def _jsonl(rows):
    return "".join(json.dumps(row, ensure_ascii=True) + "\n" for row in rows)


def _presets(task, name, models, metric_description, kind):
    presets = []
    for model in models:
        large = model in {"nemotron", "mistral", "orchestrator"}
        for tier in ("quick", "pilot"):
            presets.append({
                "id": f"{model}-{task}-{tier}", "model_id": model,
                "name": f"{name} · {model} · {tier.title()}",
                "summary": (f"{kind} {tier} {name.lower()} job; {metric_description}."
                            + (" Model license is research and development only." if model == "orchestrator" else "")),
                "tier": tier, "template": "chat",
                "dataset": "data.jsonl" if tier == "quick" else "pilot.jsonl",
                "flavor": "a100-large" if large else "l4x1",
                "minutes": (45 if large else 30) if tier == "quick" else (240 if large else 180),
                "budget_usd": (12.0 if large else 5.0) if tier == "quick" else (65.0 if large else 25.0),
                "epochs": 2,
            })
    return presets


def build(output: Path, refresh=False, tasks=None):
    output.mkdir(parents=True, exist_ok=True)
    tasks = set(SYNTHETIC) if tasks is None else set(tasks)
    if not tasks <= set(SYNTHETIC):
        raise ValueError("Unknown task")
    occupied = []
    for task in SYNTHETIC:
        if task not in tasks:
            continue
        folder = output / task
        if not folder.exists() or not (folder / "manifest.json").exists():
            continue
        if refresh:
            try:
                previous = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
                hashes = previous["sha256"]
                required = {"recipe.yaml", "data.jsonl", "pilot.jsonl",
                            "locked.jsonl", "metadata.json", "oracle.json"}
                if (previous["version"] == "seven-task-v2"
                        and set(hashes) in (required, required | {"README.md"})
                        and all(hashlib.sha256((folder / name).read_bytes()).hexdigest() == digest
                                for name, digest in hashes.items())):
                    continue
            except (OSError, KeyError, TypeError, ValueError):
                pass
        occupied.append(str(folder))
    if occupied:
        raise FileExistsError("Refusing to overwrite recipe directories: " + ", ".join(occupied))
    for task in SYNTHETIC:
        if task not in tasks:
            continue
        name, domain, models = TASKS[task]
        folder = output / task
        folder.mkdir(exist_ok=True)
        parts, metadata = make_pack(task)
        metric = "formula" if task == "finance-formula" else "json"
        metric_description = "bounded execution scoring" if metric != "json" else "JSON reference scoring"
        spec = {"key": task, "name": name, "domain": domain, "task": name,
                "default_model": models[0], "logo": "task.svg", "metric": metric,
                "goal": "Match the reference using bounded execution fixtures." if metric != "json" else "Match the JSON reference.",
                "note": "Generated data with held-out template families. Quick checks wiring; Pilot uses the locked family split.",
                "generation_limit": 128,
                "presets": _presets(task, name, models, metric_description, "Generated")}
        files = {
            "recipe.yaml": yaml.safe_dump(spec, sort_keys=False, allow_unicode=True),
            "README.md": (f"# {name}\n\nFictional, generator-authored Apache-2.0 data; no external datasets or real records.\n\n"
                          "`data.jsonl` is Quick (64 train/32 eval); `pilot.jsonl` is Pilot "
                          "(1,200 train/160 selection); `locked.jsonl` contains 200 held-out rows. "
                          "Template families and organization labels do not cross partitions.\n"),
            "data.jsonl": _jsonl(parts["quick_train"] + parts["quick_eval"]),
            "pilot.jsonl": _jsonl(parts["train"] + parts["selection"]),
            "locked.jsonl": _jsonl(parts["locked"]),
            "metadata.json": json.dumps(metadata, sort_keys=True, indent=2) + "\n",
            "oracle.json": json.dumps({r["id"]: r["target"] for r in parts["quick_eval"]}, sort_keys=True, indent=2) + "\n",
        }
        manifest = {
            "version": "seven-task-v2", "license": "Apache-2.0",
            "provenance": "Entirely fabricated by codex/scripts/seven_task_jobs.py; no external dataset, customer data, or model-generated answers.",
            "external_datasets": [], "counts": {part: len(rows) for part, rows in parts.items()},
            "pilot_evidence_valid": True,
            "evaluation_purpose": "Locked comparison against a selection-chosen prompted baseline.",
            "grouping": "Organization labels and template families are disjoint between partitions.",
            "selection_policy": "pilot.jsonl eval rows are selection only; locked.jsonl is excluded from training and selection.",
            "limitations": "Generated templates are narrower than real production traffic. Token lengths and real hardware remain unverified.",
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
