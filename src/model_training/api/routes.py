"""REST and Server-Sent Events (SSE) routes backed directly by TrainingService."""

from __future__ import annotations

import csv
import io
import json
from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse, Response
from model_training import guided
from pydantic import BaseModel, Field

from model_training.core.config import RESOURCE_ROOT
from model_training.core.models import (
    BackendKind,
    MethodKind,
    MetricKind,
    PairedReport,
    PersistMode,
)
from model_training.service import TrainingService


class SetTokenRequest(BaseModel):
    token: str = Field(..., min_length=1)
    persist: PersistMode = "memory"
    verify: bool = True


class ValidateDataRequest(BaseModel):
    recipe: str
    method: MethodKind = "lora"
    metric: MetricKind | None = None
    content: str | None = None
    filename: str | None = None


class PlanJobRequest(BaseModel):
    seed: int = Field(default=42, ge=0, le=2147483647)
    recipe: str | None = None
    preset_id: str | None = None
    method: MethodKind | None = None
    backend: BackendKind | None = None
    metric: MetricKind | None = None
    flavor: str | None = None
    epochs: int | None = Field(default=None, ge=1, le=5)
    minutes: int | None = Field(default=None, ge=5, le=720)
    budget_usd: float | None = Field(default=None, gt=0)
    through: int | None = Field(default=None, ge=0, le=7)
    custom_content: str | None = None
    custom_filename: str | None = None
    model_id: str | None = None
    trackio_project: str | None = None
    slug: str | None = None
    sha: str | None = None
    init_adapter: str | None = None


class RunJobRequest(PlanJobRequest):
    paid: bool = False
    idempotency_key: str | None = None
    plan_id: str | None = None


class CompareRequest(BaseModel):
    target: str
    prompt: str = Field(..., min_length=1)


class StanfordSearchRequest(BaseModel):
    query: str = Field(..., min_length=1)


class StanfordReviewRequest(BaseModel):
    card_id: str
    decision: Literal["approve", "edit", "reject"]
    card: dict[str, Any] = Field(default_factory=dict)


class StanfordCompareRequest(BaseModel):
    prompt: str = Field(..., min_length=1)
    run_id: str | None = None


def _parse_inline_dataset(content: str, filename: str | None = None) -> list[dict[str, Any]]:
    if len(content.encode("utf-8")) > 5_000_000:
        raise ValueError("Uploaded dataset exceeds 5 MB localhost UI preview limit.")
    is_csv = bool(filename and filename.lower().endswith(".csv"))
    if is_csv:
        reader = csv.DictReader(io.StringIO(content))
        return [{k: v for k, v in row.items() if v is not None and v != ""} for row in reader]
    return [json.loads(line) for line in content.splitlines() if line.strip()]


def build_router(svc: TrainingService) -> APIRouter:
    router = APIRouter()

    @router.get("/guided")
    def guided_menu(collection: Literal["general", "stanford"] = "general"):
        return guided.menu(svc, collection=collection)

    @router.get("/guided/{model}/{task}/pack")
    def download_pack(model: str, task: str):
        try:
            payload = guided.training_pack(svc.registry, model, task)
        except (KeyError, ValueError) as exc:
            raise HTTPException(404, str(exc)) from exc
        return Response(payload, media_type="application/zip",
                        headers={"Content-Disposition": f'attachment; filename="{model}-{task}.zip"'})

    @router.post("/guided/{model}/{task}/score")
    def external_score(model: str, task: str, body: guided.Predictions):
        try:
            return guided.score_external(svc.registry, model, task, body)
        except (KeyError, ValueError) as exc:
            raise HTTPException(400, str(exc)) from exc

    @router.get("/jobs/{run_id}/evidence")
    def evidence(run_id: str):
        try:
            return guided.evidence(svc, run_id)
        except (KeyError, ValueError, FileNotFoundError) as exc:
            raise HTTPException(400, str(exc)) from exc

    @router.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    # ── Auth ──────────────────────────────────────────────────────────────

    @router.get("/auth/status")
    def auth_status(compact: bool = False):
        return svc.auth_status(compact=compact).model_dump(mode="json")

    @router.post("/auth/token")
    def auth_set_token(body: SetTokenRequest, compact: bool = False):
        try:
            status = svc.auth_set(body.token, persist=body.persist, verify=body.verify, compact=compact)
            return status.model_dump(mode="json")
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.delete("/auth/token")
    def auth_clear_token():
        return svc.auth_clear().model_dump(mode="json")

    # ── Recipes & Data ────────────────────────────────────────────────────

    @router.get("/catalog")
    def catalog():
        return svc.capabilities()

    @router.get("/finetune/catalog")
    def finetune_catalog():
        """Shared task/model/capability contract for all experiences."""
        return svc.finetune_catalog()

    @router.get("/finetune/evaluate/{task}/{model}")
    def finetune_evaluate(task: str, model: str):
        """Describe an evaluation-only external/frontier model path."""
        from model_training.cli.finetune.catalog import EXTERNAL_OFFERS, task_for

        try:
            spec = task_for(task)
        except ValueError as exc:
            raise HTTPException(404, str(exc)) from exc
        if model not in EXTERNAL_OFFERS or task not in ("sdk", "lecture-advisor"):
            raise HTTPException(404, "Unknown evaluation-only task/model.")
        info = EXTERNAL_OFFERS[model]
        return {
            "task": spec.key,
            "model": model,
            "capability": "evaluate",
            "repo": info["repo"],
            "license": info["license"],
            "reason": info["reason"],
            "pack": f"/api/v1/guided/{model}/{spec.recipe}/pack",
            "instructions": "Download the pack, run the external model, then import predictions.json.",
        }

    @router.get("/recipes")
    def list_recipes(trainable_only: bool = False):
        return [r.model_dump(mode="json") for r in svc.list_recipes(trainable_only=trainable_only)]

    @router.get("/recipes/{key}")
    def get_recipe(key: str):
        try:
            return svc.get_recipe(key).model_dump(mode="json")
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.get("/recipes/{key}/samples")
    def get_recipe_samples(key: str, limit: int = 50):
        try:
            rows = svc.get_recipe_samples(key, limit=min(limit, 200))
            return {"recipe": key, "rows": rows}
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.post("/data/validate")
    def validate_data(body: ValidateDataRequest):
        rows_override = None
        if body.content is not None:
            try:
                rows_override = _parse_inline_dataset(body.content, body.filename)
            except Exception as exc:
                return {
                    "valid": False,
                    "recipe": body.recipe,
                    "metric": body.metric or "exact",
                    "method": body.method,
                    "dataset": body.filename or "<uploaded>",
                    "total_rows": 0,
                    "train_rows": 0,
                    "eval_rows": 0,
                    "errors": [f"Failed to parse dataset file: {exc}"],
                }
        try:
            res = svc.validate_dataset(
                body.recipe,
                metric=body.metric,
                method=body.method,
                rows_override=rows_override,
            )
            return res.model_dump(mode="json")
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    # ── Jobs ──────────────────────────────────────────────────────────────

    @router.post("/jobs/plan")
    def plan_job(body: PlanJobRequest):
        rows_override = None
        if body.custom_content is not None:
            try:
                rows_override = _parse_inline_dataset(body.custom_content, body.custom_filename)
            except Exception as exc:
                raise HTTPException(status_code=400, detail=f"Invalid custom dataset: {exc}") from exc
        try:
            plan = svc.plan_job(
                seed=body.seed, model_id=body.model_id, trackio_project=body.trackio_project, slug=body.slug, sha=body.sha,
                recipe_key=body.recipe,
                preset_id=body.preset_id,
                method=body.method,
                backend=body.backend,
                metric=body.metric,
                flavor=body.flavor,
                epochs=body.epochs,
                minutes=body.minutes,
                budget_usd=body.budget_usd,
                through=body.through,
                rows_override=rows_override,
            )
            if body.init_adapter:
                from model_training.cli.finetune.warmstart import resolve_init_adapter

                plan = resolve_init_adapter(svc, plan, body.init_adapter)
            return plan.model_dump(mode="json")
        except (KeyError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/jobs/run")
    def run_job(body: RunJobRequest):
        rows_override = None
        if body.custom_content is not None:
            try:
                rows_override = _parse_inline_dataset(body.custom_content, body.custom_filename)
            except Exception as exc:
                raise HTTPException(status_code=400, detail=f"Invalid custom dataset: {exc}") from exc
        try:
            rec = svc.submit_job(
                seed=body.seed, model_id=body.model_id, plan_id=body.plan_id,
                recipe_key=body.recipe,
                preset_id=body.preset_id,
                method=body.method,
                backend=body.backend,
                metric=body.metric,
                flavor=body.flavor,
                epochs=body.epochs,
                minutes=body.minutes,
                budget_usd=body.budget_usd,
                through=body.through,
                paid=body.paid,
                idempotency_key=body.idempotency_key,
                trackio_project=body.trackio_project,
                slug=body.slug,
                sha=body.sha,
                rows_override=rows_override,
                init_adapter=body.init_adapter,
            )
            return rec.model_dump(mode="json")
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except (KeyError, ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/jobs")
    def list_jobs(
        sync: bool = False,
        status: str | None = None,
        recipe: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ):
        page = max(1, min(limit, 500))
        runs = svc.list_runs(
            sync=sync, status=status, recipe=recipe, limit=page, offset=max(0, offset)
        )
        from model_training.experiments import Gate
        results = []
        for run in runs:
            item = run.model_dump(mode="json")
            if run.report_path:
                try:
                    report = svc.load_report(run.run_id)
                    item["evaluation"] = dict(score=report.candidate, gain=report.gain, n=report.n,
                                              decision=Gate().assess(report))
                except (OSError, ValueError, ZeroDivisionError):
                    item["evaluation"] = None
            results.append(item)
        return results

    @router.get("/jobs/{run_id}")
    def get_job(run_id: str, refresh: bool = True):
        try:
            return svc.get_run(run_id, refresh=refresh).model_dump(mode="json")
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/jobs/{run_id}/logs")
    def get_job_logs(run_id: str, tail: int | None = 200):
        try:
            lines = svc.get_logs(run_id, tail=tail)
            return {"run_id": run_id, "lines": lines}
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=401, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/jobs/{run_id}/logs/stream")
    def stream_job_logs(run_id: str):
        def event_gen():
            try:
                for line in svc.stream_logs(run_id):
                    yield f"data: {json.dumps({'line': line})}\n\n"
                rec = svc.get_run(run_id, refresh=True)
                yield f"event: done\ndata: {json.dumps({'stage': rec.stage})}\n\n"
            except Exception as exc:
                yield f"event: error\ndata: {json.dumps({'error': str(exc)})}\n\n"

        return StreamingResponse(event_gen(), media_type="text/event-stream")

    @router.post("/jobs/{run_id}/cancel")
    def cancel_job(run_id: str):
        try:
            return svc.cancel_run(run_id).model_dump(mode="json")
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=401, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/jobs/{run_id}/export")
    def export_job(run_id: str):
        try:
            return svc.export_run(run_id).model_dump(mode="json")
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=401, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/jobs/{run_id}/report")
    def get_job_report(run_id: str):
        try:
            return svc.load_report(run_id).model_dump(mode="json")
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    # ── Eval & Smoke ──────────────────────────────────────────────────────

    @router.get("/eval/example-report")
    def example_report():
        sample = RESOURCE_ROOT / "examples" / "report.json"
        if not sample.is_file():
            raise HTTPException(status_code=404, detail="Sample report.json not found.")
        return svc.load_report(sample).model_dump(mode="json")

    @router.post("/eval/parse-report")
    def parse_report(report: PairedReport):
        return report.model_dump(mode="json")

    @router.post("/eval/compare")
    def compare_adapter(body: CompareRequest):
        try:
            return svc.compare_adapter(body.target, body.prompt)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/smoke")
    def trigger_smoke():
        try:
            return svc.run_smoke()
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @router.get("/stanford/status")
    def stanford_status():
        from model_training.stanford.workspace import status
        return status()

    @router.post("/stanford/search")
    def stanford_search(body: StanfordSearchRequest):
        from model_training.stanford.workspace import search
        try:
            return search(body.query)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/stanford/review")
    def stanford_review_list():
        from model_training.stanford.workspace import review_list
        try:
            return review_list()
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.post("/stanford/review")
    def stanford_review_save(body: StanfordReviewRequest):
        from model_training.stanford.workspace import apply_review
        try:
            return apply_review(body.card_id, body.decision, body.card)
        except (ValueError, FileNotFoundError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/stanford/compare")
    def stanford_compare(body: StanfordCompareRequest):
        if not body.run_id:
            raise HTTPException(status_code=400, detail="Export a finished Stanford adapter before comparing.")
        try:
            return svc.compare_adapter(body.run_id, body.prompt)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    return router
