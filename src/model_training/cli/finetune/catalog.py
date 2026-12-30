"""Curated contracts. Changing a Pilot pack requires reviewing and updating its pin."""

from dataclasses import dataclass
from decimal import Decimal

from model_training.catalog import profiles
from model_training.eval.validator import iter_rows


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

    def preset(self, tier):
        if tier not in ("quick", "pilot"):
            raise ValueError("Choose quick or pilot.")
        return f"{self.model}-{self.recipe}-{tier}"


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
    ),
)


def task_for(key):
    for task in TASKS:
        if key.lower() == task.key:
            return task
    raise ValueError("Choose sql, tools or clauses.")


def identify(record):
    for task in TASKS:
        for tier in ("quick", "pilot"):
            if task.preset(tier) == record.preset_id:
                return task, tier
    raise ValueError("Choose a supported run from finetune runs.")


def describe(svc, task, tier="quick", index=0):
    spec, preset = svc.registry.find_preset(task.preset(tier))
    if (
        spec.key,
        preset.model_id,
        preset.tier,
        preset.kind,
        preset.method,
        spec.metric,
    ) != (task.recipe, task.model, tier, "adapter", "lora", task.metric):
        raise ValueError("Preset no longer matches the task contract.")
    model = profiles(svc.registry)[task.model]
    path = svc.registry.dataset_path(
        spec.key, method=preset.method, explicit=preset.dataset
    )
    validation = svc.validate_dataset(
        spec.key, dataset_path=path, metric=spec.metric, method=preset.method
    )
    if not validation.valid or not validation.eval_rows:
        raise ValueError("Training data validation failed.")
    rows = iter_rows(path)
    samples = [r for r in rows if r["split"] == "train"]
    start = next((i for i, r in enumerate(samples) if r["id"] == task.example), None)
    if tier == "quick" and start is None:
        raise ValueError("The example changed. Review the task pack.")
    example = samples[((start or 0) + index) % len(samples)]
    price = svc.provider.quote(
        None, preset.flavor, preset.minutes, Decimal(str(preset.budget_usd))
    )
    _, pilot = svc.registry.find_preset(task.preset("pilot"))
    pilot_price = svc.provider.quote(
        None, pilot.flavor, pilot.minutes, Decimal(str(pilot.budget_usd))
    )
    return {
        "pilot_estimate": pilot_price.estimated_max_usd,
        "task": task.key,
        "title": task.title,
        "lab": task.lab,
        "repo": model.repo,
        "gated": model.gated,
        "tier": tier,
        "preset": preset.id,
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
        "example": {key: example[key] for key in ("id", "prompt", "target")},
    }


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
                "available": False,
                "reason": str(exc),
            }
        catalog.append(card)
    return catalog
