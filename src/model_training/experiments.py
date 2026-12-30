"""Serializable, budgeted sequential experiments. Each step is a normal approved adapter run."""

import json
from decimal import Decimal
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from model_training.catalog import LoraOverride
from model_training.eval import canonical, digest

Decision = Literal["passed", "rejected", "inconclusive"]


class Gate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    minimum_score: float = Field(default=0, ge=0, le=1)
    minimum_gain: float = Field(default=0.1, ge=-1, le=1)
    max_regression: float = Field(default=1, ge=0, le=1)
    min_rows: int = Field(default=30, ge=1)

    def assess(self, report) -> Decision:
        if report.n >= self.min_rows and (
            report.candidate < self.minimum_score
            or report.gain < self.minimum_gain
            or report.worse / report.n > self.max_regression
        ):
            return "rejected"
        interval = getattr(report, "interval", None)
        families = getattr(report, "families", None) or getattr(report, "declared_groups", None)
        safety = getattr(report, "safety", None)
        selected = bool(getattr(report, "baseline_selected_on_selection", False))
        disjoint = bool(getattr(report, "families_disjoint", False))
        if (isinstance(interval, (list, tuple)) and len(interval) == 2
                and type(families) is int and families >= 40 and safety and selected and disjoint):
            regression = any(
                item.get("candidate", 0) < item.get("baseline", 0)
                for item in (safety.values() if isinstance(safety, dict) else [])
            )
            if report.gain < 0.1 or interval[0] <= 0 or regression:
                return "rejected"
            return "passed"
        return "inconclusive"


class Candidate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    model_id: str
    preset_id: str | None = None
    template_override: Literal["task", "chat"] | None = None
    lora_override: LoraOverride | None = None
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
    selection_rule: Literal["worker_score"] | None = None
    gate: Gate = Gate()
    stop_on_accept: bool = False

    def requests(self):
        return [
            dict(
                recipe_key=self.recipe_key,
                dataset_path=self.dataset_path,
                budget_usd=self.budget_usd,
                **item.model_dump(exclude_none=True),
            )
            for item in self.candidates
        ]


def _cohort_fingerprint(report, run, raw=None):
    """Scientific identity of a run: metric, eval IDs, data, base, template, decoding, worker, grader."""
    manifest = (run.config.get("manifest") if run else None) or (raw or {}).get("manifest") or {}
    settings = manifest.get("settings") or {}
    # Model identity is intentionally excluded: ranking different models on one
    # evaluation cohort is the point. Template/decoding/worker/grader must match.
    return (
        report.metric,
        tuple(sorted(report.by_id)),
        (run.config.get("data_sha256") if run else None) or (raw or {}).get("data_sha256"),
        settings.get("template"),
        settings.get("limit"),
        manifest.get("worker_sha256"),
        (raw or {}).get("grader_sha256"),
    )


def compare(svc, identifiers, gate=None):
    gate = gate or Gate()
    results = []
    cohort = None
    for identifier in identifiers:
        report = svc.load_report(identifier)
        run = svc.store.get(identifier) if not Path(identifier).is_file() else None
        raw = None if run else json.loads(Path(identifier).read_text())
        fingerprint = _cohort_fingerprint(report, run, raw)
        if cohort is not None and cohort != fingerprint:
            raise ValueError(
                "Comparison requires the same metric, dataset, held-out IDs, "
                "template, decoding, worker and grader"
            )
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
    for candidate in spec.candidates:
        if candidate.preset_id:
            recipe, preset = svc.registry.find_preset(candidate.preset_id)
            if (preset.kind != "adapter" or recipe.key != spec.recipe_key
                    or (preset.model_id and preset.model_id != candidate.model_id)):
                raise ValueError("Candidate preset must match its recipe and model")
    plans = [svc.plan_job(**request) for request in requests]
    if len({(p.metric, p.data_sha256) for p in plans}) != 1:
        raise ValueError("Use one common dataset and metric across candidates")
    if spec.selection_rule == "worker_score":
        if len(plans) < 2:
            raise ValueError("Selection requires at least two candidates")
        cohort = {
            (p.model_repo, p.manifest["revision"], p.manifest["settings"]["template"],
             p.manifest["settings"]["limit"], p.manifest["eval_ids_sha256"])
            for p in plans
        }
        if len(cohort) != 1:
            raise ValueError("Selection candidates must use the same model, revision, template and evaluation rows")
    if any(p.quote.unit_cost_usd is None for p in plans):
        raise ValueError("Unknown hardware rate")
    total = sum(Decimal(str(p.quote.unit_cost_usd)) * p.minutes for p in plans)
    experiment = spec.model_dump()
    if experiment["selection_rule"] is None:
        del experiment["selection_rule"]
    for candidate in experiment["candidates"]:
        for key in ("preset_id", "template_override", "lora_override"):
            if candidate[key] is None:
                del candidate[key]
    manifest = dict(experiment=experiment, plans=[p.manifest for p in plans])
    key = digest(canonical(manifest).encode())
    result = dict(
        approval=key,
        maximum_usd=str(total),
        within_budget=total <= Decimal(str(spec.budget_usd)),
        live=all(p.quote.live for p in plans),
        **manifest,
    )
    warnings = list(dict.fromkeys(warning for plan in plans for warning in plan.warnings))
    if warnings:
        result["warnings"] = warnings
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
        accepted = [r for r in result["ranking"] if r["decision"] == "passed"]
        result["selected"] = accepted[0]["run"] if accepted else None
        if accepted and spec.stop_on_accept:
            break
    if spec.selection_rule == "worker_score" and len(completed) == len(plans):
        winner = result["ranking"][0]
        result["selection"] = {
            "run": winner["run"],
            "score": winner["score"],
            "metric": plans[0].metric,
            "selection_ids_sha256": plans[0].manifest["eval_ids_sha256"],
            "rule": "highest worker score; ties use lower estimated cost, then candidate order",
            "warning": "Selection only, not a locked test or a pilot pass; worker grading may differ from task grading.",
        }
        (directory / "selection.json").write_text(json.dumps(result["selection"], indent=2))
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
                        template_override=original["settings"].get("template_override"),
                        lora_override=original["settings"].get("lora_override"),
                        seed=original["settings"].get("seed", 42),
                        trackio_project=original["settings"].get("trackio_project"),
                        epochs=epochs if epochs is not None else original["epochs"])
    if plan.data_sha256 != original["data_sha256"] and dataset is None:
        raise ValueError("Dataset changed. Supply the original dataset explicitly or fork with --dataset.")
    changed = sorted(k for k in plan.manifest if original.get(k) != plan.manifest[k])
    return dict(parent=run.run_id, changed_fields=changed, plan=plan.model_dump())
