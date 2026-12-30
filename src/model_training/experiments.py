"""Serializable, budgeted sequential experiments. Each step is a normal approved adapter run."""

import json
from decimal import Decimal
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from model_training.eval import canonical, digest


class Gate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    minimum_score: float = Field(default=0, ge=0, le=1)
    minimum_gain: float = Field(default=0, ge=-1, le=1)
    max_regression: float = Field(default=1, ge=0, le=1)
    min_rows: int = Field(default=30, ge=1)

    def assess(self, report):
        if report.n < self.min_rows:
            return "inconclusive"
        if (
            report.candidate < self.minimum_score
            or report.gain < self.minimum_gain
            or report.worse / report.n > self.max_regression
        ):
            return "rejected"
        return "accepted"


class Candidate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    model_id: str
    method: str = "lora"
    backend: str = "peft"
    epochs: int = Field(default=2, ge=1, le=5)
    minutes: int = Field(default=30, ge=5, le=720)
    flavor: str = "l4x1"


class Experiment(BaseModel):
    model_config = ConfigDict(extra="forbid")
    recipe_key: str
    dataset_path: str | None = None
    budget_usd: float = Field(gt=0, allow_inf_nan=False)
    candidates: list[Candidate] = Field(min_length=1, max_length=100)
    gate: Gate = Gate()
    stop_on_accept: bool = False

    def requests(self):
        return [
            dict(
                recipe_key=self.recipe_key,
                dataset_path=self.dataset_path,
                budget_usd=self.budget_usd,
                **item.model_dump(),
            )
            for item in self.candidates
        ]


def compare(svc, identifiers, gate=None):
    gate = gate or Gate()
    results = []
    cohort = None
    for identifier in identifiers:
        report = svc.load_report(identifier)
        run = svc.store.get(identifier) if not Path(identifier).is_file() else None
        data_hash = run.config.get("data_sha256") if run else json.loads(Path(identifier).read_text()).get("data_sha256")
        fingerprint = (
            report.metric,
            tuple(sorted(report.by_id)),
            data_hash,
        )
        if cohort is not None and cohort != fingerprint:
            raise ValueError("Comparison requires the same metric, dataset and held-out IDs")
        cohort = fingerprint
        results.append(
            dict(
                run=str(identifier),
                model=report.model,
                score=report.candidate,
                n=report.n,
                gain=report.gain,
                interval=report.interval,
                max_usd=run.estimated_max_compute_usd if run else None,
                decision=gate.assess(report),
            )
        )
    return sorted(results, key=lambda row: (-row["score"], float(row["max_usd"] or "inf")))


def sweep(svc, spec, *, paid=False, approval=None):
    requests = spec.requests()
    plans = [svc.plan_job(**request) for request in requests]
    if len({(p.metric, p.data_sha256) for p in plans}) != 1:
        raise ValueError("Use one common dataset and metric across candidates")
    if any(p.quote.unit_cost_usd is None for p in plans):
        raise ValueError("Unknown hardware rate")
    total = sum(Decimal(str(p.quote.unit_cost_usd)) * p.minutes for p in plans)
    manifest = dict(experiment=spec.model_dump(), plans=[p.manifest for p in plans])
    key = digest(canonical(manifest).encode())
    result = dict(
        approval=key,
        maximum_usd=str(total),
        within_budget=total <= Decimal(str(spec.budget_usd)),
        live=all(p.quote.live for p in plans),
        **manifest,
    )
    if not paid:
        return result
    if approval != key or not result["live"] or not result["within_budget"]:
        raise ValueError("Review and approve a live experiment within budget")
    directory = svc.store.runs_dir / "experiments" / key
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "manifest.json").write_text(canonical(result))
    completed = []
    for index, (params, plan) in enumerate(zip(requests, plans, strict=True)):
        run = svc.submit_job(**params, paid=True, plan_id=plan.plan_id, idempotency_key=f"{key}-{index}")
        run = svc.wait_for_run(run.run_id)
        if run.stage != "COMPLETED":
            raise RuntimeError(f"Stopped at {run.run_id} in stage {run.stage}")
        svc.export_run(run.run_id)
        completed.append(run.run_id)
        result["ranking"] = compare(svc, completed, spec.gate)
        (directory / f"step-{index}.json").write_text(json.dumps(result["ranking"], indent=2))
        accepted = [r for r in result["ranking"] if r["decision"] == "accepted"]
        result["selected"] = accepted[0]["run"] if accepted else None
        if accepted and spec.stop_on_accept:
            break
    return result


def replan(svc, identifier, dataset=None, model=None, epochs=None):
    """Reconstruct an adapter plan and report any drift before an intentional fork."""
    run = svc.get_run(identifier, refresh=False)
    original = run.config.get("manifest")
    if not original or run.kind != "adapter":
        raise ValueError("A versioned adapter receipt is required")
    inputs = {k: original[k] for k in ("preset_id", "method", "metric", "backend", "flavor",
                                       "minutes", "budget_usd")}
    plan = svc.plan_job(**inputs, recipe_key=run.recipe, dataset_path=dataset,
                        model_id=model or original["settings"]["model_id"],
                        seed=original["settings"].get("seed", 42),
                        trackio_project=original["settings"].get("trackio_project"),
                        epochs=epochs if epochs is not None else original["epochs"])
    if plan.data_sha256 != original["data_sha256"] and dataset is None:
        raise ValueError("Dataset changed. Supply the original dataset explicitly or fork with --dataset.")
    changed = sorted(k for k in plan.manifest if original.get(k) != plan.manifest[k])
    return dict(parent=run.run_id, changed_fields=changed, plan=plan.model_dump())
