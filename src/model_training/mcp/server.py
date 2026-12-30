"""Stdio Model Context Protocol (MCP) server wrapping TrainingService."""

from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from model_training.guided import evidence, replay
from model_training.core.models import BackendKind, MethodKind, MetricKind
from model_training.service import TrainingService, get_service


def create_mcp_server(service: TrainingService | None = None) -> FastMCP:
    svc = service or get_service()
    mcp = FastMCP(
        name="model-training",
        instructions=(
            "Programmatic open-source model training on Hugging Face Jobs. "
            "Always run auth_status, validate_dataset, and plan_job before calling submit_job with paid=True. "
            "Never echo or log HF_TOKEN. Pass a stable idempotency_key when submitting paid jobs."
        ),
    )

    @mcp.tool()
    def auth_status() -> dict[str, Any]:
        """Check Hugging Face token authentication, Jobs API availability, and gated-model access."""
        return svc.auth_status().model_dump(mode="json")

    @mcp.tool()
    def list_recipes(
        trainable_only: bool = False,
        model: str | None = None,
        workflow: str | None = None,
        size: str | None = None,
        task: str | None = None,
        capability: str | None = None,
    ) -> list[dict[str, Any]]:
        """List recipes and matching presets; size matches explicitly declared tiers.

        task/capability filter the shared FineTune v1.3 catalog.
        """
        if task or capability:
            payload = svc.finetune_catalog()
            tasks = []
            for item in payload["tasks"]:
                if task and item["key"] != task:
                    continue
                offers = [
                    o for o in item["offers"]
                    if not capability or o["capability"] == capability
                ]
                if offers:
                    tasks.append({**item, "offers": offers})
            return tasks
        from model_training.guided import filtered_recipes
        return [r.model_dump(mode="json") for r in filtered_recipes(
            svc, trainable_only=trainable_only, model=model, workflow=workflow, size=size
        )]

    @mcp.tool()
    def validate_dataset(
        recipe: str,
        dataset_path: str | None = None,
        method: MethodKind = "lora",
        metric: MetricKind | None = None,
    ) -> dict[str, Any]:
        """Validate a JSONL/CSV dataset against schema, split, duplicate, reference, and secret rules."""
        return svc.validate_dataset(
            recipe,
            dataset_path=dataset_path,
            method=method,
            metric=metric,
        ).model_dump(mode="json")

    @mcp.tool()
    def catalog():
        """Discover models, tasks, strategies and supported combinations."""
        return svc.capabilities()

    @mcp.tool()
    def finetune_catalog() -> dict[str, Any]:
        """Read-only seven-task catalog with model capabilities and evaluation-only routes."""
        return svc.finetune_catalog()

    @mcp.tool()
    def evaluate_external(task: str, model: str) -> dict[str, Any]:
        """Describe an evaluation-only model pack. Never submits paid compute."""
        from model_training.cli.finetune.catalog import EXTERNAL_OFFERS, task_for

        spec = task_for(task)
        if model not in EXTERNAL_OFFERS or task not in ("sdk", "lecture-advisor"):
            raise ValueError("Unknown evaluation-only task/model.")
        info = EXTERNAL_OFFERS[model]
        return {
            "task": spec.key,
            "model": model,
            "capability": "evaluate",
            "repo": info["repo"],
            "license": info["license"],
            "reason": info["reason"],
            "pack": f"/api/v1/guided/{model}/{spec.recipe}/pack",
        }

    @mcp.tool()
    def plan_job(
        trackio_project: str | None = None,
        sha: str | None = None,
        slug: str | None = None,
        recipe: str | None = None,
        preset_id: str | None = None,
        model_id: str | None = None,
        template_override: str | None = None,
        lora_override: dict[str, Any] | None = None,
        seed: int = 42,
        dataset_path: str | None = None,
        method: MethodKind | None = None,
        backend: BackendKind | None = None,
        metric: MetricKind | None = None,
        flavor: str | None = None,
        epochs: int | None = None,
        minutes: int | None = None,
        budget_usd: float | None = None,
        through: int | None = None,
    ) -> dict[str, Any]:
        """Preview a job. lora_override has integer r, alpha and a target_modules string list."""
        return svc.plan_job(
            seed=seed, model_id=model_id, trackio_project=trackio_project, sha=sha, slug=slug,
            template_override=template_override, lora_override=lora_override,
            recipe_key=recipe,
            preset_id=preset_id,
            dataset_path=dataset_path,
            method=method,
            backend=backend,
            metric=metric,
            flavor=flavor,
            epochs=epochs,
            minutes=minutes,
            budget_usd=budget_usd,
            through=through,
        ).model_dump(mode="json")

    @mcp.tool()
    def submit_job(
        paid: bool,
        idempotency_key: str,
        plan_id: str,
        recipe: str | None = None,
        preset_id: str | None = None,
        model_id: str | None = None,
        template_override: str | None = None,
        lora_override: dict[str, Any] | None = None,
        seed: int = 42,
        dataset_path: str | None = None,
        method: MethodKind | None = None,
        backend: BackendKind | None = None,
        metric: MetricKind | None = None,
        flavor: str | None = None,
        epochs: int | None = None,
        minutes: int | None = None,
        budget_usd: float | None = None,
        through: int | None = None,
        trackio_project: str | None = None,
        sha: str | None = None,
        slug: str | None = None,
    ) -> dict[str, Any]:
        """Submit an approved paid job; reuse the plan's template_override and lora_override."""
        return svc.submit_job(
            seed=seed, model_id=model_id, plan_id=plan_id,
            template_override=template_override, lora_override=lora_override,
            recipe_key=recipe,
            preset_id=preset_id,
            dataset_path=dataset_path,
            method=method,
            backend=backend,
            metric=metric,
            flavor=flavor,
            epochs=epochs,
            minutes=minutes,
            budget_usd=budget_usd,
            through=through,
            paid=paid,
            idempotency_key=idempotency_key,
            trackio_project=trackio_project, sha=sha, slug=slug,
        ).model_dump(mode="json")

    @mcp.tool()
    def compare_experiments(run_ids: list[str]):
        """Rank exported runs on common held-out data."""
        from model_training.experiments import compare
        return compare(svc, run_ids)

    @mcp.tool()
    def plan_experiment(spec: dict[str, Any]):
        """Preview a bounded sequential experiment without submitting any jobs."""
        from model_training.experiments import Experiment, sweep
        return sweep(svc, Experiment.model_validate(spec))

    @mcp.tool()
    def list_jobs(
        sync: bool = False,
        status: str | None = None,
        recipe: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """List local and optionally synced remote Hugging Face training runs."""
        return [
            r.model_dump(mode="json")
            for r in svc.list_runs(sync=sync, status=status, recipe=recipe, limit=limit)
        ]

    @mcp.tool()
    def job_status(run_id: str, refresh: bool = True) -> dict[str, Any]:
        """Inspect live stage, URLs, and artifact paths for a training run."""
        return svc.get_run(run_id, refresh=refresh).model_dump(mode="json")

    @mcp.tool()
    def job_logs(run_id: str, tail: int = 100) -> dict[str, Any]:
        """Fetch redacted log lines from a Hugging Face training job."""
        return {"run_id": run_id, "lines": svc.get_logs(run_id, tail=tail)}

    @mcp.tool()
    def cancel_job(run_id: str) -> dict[str, Any]:
        """Request cancellation and return the latest provider status."""
        return svc.cancel_run(run_id).model_dump(mode="json")

    @mcp.tool()
    def export_job(run_id: str) -> dict[str, Any]:
        """Download and SHA-verify adapter weights and report.json for a COMPLETED run."""
        return svc.export_run(run_id).model_dump(mode="json")

    @mcp.tool()
    def replay_demo() -> dict[str, Any]:
        """Recompute the recorded Qwen pilot from bundled flags without submitting a job."""
        return replay(svc.registry)

    @mcp.tool()
    def job_evidence(run_id: str) -> dict[str, Any]:
        """Check an exported adapter and return paired flags, hashes, revisions and private Hub links."""
        return evidence(svc, run_id)

    @mcp.tool()
    def score_predictions(
        recipe: str,
        predictions_path: str,
        baseline_path: str | None = None,
        dataset_path: str | None = None,
        metric: MetricKind | None = None,
    ) -> dict[str, Any]:
        """Run offline paired bootstrap evaluation against a recipe's reference grader."""
        return svc.score_predictions(
            recipe,
            predictions_path,
            baseline_path=baseline_path,
            dataset_path=dataset_path,
            metric=metric,
        )

    @mcp.tool()
    def task_select_baseline(pack: str, manifest_sha256: str, predictions: str) -> dict[str, Any]:
        """Rank supplied selection predictions only; their provenance is unverified."""
        from model_training.eval.task_commands import select_baseline
        return select_baseline(pack, manifest_sha256, predictions)

    @mcp.tool()
    def task_locked_score(
        pack: str, manifest_sha256: str, baseline: str, candidate: str,
        baseline_selection: str | None = None,
    ) -> dict[str, Any]:
        """Score locked predictions and apply the pilot pass rule when selection is supplied."""
        from model_training.eval.task_commands import score_locked
        return score_locked(pack, manifest_sha256, baseline, candidate, baseline_selection)

    @mcp.tool()
    def heldout_select_baseline(
        manifest: str,
        test: str,
        train: str,
        test_groups: str,
        train_groups: str,
        predictions: str,
    ) -> dict[str, Any]:
        """Rank supplied selection predictions; their provenance is unverified."""
        from model_training.eval.portfolio import prepare
        from model_training.eval.portfolio_commands import select
        prepared = prepare(manifest, test, train, test_groups, train_groups)
        return select(prepared, predictions)

    @mcp.tool()
    def heldout_score(
        manifest: str,
        test: str,
        train: str,
        test_groups: str,
        train_groups: str,
        baseline: str,
        candidate: str,
        adapter: str | None = None,
        baseline_selection: str | None = None,
    ) -> dict[str, Any]:
        """Score local prediction files using the same frozen held-out evaluator as the CLI."""
        from pathlib import Path
        from model_training.eval.portfolio import adapter_config, prepare, score_files
        prepared = prepare(*(Path(p) for p in (manifest, test, train, test_groups, train_groups)))
        if adapter:
            adapter_config(prepared, Path(adapter))
        if baseline_selection is not None:
            from model_training.eval.portfolio_commands import score
            return score(prepared, baseline, candidate, baseline_selection)
        return score_files(prepared, Path(baseline), Path(candidate))

    @mcp.tool()
    def heldout_run(
        manifest: str,
        test: str,
        train: str,
        test_groups: str,
        train_groups: str,
        adapter: str,
        python: str | None = None,
        baseline_selection: str | None = None,
    ) -> dict[str, Any]:
        """Run offline adapter inference; an optional selection report remains unverified."""
        from pathlib import Path
        from model_training.eval.portfolio import generate, prepare
        prepared = prepare(manifest, test, train, test_groups, train_groups)
        interpreter = Path(python) if python else None
        if baseline_selection is not None:
            from model_training.eval.portfolio_commands import run
            return run(prepared, adapter, interpreter, baseline_selection)
        return generate(prepared, adapter, python=interpreter)

    @mcp.tool()
    def run_smoke(output_dir: str | None = None) -> dict[str, Any]:
        """Run the free offline CPU miniature Qwen3 LoRA smoke test."""
        return svc.run_smoke(output_dir)

    return mcp


def run_mcp_server(service: TrainingService | None = None) -> None:
    mcp = create_mcp_server(service)
    mcp.run(transport="stdio")
