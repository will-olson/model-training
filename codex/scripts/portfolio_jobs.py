"""Reproduce the portfolio's synthetic fixtures; no network or private input."""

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

# Each split has its own manually authored template per semantic subgroup.
# Family means a concrete template, not the broad subgroup shared across splits.
STRIPE_TEMPLATES = {
    "quick_train": (
        "Retrieve invoice {inv}.", "List invoices for customer {cus}.",
        "List invoices with status {status}.", "List {status} invoices for customer {cus}.",
        "List invoices with limit {limit}.", "Retrieve an invoice for {cus}; the invoice ID is missing.",
        "List invoices for {cus} with status {invalid}.", "{verb} invoice {inv}.",
        "Explain {topic} to customer {cus}.", "List invoices for customer {cus} with limit {limit}.",
    ),
    "quick_eval": (
        "Look up invoice {inv}.", "Show customer {cus}'s invoices.",
        "Find invoices whose status is {status}.", "Find {status} invoices belonging to {cus}.",
        "Show at most {limit} invoices.", "I need an invoice for {cus} looked up but don't have its ID.",
        "Find invoices for {cus} with status {invalid}.", "Please {verb} invoice {inv}.",
        "What does {topic} mean to customer {cus}?", "Show up to {limit} invoices belonging to {cus}.",
    ),
    "train": (
        "Fetch invoice {inv} by its ID.", "Get invoices belonging to customer {cus}.",
        "Get invoices filtered by status {status}.", "Get {status} invoices belonging to customer {cus}.",
        "Get invoices, limited to {limit} results.", "Fetch a specific invoice for {cus}; I omitted the invoice ID.",
        "Get {cus}'s invoices whose status is {invalid}.", "{verb} invoice {inv} now.",
        "Describe {topic} to customer {cus}.", "Get customer {cus}'s invoices, limit {limit}.",
    ),
    "selection": (
        "Which details are on invoice {inv}?", "Show billing records for customer {cus}, invoices only.",
        "Show me invoices in the {status} state.", "Show {status} state invoices for customer {cus}.",
        "Return no more than {limit} invoice records.", "Look up my invoice for {cus}, but I cannot specify its identifier.",
        "Show invoices for {cus} in the {invalid} state.", "For invoice {inv}, please {verb} it.",
        "Define {topic} in plain language for {cus}.", "For customer {cus}, show at most {limit} invoices.",
    ),
    "locked": (
        "Inspect the invoice identified as {inv}.", "Find the invoices associated with customer {cus}.",
        "Filter the invoice collection to {status}.", "Filter customer {cus}'s invoice collection to {status}.",
        "Cap the invoice listing at {limit} entries.", "Inspect a particular invoice for {cus}; its identifier was not provided.",
        "Filter {cus}'s invoices by the {invalid} status.", "On invoice {inv}, perform the operation {verb}.",
        "How would you define {topic} for {cus}?", "Find invoices for {cus}; cap results at {limit}.",
    ),
}
STRIPE_GROUPS = (
    "retrieve", "customer", "status", "customer_status", "limit",
    "missing_invoice", "invalid_status", "write", "unrelated", "customer_limit",
)


def compact(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def template_family(template):
    normalized = re.sub(r"\{[^{}]+\}", "{value}", " ".join(template.casefold().split()))
    return hashlib.sha256(normalized.encode()).hexdigest()


def stripe_example(part, index):
    group = index % len(STRIPE_GROUPS)
    # Opaque deterministic identifiers do not disclose the partition.
    token = hashlib.sha256(f"stripe-fixture:{part}:{index}".encode()).hexdigest()[:16]
    inv, cus = f"in_{token}", f"cus_{token}"
    status = STATUSES[(index // 10) % len(STATUSES)]
    limit = (index // 10) % 100 + 1
    invalid = ("pending", "overdue", "late", "processing")[(index // 10) % 4]
    verb = ("void", "delete", "finalize", "send")[(index // 10) % 4]
    topic = ("invoicing", "billing", "a receipt", "a credit note")[(index // 10) % 4]
    text = STRIPE_TEMPLATES[part][group].format(
        inv=inv, cus=cus, status=status, limit=limit, invalid=invalid, verb=verb, topic=topic
    )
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
    return STRIPE_INSTRUCTION + text, compact(targets[group]), STRIPE_GROUPS[group]


def example(key, split, index):
    """Return a Quick example. Held-out entities and wording are disjoint."""
    held = split == "eval"
    if key == "stripe-invoices":
        prompt, target, _ = stripe_example("quick_eval" if held else "quick_train", index)
        token = hashlib.sha256(f"stripe-quick:{split}:{index}".encode()).hexdigest()[:16]
        return prompt + f" Reference {token}.", target
    tag = f"{'E' if held else 'T'}{index:03}"
    case = index % 4
    if key == "reconciliation":
        invoice = f"I{tag}"
        amount = 1000 + index * 13
        currency = "EUR" if index % 2 else "USD"
        payment_id = f"I{tag}X" if case == 1 else invoice
        payment_amount = amount + 5 if case == 2 else amount
        p_currency = None if case == 3 else currency
        record = {"invoice": {"id": invoice, "amount": amount, "currency": currency},
                  "payment": {"invoice_id": payment_id, "amount": payment_amount, "currency": p_currency}}
        decision = ("match", "mismatch", "mismatch", "insufficient")[case]
        fields = ([], ["invoice_id"], ["amount"], ["currency"])[case]
        instruction = ("Classify invoice versus payment" if not held else "Compare this payment with its invoice")
        prompt = (
            f"{instruction}. Return JSON with decision (match, mismatch, insufficient) and fields. "
            "Compare invoice id to payment invoice_id, amount to amount, currency to currency. "
            "If any value is null use insufficient and list missing fields; otherwise list mismatched "
            "field names in invoice_id, amount, currency order. Record: " + compact(record)
        )
        return prompt, compact({"decision": decision, "fields": fields})
    if key == "contract-renewal":
        date = f"20{25 + index % 5:02}-{1 + index % 12:02}-{1 + index % 27:02}"
        term, notice = 1 + index % 5, 15 + index % 60
        # Explicit missingness, not guesses from an ambiguous clause.
        clauses = [f"Effective date: {date}.", f"Term: {term} years.", f"Renewal notice: {notice} days."]
        values = [date, term, notice]
        if case:
            clauses[case - 1] = ("Effective date not stated.", "Term not stated.", "Renewal notice not stated.")[case - 1]
            values[case - 1] = None
        prefix = "Extract these terms" if not held else "Read the following contract and extract the terms"
        prompt = (
            f"{prefix}; return JSON keys effective_date (YYYY-MM-DD), term_years (integer), "
            f"notice_days (integer), using null for unstated values. Document {tag}: " + " ".join(clauses)
        )
        return prompt, compact(dict(zip(("effective_date", "term_years", "notice_days"), values)))
    # A fictional local contract: returns data, never makes a request.
    keyname = f"{'eval' if held else 'train'}_{index:03}"
    if case % 2 == 0:
        prompt = (
            f"Offline mocked API: write only def build_{tag.lower()}(cursor) returning a dict with "
            f"fields named resource and cursor containing '{keyname}' and the supplied pagination cursor. Do not call any API."
        )
        target = f"def build_{tag.lower()}(cursor):\n    return {{'resource': '{keyname}', 'cursor': cursor}}"
    else:
        prompt = (
            f"Offline mocked API: write only def build_{tag.lower()}(item_id) that raises ValueError "
            f"if item_id is falsy, otherwise returns a dict with fields named resource and id "
            f"containing '{keyname}' and the item identifier. No API call."
        )
        target = (f"def build_{tag.lower()}(item_id):\n    if not item_id:\n"
                  f"        raise ValueError()\n    return {{'resource': '{keyname}', 'id': item_id}}")
    return prompt, target


def jsonl(rows):
    return "".join(json.dumps(row, ensure_ascii=True) + "\n" for row in rows)


def write(path, content):
    path.write_text(content, encoding="utf-8")


def build_quick(key):
    name, domain, task, metric, models = TASKS[key]
    folder = ROOT / "recipes" / key
    folder.mkdir(parents=True, exist_ok=True)
    presets = []
    for model in models:
        big = model in {"nemotron", "orchestrator", "mistral"}
        presets.append(dict(id=f"{model}-{key}", model_id=model, name=f"{name} · {model}",
                            summary=task, flavor="a100-large" if big else "l4x1",
                            minutes=45 if big else 30, epochs=2, budget_usd=8.0 if big else 3.0))
    spec = dict(key=key, name=name, domain=domain, task=task, default_model=models[0], logo="task.svg",
                metric=metric, goal=f"Match the held-out reference using {metric} scoring.",
                note="Synthetic Quick wiring check, not a deployment evaluation.", generation_limit=128,
                presets=presets)
    write(folder / "recipe.yaml", yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
    rows = []
    for split, count in (("train", 64), ("eval", 32)):
        for i in range(count):
            prompt, target = example(key, split, i)
            rows.append(dict(id=f"{key}-{split}-{i:03}", split=split, prompt=prompt, target=target))
    write(folder / "data.jsonl", jsonl(rows))
    write(folder / "oracle.json", json.dumps({r["id"]: r["target"] for r in rows if r["split"] == "eval"}, indent=2) + "\n")


def build_stripe_scaled():
    folder = ROOT / "recipes" / "stripe-invoices"
    parts = {"train": 1200, "selection": 160, "locked": 200}
    rows, metadata = {}, {}
    family_sets = {
        part: {template_family(t) for t in STRIPE_TEMPLATES[part]}
        for part in parts
    }
    if any(a & b for n, a in enumerate(family_sets.values()) for b in list(family_sets.values())[n + 1:]):
        raise ValueError("A Stripe template appears in multiple partitions")
    for part, count in parts.items():
        rows[part], metadata[part] = [], {}
        for i in range(count):
            prompt, target, subgroup = stripe_example(part, i)
            token = hashlib.sha256(f"stripe-fixture:{part}:{i}".encode()).hexdigest()[:16]
            prompt += f" Reference {token}."
            row_id = f"stripe-{token}"
            rows[part].append(dict(id=row_id, split="train" if part == "train" else "eval",
                                   prompt=prompt, target=target))
            template = STRIPE_TEMPLATES[part][i % len(STRIPE_GROUPS)]
            metadata[part][row_id] = {
                "subgroup": subgroup,
                "family": template_family(template),
            }
    # Verify both exact and normalized prompts, template families and IDs do not cross partitions.
    for attr in ("id", "prompt"):
        sets = [{r[attr].casefold().strip() for r in rows[p]} for p in parts]
        assert all(not a & b for n, a in enumerate(sets) for b in sets[n + 1:])
    families = [{m["family"] for m in metadata[p].values()} for p in parts]
    assert all(not a & b for n, a in enumerate(families) for b in families[n + 1:])
    payloads = {
        "stripe-v1-training.jsonl": jsonl(rows["train"] + rows["selection"]),
        "stripe-v1-locked.jsonl": jsonl(rows["locked"]),
        "stripe-v1-subgroups.json": json.dumps(metadata, indent=2, sort_keys=True) + "\n",
    }
    for filename, content in payloads.items():
        write(folder / filename, content)
    manifest = {
        "version": "stripe-synthetic-v1",
        "license": "Apache-2.0",
        "source": "Synthetic examples authored by codex/scripts/portfolio_jobs.py; no customer data or API calls.",
        "api_references": ["https://docs.stripe.com/api/invoices/retrieve", "https://docs.stripe.com/api/invoices/list"],
        "counts": parts,
        "files_sha256": {name: hashlib.sha256(content.encode("utf-8")).hexdigest()
                         for name, content in payloads.items()},
        "split_method": "Manually distinct template families and entity namespaces per partition before generating variants.",
        "selection_policy": "training.jsonl eval rows are selection only; locked.jsonl is excluded from training and selection.",
        "limitations": "Only ten locked templates; opaque identifiers do not ensure semantic independence. Public synthetic data and repeated patterns limit generalization. Tokenizer profiling remains necessary.",
    }
    write(folder / "stripe-v1-manifest.json", json.dumps(manifest, indent=2, sort_keys=True) + "\n")


def build():
    for key in TASKS:
        build_quick(key)
    build_stripe_scaled()


if __name__ == "__main__":
    build()
