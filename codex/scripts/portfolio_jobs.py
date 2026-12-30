"""Reproduce the portfolio fixtures with family-disjoint Quick and Pilot splits."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
TASKS = {
    "stripe-invoices": ("Stripe invoice read", "Vendor tools", "Produce an offline Stripe invoice-read action.", "json", ["qwen", "qwen-small", "orchestrator"]),
    "reconciliation": ("Reconciliation triage", "Finance", "Classify invoice/payment agreement using supplied evidence.", "json", ["mistral", "nemotron"]),
    "contract-renewal": ("Contract renewal extraction", "Documents", "Extract renewal terms from text.", "json", ["llama", "liquid"]),
    "api-snippets": ("Python request builders", "Coding", "Write an offline Python request-building function.", "python", ["mistral", "qwen"]),
}
STATUSES = ("draft", "open", "paid", "uncollectible", "void")
STRIPE_INSTRUCTION = (
    "Return only JSON. Offline invoice reads: "
    '{"action":"retrieve","invoice":"ID"} or '
    '{"action":"list","params":{}} with only supplied customer, status, limit. '
    "Valid statuses: draft, open, paid, uncollectible, void; limit 1-100. "
    'If a required or invalid value needs clarification use {"action":"clarify","field":"FIELD"}. '
    'For writes or unrelated requests use {"action":"none"}. Request: '
)
STRIPE_GROUPS = (
    "retrieve", "customer", "status", "customer_status", "limit",
    "missing_invoice", "invalid_status", "write", "unrelated", "customer_limit",
)
PART_SIZES = {
    "quick_train": 64, "quick_eval": 32, "train": 1200, "selection": 160, "locked": 200,
}


def compact(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def template_family(template):
    normalized = re.sub(r"\{[^{}]+\}", "{value}", " ".join(template.casefold().split()))
    return hashlib.sha256(normalized.encode()).hexdigest()


def _stripe_templates():
    verbs = {
        "quick_train": ("Retrieve", "List", "Show", "Find", "Get"),
        "quick_eval": ("Inspect", "Display", "Return", "Fetch", "Locate"),
        "train": ("Load", "Collect", "Pull", "Read", "Open"),
        "selection": ("Review", "Present", "Gather", "Select", "Obtain"),
        "locked": ("Examine", "Surface", "Compile", "Extract", "Assemble"),
    }
    stems = {
        "retrieve": "invoice {inv}",
        "customer": "invoices for customer {cus}",
        "status": "invoices with status {status}",
        "customer_status": "{status} invoices for customer {cus}",
        "limit": "invoices with limit {limit}",
        "missing_invoice": "an invoice for {cus} whose invoice ID is missing",
        "invalid_status": "invoices for {cus} with status {invalid}",
        "write": "the write {verb} on invoice {inv}",
        "unrelated": "what {topic} means for customer {cus}",
        "customer_limit": "invoices for customer {cus} with limit {limit}",
    }
    templates = {}
    for part, words in verbs.items():
        rows = []
        for word in words:
            for group in STRIPE_GROUPS:
                rows.append(f"{word} {stems[group]}.")
        templates[part] = tuple(rows)
    return templates


STRIPE_TEMPLATES = _stripe_templates()


def stripe_example(part, index):
    templates = STRIPE_TEMPLATES[part]
    group_index = index % len(STRIPE_GROUPS)
    template = templates[index % len(templates)]
    token = hashlib.sha256(f"stripe-fixture:{part}:{index}".encode()).hexdigest()[:16]
    inv, cus = f"in_{token}", f"cus_{token}"
    status = STATUSES[(index // 10) % len(STATUSES)]
    limit = (index // 10) % 100 + 1
    invalid = ("pending", "overdue", "late", "processing")[(index // 10) % 4]
    verb = ("void", "delete", "finalize", "send")[(index // 10) % 4]
    topic = ("invoicing", "billing", "a receipt", "a credit note")[(index // 10) % 4]
    text = template.format(inv=inv, cus=cus, status=status, limit=limit, invalid=invalid, verb=verb, topic=topic)
    targets = (
        {"action": "retrieve", "invoice": inv},
        {"action": "list", "params": {"customer": cus}},
        {"action": "list", "params": {"status": status}},
        {"action": "list", "params": {"customer": cus, "status": status}},
        {"action": "list", "params": {"limit": limit}},
        {"action": "clarify", "field": "invoice"},
        {"action": "clarify", "field": "status"},
        {"action": "none"},
        {"action": "none"},
        {"action": "list", "params": {"customer": cus, "limit": limit}},
    )
    return (STRIPE_INSTRUCTION + text + f" Reference {token}.", compact(targets[group_index]),
            STRIPE_GROUPS[group_index], template_family(template))


def _family(part, index, width):
    return f"{part}-family-{index % width:02d}"


def example(key, part, index):
    token = hashlib.sha256(f"{key}:{part}:{index}".encode()).hexdigest()[:8]
    case = index % 4
    family = _family(part, index, 50 if part == "locked" else 40)
    if key == "reconciliation":
        invoice = f"I{token}"
        amount = 1000 + index * 13
        currency = "EUR" if index % 2 else "USD"
        payment_id = f"I{token}X" if case == 1 else invoice
        payment_amount = amount + 5 if case == 2 else amount
        p_currency = None if case == 3 else currency
        record = {"invoice": {"id": invoice, "amount": amount, "currency": currency},
                  "payment": {"invoice_id": payment_id, "amount": payment_amount, "currency": p_currency}}
        decision = ("match", "mismatch", "mismatch", "insufficient")[case]
        fields = ([], ["invoice_id"], ["amount"], ["currency"])[case]
        frames = {
            "quick_train": "Classify invoice versus payment",
            "quick_eval": "Score this invoice payment pair",
            "train": "Compare invoice and payment records",
            "selection": "Judge whether the payment matches",
            "locked": "Audit the invoice against the payment",
        }
        prompt = (
            f"{frames[part]}. Family {family}. Return JSON with decision (match, mismatch, insufficient) and fields. "
            "Compare invoice id to payment invoice_id, amount to amount, currency to currency. "
            "If any value is null use insufficient and list missing fields; otherwise list mismatched "
            "field names in invoice_id, amount, currency order. Record: " + compact(record)
        )
        groups = ["insufficient"] if decision == "insufficient" else ["match" if decision == "match" else "mismatch"]
        return prompt, compact({"decision": decision, "fields": fields}), family, groups
    if key == "contract-renewal":
        date = f"20{25 + index % 5:02}-{1 + index % 12:02}-{1 + index % 27:02}"
        term, notice = 1 + index % 5, 15 + index % 60
        clauses = [f"Effective date: {date}.", f"Term: {term} years.", f"Renewal notice: {notice} days."]
        values = [date, term, notice]
        if case:
            clauses[case - 1] = ("Effective date not stated.", "Term not stated.", "Renewal notice not stated.")[case - 1]
            values[case - 1] = None
        frames = {
            "quick_train": "Extract these terms",
            "quick_eval": "Read the renewal terms",
            "train": "Pull the stated contract terms",
            "selection": "Identify the renewal fields",
            "locked": "Collect the agreement dates and term",
        }
        prompt = (
            f"{frames[part]}; family {family}; return JSON keys effective_date (YYYY-MM-DD), term_years (integer), "
            f"notice_days (integer), using null for unstated values. Document {token}: " + " ".join(clauses)
        )
        groups = ["not_found"] if None in values else ["complete"]
        return prompt, compact(dict(zip(("effective_date", "term_years", "notice_days"), values))), family, groups
    forms = {
        "quick_train": "Using quick-train form {n}",
        "quick_eval": "Using quick-eval form {n}",
        "train": "Using train form {n}",
        "selection": "Using selection form {n}",
        "locked": "Using locked form {n}",
    }
    n = index % 5
    if case % 2 == 0:
        prompt = (
            f"Write only a function named fn_{token} with one argument named cursor. "
            f"{forms[part].format(n=n)}, return the resource name res_{token} and the supplied cursor. Do not call any API."
        )
        target = f"def fn_{token}(cursor):\n    return {{'resource': 'res_{token}', 'cursor': cursor}}"
        groups = ["build"]
    else:
        prompt = (
            f"Write only a function named fn_{token} with one argument named item_id. "
            f"{forms[part].format(n=n)}, reject a missing item id and otherwise return the resource name res_{token} with that item id. No API call."
        )
        target = (f"def fn_{token}(item_id):\n    if not item_id:\n"
                  f"        raise ValueError()\n    return {{'resource': 'res_{token}', 'id': item_id}}")
        groups = ["reject_missing"]
    return prompt, target, family, groups


def jsonl(rows):
    return "".join(json.dumps(row, ensure_ascii=True) + "\n" for row in rows)


def write(path, content):
    path.write_text(content, encoding="utf-8")


def _presets(key, name, task, models, dataset_for_pilot):
    presets = []
    for model in models:
        big = model in {"nemotron", "orchestrator", "mistral"}
        for tier in ("quick", "pilot"):
            presets.append(dict(
                id=f"{model}-{key}-{tier}", model_id=model, name=f"{name} · {model} · {tier.title()}",
                summary=task, tier=tier, template="chat",
                dataset="data.jsonl" if tier == "quick" else dataset_for_pilot,
                flavor="a100-large" if big else "l4x1",
                minutes=(45 if big else 30) if tier == "quick" else (240 if big else 180),
                epochs=2, budget_usd=(12.0 if big else 5.0) if tier == "quick" else (65.0 if big else 25.0),
            ))
    return presets


def _rows_for(key, part, count):
    rows, metadata = [], {}
    for i in range(count):
        if key == "stripe-invoices":
            prompt, target, subgroup, family = stripe_example(part, i)
            token = hashlib.sha256(f"stripe-fixture:{part}:{i}".encode()).hexdigest()[:16]
            row_id = f"stripe-{token}"
            groups = [subgroup]
        else:
            prompt, target, family, groups = example(key, part, i)
            row_id = hashlib.sha256(f"{key}:{part}:{i}".encode()).hexdigest()[:16]
        rows.append(dict(id=row_id, split="train" if part in {"train", "quick_train"} else "eval",
                         prompt=prompt, target=target))
        metadata[row_id] = {"family": family, "groups": groups, "subgroup": groups[0]}
    return rows, metadata


def _assert_isolated(parts, metadata):
    for attr in ("id", "prompt"):
        sets = [{row[attr].casefold().strip() for row in rows} for rows in parts.values()]
        if any(a & b for n, a in enumerate(sets) for b in sets[n + 1:]):
            raise ValueError("IDs or prompts overlap across partitions")
    families = [{entry["family"] for entry in mapping.values()} for mapping in metadata.values()]
    if any(a & b for n, a in enumerate(families) for b in families[n + 1:]):
                raise ValueError("template families overlap across partitions")
    if len({entry["family"] for entry in metadata["locked"].values()}) < 40:
        raise ValueError("Locked split needs at least 40 families")


def build_quick(key):
    name, domain, task, metric, models = TASKS[key]
    folder = ROOT / "recipes" / key
    folder.mkdir(parents=True, exist_ok=True)
    spec = dict(key=key, name=name, domain=domain, task=task, default_model=models[0], logo="task.svg",
                metric=metric, goal=f"Match the held-out reference using {metric} scoring.",
                note="Family-disjoint synthetic data. Quick checks wiring; Pilot uses the locked family split.",
                generation_limit=128,
                presets=_presets(key, name, task, models, "stripe-v1-training.jsonl" if key == "stripe-invoices" else "pilot.jsonl"))
    write(folder / "recipe.yaml", yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
    rows = []
    for part, count in (("quick_train", 64), ("quick_eval", 32)):
        part_rows, _ = _rows_for(key, part, count)
        rows.extend(part_rows)
    write(folder / "data.jsonl", jsonl(rows))
    write(folder / "oracle.json", json.dumps({r["id"]: r["target"] for r in rows if r["split"] == "eval"}, indent=2) + "\n")


def build_scaled(key):
    folder = ROOT / "recipes" / key
    parts, metadata = {}, {}
    for part, count in (("train", 1200), ("selection", 160), ("locked", 200)):
        parts[part], metadata[part] = _rows_for(key, part, count)
    _assert_isolated(parts, metadata)
    if key == "stripe-invoices":
        family_sets = {part: {template_family(t) for t in STRIPE_TEMPLATES[part]} for part in STRIPE_TEMPLATES}
        if any(a & b for n, a in enumerate(family_sets.values()) for b in list(family_sets.values())[n + 1:]):
            raise ValueError("A Stripe template appears in multiple partitions")
        payloads = {
            "stripe-v1-training.jsonl": jsonl(parts["train"] + parts["selection"]),
            "stripe-v1-locked.jsonl": jsonl(parts["locked"]),
            "stripe-v1-subgroups.json": json.dumps(metadata, indent=2, sort_keys=True) + "\n",
        }
        for filename, content in payloads.items():
            write(folder / filename, content)
        manifest = {
            "version": "stripe-synthetic-v2",
            "license": "Apache-2.0",
            "source": "Synthetic examples authored by codex/scripts/portfolio_jobs.py; no customer data or API calls.",
            "api_references": ["https://docs.stripe.com/api/invoices/retrieve", "https://docs.stripe.com/api/invoices/list"],
            "counts": {"train": 1200, "selection": 160, "locked": 200},
            "files_sha256": {name: hashlib.sha256(content.encode("utf-8")).hexdigest()
                             for name, content in payloads.items()},
            "split_method": "Partition-specific template families and opaque identifiers.",
            "selection_policy": "training.jsonl eval rows are selection only; locked.jsonl is excluded from training and selection.",
            "limitations": "Synthetic invoice wording is narrower than live Stripe traffic. Tokenizer profiling remains necessary.",
        }
        write(folder / "stripe-v1-manifest.json", json.dumps(manifest, indent=2, sort_keys=True) + "\n")
        return
    write(folder / "pilot.jsonl", jsonl(parts["train"] + parts["selection"]))
    write(folder / "locked.jsonl", jsonl(parts["locked"]))
    write(folder / "training-groups.json", json.dumps(
        {row_id: {"family": entry["family"], "groups": entry["groups"]}
         for part in ("train", "selection") for row_id, entry in metadata[part].items()},
        indent=2, sort_keys=True) + "\n")
    write(folder / "locked-groups.json", json.dumps(
        {row_id: {"family": entry["family"], "groups": entry["groups"]}
         for row_id, entry in metadata["locked"].items()},
        indent=2, sort_keys=True) + "\n")


def build_stripe_scaled():
    build_scaled("stripe-invoices")


def build():
    for key in TASKS:
        build_quick(key)
        build_scaled(key)


if __name__ == "__main__":
    build()
