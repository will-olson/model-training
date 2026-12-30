"""Plan integrity and aggregate admission calculations."""

import shlex
from decimal import Decimal

from model_training.core.models import HardwareQuote
from model_training.eval import canonical, digest


def course_quote(provider, api, steps, budget):
    controller = dict(flavor="cpu-basic", timeout="23h")
    total = Decimal(0)
    live = True
    for item in [controller, *steps]:
        if item["flavor"] == "controller":
            continue
        limit = item["timeout"]
        minutes = int(limit[:-1]) * (60 if limit.endswith("h") else 1)
        q = provider.quote(api, item["flavor"], minutes, Decimal(str(budget)), strict=False)
        if q.unit_cost_usd is None:
            raise ValueError(f"Missing rate for {item['flavor']}")
        cost = Decimal(str(q.unit_cost_usd)) * minutes
        item.update(minutes=minutes, max_usd=str(cost))
        live &= q.live
        total += cost
    return HardwareQuote(
        flavor="cpu-basic",
        minutes=1380,
        budget_usd=budget,
        estimated_max_usd=float(total),
        live=live,
        within_budget=total <= Decimal(str(budget)),
        note=f"Controller USD {controller['max_usd']} plus all child job timeouts. Admission estimate only.",
    )


def seal(plan, **details):
    manifest = plan.model_dump(
        exclude={"plan_id", "manifest", "cli_command", "paid_cli_command", "warnings", "dataset"}
    )
    manifest.update(version=1, **details)
    plan.manifest = manifest
    plan.plan_id = digest(canonical(manifest).encode())
    if plan.dataset == "<uploaded>":
        plan.cli_command = plan.paid_cli_command = "Inline dataset. Save locally and replan before using CLI."
        return plan
    args = ["--recipe", plan.recipe, "--budget", str(plan.budget_usd)]
    if plan.preset_id:
        args.extend(["--preset", plan.preset_id])
    if plan.kind == "adapter":
        args.extend(["--dataset", plan.dataset, "--model", details["settings"]["model_id"], "--seed", str(details["settings"]["seed"])])
        for key in ("method", "backend", "metric", "epochs", "minutes", "flavor"):
            args.extend(["--" + key, str(getattr(plan, key))])
        settings = details["settings"]
        if "template_override" in settings:
            args.extend(["--template-override", settings["template_override"]])
        if "lora_override" in settings:
            override = settings["lora_override"]
            args.extend(["--lora-r", str(override["r"]), "--lora-alpha", str(override["alpha"])])
            for target in override["target_modules"]:
                args.extend(["--lora-target", target])
        if details["settings"].get("trackio_project"):
            args.extend(["--trackio-project", details["settings"]["trackio_project"]])
    else:
        args.extend(["--through", str(details["through"])])
        for key in ("sha", "slug"):
            if details.get(key):
                args.extend(["--" + key, details[key]])
    plan.cli_command = shlex.join(["uv", "run", "train", "jobs", "plan", *args])
    plan.paid_cli_command = shlex.join(
        [
            "uv",
            "run",
            "train",
            "jobs",
            "run",
            *args,
            "--paid",
            "--plan-id",
            plan.plan_id,
            "--idempotency-key",
            plan.plan_id,
        ]
    )
    return plan
