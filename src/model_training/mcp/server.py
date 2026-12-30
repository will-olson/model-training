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
    def list_recipes(trainable_only: bool = False) -> list[dict[str, Any]]:
        """List all pre-built open-source model recipes and job presets."""
        return [r.model_dump(mode="json") for r in svc.list_recipes(trainable_only=trainable_only)]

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
    def plan_job(
        trackio_project: str | None = None,
        recipe: str | None = None,
        preset_id: str | None = None,
        model_id: str | None = None,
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
        """Preview a training job plan and live USD cost quote without spending compute."""
        return svc.plan_job(
            seed=seed, model_id=model_id, trackio_project=trackio_project,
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
    ) -> dict[str, Any]:
        """Submit a paid Hugging Face training job. Requires paid=True and a unique idempotency_key."""
        return svc.submit_job(
            seed=seed, model_id=model_id, plan_id=plan_id,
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
            trackio_project=trackio_project,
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
    def run_smoke(output_dir: str | None = None) -> dict[str, Any]:
        """Run the free offline CPU miniature Qwen3 LoRA smoke test."""
        return svc.run_smoke(output_dir)

    return mcp


def run_mcp_server(service: TrainingService | None = None) -> None:
    mcp = create_mcp_server(service)
    mcp.run(transport="stdio")
