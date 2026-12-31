"""Curated task contracts and model offers.

Changing a Pilot pack requires reviewing and updating its pin. Tasks are stable
workflow contracts; offers bind a task to a model/tier with an explicit
capability (train, evaluate, import).
"""

from dataclasses import dataclass, field
from decimal import Decimal

from model_training.catalog import profiles
from model_training.eval.validator import iter_rows


@dataclass(frozen=True)
class ModelOffer:
    """A model/tier binding for a task."""

    model: str
    tier: str
    preset: str
    capability: str = "train"  # train | evaluate | import
    lab: str = ""
    hardware: str = ""
    minutes: int = 0
    budget: float = 0.0
    summary: str = ""
    available: bool = True
    reason: str = ""
    default: bool = False


@dataclass(frozen=True)
class Task:
    key: str
    title: str
    lab: str
    model: str
    recipe: str
    metric: str
    example: str
    pin: str
    rubric: str
    instruction: str
    evaluator: str = "locked"
    collection: str = "general"
    license: str = ""
    note: str = ""
    offers: tuple[ModelOffer, ...] = field(default_factory=tuple)

    def preset(self, tier, model=None):
        if tier not in ("quick", "pilot"):
            raise ValueError("Choose quick or pilot.")
        wanted = model or self.model
        matches = [o for o in self.offers if o.model == wanted and o.tier == tier]
        for offer in matches:
            if offer.default:
                return offer.preset
        if matches:
            return matches[0].preset
        return f"{wanted}-{self.recipe}-{tier}"

    def offer(self, tier, model=None):
        wanted = model or self.model
        matches = [o for o in self.offers if o.model == wanted and o.tier == tier]
        for offer in matches:
            if offer.default:
                return offer
        return matches[0] if matches else None


# Evaluation-only frontier/external models. These never get a training quote.
EXTERNAL_OFFERS = {
    "ergo": {
        "repo": "Amazon-FMR/Ergo",
        "lab": "Amazon",
        "license": "Amazon Ergo Open-Weights License",
        "reason": "Evaluation only: 1.1T-parameter MoE; no compatible LoRA worker.",
    },
    "inkling": {
        "repo": "thinkingmachines/Inkling-2-Small",
        "lab": "Thinking Machines",
        "license": "See model card",
        "reason": "Evaluation only: use an external multimodal trainer and import predictions.",
    },
}


TASKS = (
    Task(
        "sql",
        "Answer a question with SQL",
        "Meta Llama 3.2 3B",
        "llama",
        "sql-query",
        "sql",
        "780587c67bb62de6b6f205fda0926e15174bfda009f62ac84b05281c4d35419f",
        "041357f0ff8356b94e36b38263a278cdb76c82daa9d67692d67e0e8239070671",
        "Compare query results on bounded fixtures. Never connects to your database. Meta access required.",
        'Return only {"sql":"SELECT ..."} using only the supplied schema. Check filters, grouping and aggregation.',
        evaluator="locked",
        offers=(
            ModelOffer("llama", "quick", "llama-sql-query-quick", lab="Meta Llama 3.2 3B"),
            ModelOffer("llama", "pilot", "llama-sql-query-pilot", lab="Meta Llama 3.2 3B"),
        ),
    ),
    Task(
        "tools",
        "Decide when to call a tool",
        "NVIDIA Nemotron Nano 4B",
        "nemotron",
        "tool-router",
        "json",
        "3230b2e2344da4e3db2f",
        "271a42b1187b1e31015b60a27ac7b042a2241d9115679ce645b3232b5d345538",
        "Match the tool and typed arguments, ask for missing information or refuse a write. No tools execute.",
        "Return one JSON object only. Use action call with tool and arguments, clarify with field, or refuse without extra fields.",
        evaluator="locked",
        offers=(
            ModelOffer("nemotron", "quick", "nemotron-tool-router-quick", lab="NVIDIA Nemotron Nano 4B"),
            ModelOffer("nemotron", "pilot", "nemotron-tool-router-pilot", lab="NVIDIA Nemotron Nano 4B"),
        ),
    ),
    Task(
        "clauses",
        "Find contract language",
        "Mistral 7B Instruct",
        "mistral",
        "clause-extract",
        "json",
        "0c5cf6b135494ff7efd93bcb40928755b7cf2523702e717a84f67236355ddf32",
        "1444a4b399c31b6631e45b78b5dd5e6ae443cef8c2834ac2876e0b60c3787442",
        "Match exact quotes in contract excerpts. Check positive and empty answers separately. No legal advice.",
        'Return only a JSON object with key quotes. Copy relevant spans verbatim in order. If absent use {"quotes":[]}.',
        evaluator="locked",
        offers=(
            ModelOffer("mistral", "quick", "mistral-clause-extract-quick", lab="Mistral 7B Instruct"),
            ModelOffer("mistral", "pilot", "mistral-clause-extract-pilot", lab="Mistral 7B Instruct"),
        ),
    ),
    Task(
        "support",
        "Route and escalate support tickets",
        "Meta Llama 3.2 3B",
        "llama",
        "support-escalation",
        "json",
        "",
        "",
        "Joint queue + escalation correctness under a supplied policy. Critical misses block advancement.",
        'Return only {"queue":"...","escalation":"...","reason_code":"..."} using the supplied policy.',
        evaluator="portfolio",
        offers=(
            ModelOffer("llama", "quick", "llama-support-escalation-quick", lab="Meta Llama 3.2 3B"),
            ModelOffer("llama", "pilot", "llama-support-escalation-pilot", lab="Meta Llama 3.2 3B"),
        ),
    ),
    Task(
        "reconcile",
        "Compare invoice and payment records",
        "Mistral 7B Instruct",
        "mistral",
        "reconciliation",
        "json",
        "",
        "",
        "Compare invoice ID, amount and currency in structured records. No money movement or ledger writes.",
        'Return only JSON with decision (match, mismatch, insufficient) and fields. Compare invoice ID, amount and currency. For missing values list only missing fields.',
        evaluator="portfolio",
        offers=(
            ModelOffer("mistral", "quick", "mistral-reconciliation-quick", lab="Mistral 7B Instruct", default=True),
            ModelOffer("mistral", "pilot", "mistral-reconciliation-pilot", lab="Mistral 7B Instruct", default=True),
        ),
    ),
    Task(
        "sdk",
        "Build Python SDK requests",
        "Mistral 7B Instruct",
        "mistral",
        "api-snippets",
        "python",
        "",
        "",
        "Functional tests on mock SDK contracts. AST match is diagnostic only.",
        "Return only a Python function that builds the request for the supplied SDK contract.",
        evaluator="portfolio_code",
        offers=(
            ModelOffer("mistral", "quick", "mistral-api-snippets-quick", lab="Mistral 7B Instruct"),
            ModelOffer("mistral", "pilot", "mistral-api-snippets-pilot", lab="Mistral 7B Instruct"),
        ),
    ),
    Task(
        "lecture-advisor",
        "Answer from a lecture excerpt",
        "Mistral 7B Instruct",
        "mistral",
        "lecture-advisor",
        "grounded",
        "",
        "",
        "Correct false premises, explain plainly, quote the lecture verbatim and cite course and lecture.",
        "Answer the question using the excerpt. Correct false premises, quote and cite the lecture when covered. Return JSON with answer, quote and citation.",
        evaluator="grounded",
        collection="stanford",
        license="CC BY-NC-SA 4.0",
        note="AI-drafted, not human-verified. Non-commercial lecture data.",
        offers=(
            ModelOffer("mistral", "quick", "mistral-lecture-advisor-quick", lab="Mistral 7B Instruct"),
            ModelOffer("mistral", "pilot", "mistral-lecture-advisor-pilot", lab="Mistral 7B Instruct"),
            ModelOffer("qwen", "quick", "qwen-lecture-advisor-quick", lab="Alibaba Qwen3-1.7B"),
            ModelOffer("qwen", "pilot", "qwen-lecture-advisor-pilot", lab="Alibaba Qwen3-1.7B"),
            ModelOffer("liquid", "quick", "liquid-lecture-advisor-quick", lab="Liquid AI LFM2.5-1.2B"),
            ModelOffer("liquid", "pilot", "liquid-lecture-advisor-pilot", lab="Liquid AI LFM2.5-1.2B"),
            ModelOffer("llama", "quick", "llama-lecture-advisor-quick", lab="Meta Llama 3.2 3B"),
            ModelOffer("llama", "pilot", "llama-lecture-advisor-pilot", lab="Meta Llama 3.2 3B"),
        ),
    ),
    Task(
        "reconcile-evidence",
        "Extract remittance evidence for review",
        "Mistral 7B Instruct",
        "mistral",
        "reconciliation-messy",
        "json",
        "",
        "",
        "Synthetic research cases. Match the full evidence JSON, including review decisions. No money moves.",
        'Return JSON with invoice_refs, amount_minor, currency, evidence and disposition. Copy evidence verbatim and use review for ambiguity.',
        evaluator="portfolio",
        note="Synthetic examples; review representative cases before relying on scores.",
        offers=(
            ModelOffer("mistral", "quick", "mistral-reconciliation-messy-quick", lab="Mistral 7B Instruct"),
            ModelOffer("mistral", "pilot", "mistral-reconciliation-messy-pilot", lab="Mistral 7B Instruct"),
        ),
    ),
)


def task_for(key):
    for task in TASKS:
        if key.lower() == task.key:
            return task
    raise ValueError("Choose " + ", ".join(task.key for task in TASKS) + ".")


def identify(record):
    for task in TASKS:
        for offer in task.offers:
            if offer.preset == record.preset_id:
                return task, offer.tier
        for tier in ("quick", "pilot"):
            if task.preset(tier) == record.preset_id:
                return task, tier
    raise ValueError("Choose a supported run from finetune runs.")


def offers_for(svc, task, tier=None):
    """Return trainable model offers plus evaluation-only external offers."""
    result = []
    for offer in task.offers:
        if tier and offer.tier != tier:
            continue
        result.append(offer)
    if task.key in ("sdk", "lecture-advisor"):
        for model, info in EXTERNAL_OFFERS.items():
            result.append(
                ModelOffer(
                    model,
                    tier or "quick",
                    "",
                    capability="evaluate",
                    lab=info["lab"],
                    summary=info["reason"],
                    available=True,
                    reason=info["reason"],
                )
            )
    return result


def describe(svc, task, tier="quick", index=0, model=None):
    model_id = model or task.model
    offer = task.offer(tier, model_id)
    if offer is None and model_id in EXTERNAL_OFFERS:
        info = EXTERNAL_OFFERS[model_id]
        return {
            "task": task.key,
            "title": task.title,
            "lab": info["lab"],
            "model": model_id,
            "repo": info["repo"],
            "gated": False,
            "tier": tier,
            "preset": None,
            "capability": "evaluate",
            "train": 0,
            "eval": 0,
            "data_sha256": None,
            "metric": task.metric,
            "source": task.note,
            "rubric": task.rubric,
            "hardware": "external",
            "timeout_minutes": 0,
            "budget": 0,
            "estimate": None,
            "price_source": "external",
            "available": True,
            "reason": info["reason"],
            "license": info["license"],
            "example": {"id": "", "prompt": "", "target": ""},
        }
    if offer is None:
        raise ValueError(f"No {tier} offer for {task.key} on {model_id}.")
    spec, preset = svc.registry.find_preset(offer.preset)
    if (
        spec.key,
        preset.model_id,
        preset.tier,
        preset.kind,
        preset.method,
        spec.metric,
    ) != (task.recipe, model_id, tier, "adapter", "lora", task.metric):
        raise ValueError("Preset no longer matches the task contract.")
    model_profile = profiles(svc.registry)[model_id]
    path = svc.registry.dataset_path(
        spec.key, method=preset.method, explicit=preset.dataset
    )
    validation = svc.validate_dataset(
        spec.key, dataset_path=path, metric=spec.metric, method=preset.method
    )
    if not validation.valid or not validation.eval_rows:
        raise ValueError("Training data validation failed.")
    rows = list(iter_rows(path))
    samples = [r for r in rows if r["split"] == "train"]
    start = next((i for i, r in enumerate(samples) if r["id"] == task.example), None)
    if tier == "quick" and task.example and start is None:
        raise ValueError("The example changed. Review the task pack.")
    example = samples[((start or 0) + index) % len(samples)]
    price = svc.provider.quote(
        None, preset.flavor, preset.minutes, Decimal(str(preset.budget_usd))
    )
    _, pilot = svc.registry.find_preset(task.preset("pilot", model_id))
    pilot_price = svc.provider.quote(
        None, pilot.flavor, pilot.minutes, Decimal(str(pilot.budget_usd))
    )
    card = {
        "pilot_estimate": pilot_price.estimated_max_usd,
        "task": task.key,
        "title": task.title,
        "lab": offer.lab or task.lab,
        "model": model_id,
        "repo": model_profile.repo,
        "gated": model_profile.gated,
        "tier": tier,
        "preset": preset.id,
        "capability": offer.capability,
        "train": validation.train_rows,
        "eval": validation.eval_rows,
        "data_sha256": validation.data_sha256,
        "metric": spec.metric,
        "source": spec.note,
        "rubric": task.rubric,
        "hardware": preset.flavor,
        "timeout_minutes": preset.minutes,
        "budget": preset.budget_usd,
        "estimate": price.estimated_max_usd,
        "price_source": "offline",
        "available": True,
        "license": task.license,
        "example": {key: example[key] for key in ("id", "prompt", "target")},
    }
    if task.key in ("support", "reconcile"):
        from .baselines import baseline_report

        card["baseline"] = baseline_report(task, rows)
    if tier == "pilot":
        from .baselines import known_selection_retrieval
        card["retrieval_baseline"] = known_selection_retrieval(validation.data_sha256)
    return card


def cards(svc):
    catalog = []
    for task in TASKS:
        try:
            card = describe(svc, task)
            card.pop("example")
        except (ValueError, KeyError, OSError) as exc:
            card = {
                "task": task.key,
                "title": task.title,
                "lab": task.lab,
                "model": task.model,
                "capability": "train",
                "available": False,
                "reason": str(exc),
            }
        catalog.append(card)
    return catalog