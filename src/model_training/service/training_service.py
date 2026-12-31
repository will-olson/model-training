"""Unified TrainingService orchestrating auth, recipes, validation, quotes, jobs, logs, and eval."""

from __future__ import annotations

import json
import re
import secrets
import time
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterator

from pydantic import ValidationError

from model_training import catalog, guided
from model_training.backends.base import ComputeProvider
from model_training.backends.course import (
    _build_standalone_course_controller,
    build_course_plan,
    resolve_course_revision,
    submit_course_pipeline,
)
from model_training.backends.hf_jobs import TERMINAL_STAGES, HFJobsProvider
from model_training.backends.local_smoke import run_local_compare, run_local_smoke
from model_training.backends.workers.bundler import bundle_worker
from model_training.core.auth import AuthManager
from model_training.core.models import (
    AuthStatus,
    BackendKind,
    JobPlan,
    MethodKind,
    MetricKind,
    PairedReport,
    PersistMode,
    RecipeSpec,
    RunRecord,
    ValidationResult,
)
from model_training.eval import (
    canonical,
    digest,
    evaluate,
    load_rows,
    paired,
    validate_rows,
)
from model_training.planning import course_quote, seal
from model_training.recipes import RecipeRegistry
from model_training.state import RunStore


class TrainingService:
    """Single source of truth behind the localhost UI, CLI, and MCP server."""

    def __init__(
        self,
        *,
        registry: RecipeRegistry | None = None,
        auth: AuthManager | None = None,
        store: RunStore | None = None,
        provider: ComputeProvider | None = None,
    ) -> None:
        self.registry = registry or RecipeRegistry()
        self.auth = auth or AuthManager()
        self.store = store or RunStore()
        self.provider = provider or HFJobsProvider(self.store)

    # ── Authentication ────────────────────────────────────────────────────

    def auth_status(self, *, compact: bool = False) -> AuthStatus:
        return self.auth.check_status(recipes=[] if compact else self.registry.list())

    def auth_set(
        self,
        token: str,
        *,
        persist: PersistMode = "env",
        verify: bool = True,
        compact: bool = False,
    ) -> AuthStatus:
        return self.auth.set_token(
            token,
            persist=persist,
            verify=verify,
            recipes=[] if compact else self.registry.list(),
        )

    def auth_clear(self) -> AuthStatus:
        self.auth.clear_token()
        return self.auth.check_status(recipes=self.registry.list())

    # ── Recipes & Data ────────────────────────────────────────────────────

    def list_recipes(self, *, trainable_only: bool = False) -> list[RecipeSpec]:
        return self.registry.list(trainable_only=trainable_only)

    def get_recipe(self, key: str) -> RecipeSpec:
        return self.registry.get(key)

    def get_recipe_samples(self, key: str, *, limit: int = 50) -> list[dict[str, Any]]:
        return self.registry.load_sample_rows(key, limit=limit)

    def validate_dataset(
        self,
        recipe_key: str,
        *,
        dataset_path: str | Path | None = None,
        metric: MetricKind | None = None,
        method: MethodKind = "lora",
        rows_override: list[dict[str, Any]] | None = None,
        allow_rehearsal: bool = False,
    ) -> ValidationResult:
        spec = self.registry.get(recipe_key)
        effective_metric: MetricKind = metric or spec.metric
        resolved_path = (
            "<uploaded>"
            if rows_override is not None
            else str(self.registry.dataset_path(recipe_key, method=method, explicit=dataset_path))
        )
        try:
            if rows_override is not None:
                rows = validate_rows(rows_override, effective_metric, method=method, allow_rehearsal=allow_rehearsal)
            else:
                rows = load_rows(resolved_path, effective_metric, method=method)
            if spec.mode == "trainable" and any("image" in row for row in rows):
                raise ValueError("Text training accepts text-only rows.")
        except Exception as exc:
            return ValidationResult(
                valid=False,
                recipe=recipe_key,
                metric=effective_metric,
                method=method,
                dataset=resolved_path,
                errors=[str(exc)],
            )

        import hashlib

        fingerprint = hashlib.sha256()
        for row in rows:
            fingerprint.update((canonical(row) + "\n").encode())
        train_n = sum(1 for r in rows if r["split"] == "train")
        eval_n = sum(1 for r in rows if r["split"] == "eval")
        return ValidationResult(
            valid=True,
            recipe=recipe_key,
            metric=effective_metric,
            method=method,
            dataset=resolved_path,
            total_rows=len(rows),
            train_rows=train_n,
            eval_rows=eval_n,
            data_sha256=fingerprint.hexdigest(),
            eval_ids_sha256=digest(canonical(sorted(r["id"] for r in rows if r["split"] == "eval")).encode()),
        )

    # ── Job Planning & Submission ─────────────────────────────────────────

    def _resolve_job_params(
        self,
        *,
        recipe_key: str | None = None,
        preset_id: str | None = None,
        dataset_path: str | Path | None = None,
        metric: MetricKind | None = None,
        method: MethodKind | None = None,
        backend: BackendKind | None = None,
        flavor: str | None = None,
        epochs: int | None = None,
        minutes: int | None = None,
        budget_usd: float | None = None,
        through: int | None = None,
    ) -> dict[str, Any]:
        preset = None
        if preset_id:
            spec, preset = self.registry.find_preset(preset_id)
            if recipe_key and recipe_key != spec.key:
                raise ValueError(f"Preset '{preset_id}' belongs to recipe '{spec.key}', not '{recipe_key}'.")
        elif recipe_key:
            spec = self.registry.get(recipe_key)
            compatible = [
                p
                for p in spec.presets
                if p.kind == "adapter" and p.method == (method or "lora") and p.backend == (backend or "peft")
            ]
            if len(compatible) == 1:
                preset = compatible[0]
        else:
            raise ValueError("Specify either --recipe or --preset.")

        kind = preset.kind if preset else "adapter"
        eff_method: MethodKind = method or (preset.method if preset else "lora")
        eff_backend: BackendKind = backend or (preset.backend if preset else "peft")
        eff_metric: MetricKind = metric or spec.metric
        eff_flavor = flavor or (preset.flavor if preset else spec.default_flavor)
        eff_epochs = epochs if epochs is not None else (preset.epochs if preset else 2)
        eff_minutes = minutes if minutes is not None else (preset.minutes if preset else 45)
        eff_budget = budget_usd if budget_usd is not None else (preset.budget_usd if preset else 5.0)
        eff_through = through if through is not None else (preset.through if preset else None)
        explicit_dataset = dataset_path or (
            preset.dataset if (preset and preset.method == eff_method and preset.dataset) else None
        )
        return {
            "spec": spec,
            "preset": preset,
            "preset_id": preset.id if preset else None,
            "kind": kind,
            "method": eff_method,
            "backend": eff_backend,
            "metric": eff_metric,
            "flavor": eff_flavor,
            "epochs": eff_epochs,
            "minutes": eff_minutes,
            "budget_usd": eff_budget,
            "through": eff_through,
            "dataset_explicit": explicit_dataset,
        }

    def capabilities(self):
        return {
            "models": [m.model_dump() for m in catalog.profiles(self.registry).values()],
            "strategies": catalog.STRATEGIES,
            "external": guided.external_models(self.registry),
            "backends": catalog.BACKENDS,
            "tasks": [s.key for s in self.registry.list(trainable_only=True)],
        }

    def finetune_catalog(self) -> dict[str, Any]:
        """Shared task/model/capability contract for CLI, UI, API and MCP."""
        from model_training.cli.finetune.catalog import TASKS, offers_for

        tasks = []
        for task in TASKS:
            offers = []
            for offer in offers_for(self, task):
                offers.append({
                    "model": offer.model,
                    "tier": offer.tier,
                    "preset": offer.preset or None,
                    "capability": offer.capability,
                    "lab": offer.lab,
                    "hardware": offer.hardware,
                    "minutes": offer.minutes,
                    "budget": offer.budget,
                    "available": offer.available,
                    "reason": offer.reason,
                })
            tasks.append({
                "key": task.key,
                "title": task.title,
                "recipe": task.recipe,
                "metric": task.metric,
                "collection": task.collection,
                "evaluator": task.evaluator,
                "license": task.license,
                "note": task.note,
                "offers": offers,
            })
        return {"version": "1.3.1", "tasks": tasks}

    def plan_job(
        self,
        *,
        recipe_key: str | None = None,
        preset_id: str | None = None,
        dataset_path: str | Path | None = None,
        metric: MetricKind | None = None,
        method: MethodKind | None = None,
        backend: BackendKind | None = None,
        flavor: str | None = None,
        epochs: int | None = None,
        minutes: int | None = None,
        budget_usd: float | None = None,
        through: int | None = None,
        rows_override: list[dict[str, Any]] | None = None,
        model_id: str | None = None,
        template_override: str | None = None,
        lora_override: dict[str, Any] | None = None,
        seed: int = 42,
        lecture_mix: str | None = None,
        trackio_project: str | None = None,
        sha: str | None = None,
        slug: str | None = None,
    ) -> JobPlan:
        params = self._resolve_job_params(
            recipe_key=recipe_key,
            preset_id=preset_id,
            dataset_path=dataset_path,
            metric=metric,
            method=method,
            backend=backend,
            flavor=flavor,
            epochs=epochs,
            minutes=minutes,
            budget_usd=budget_usd,
            through=through,
        )
        spec: RecipeSpec = params["spec"]
        if spec.mode != "trainable":
            raise ValueError(
                f"Recipe '{spec.key}' is evaluation-only. Use `uv run train eval score {spec.key} <predictions.json>`."
            )

        token, _ = self.auth.resolve_token()
        api = self.auth.get_api(token) if token else None
        warnings: list[str] = []

        owner = api.whoami()["name"] if api else None
        if lecture_mix is not None and (
            spec.key != "lecture-advisor" or not params["preset"] or params["preset"].tier != "pilot"
            or params["backend"] != "peft" or params["method"] != "lora" or params["metric"] != "grounded"
            or dataset_path is not None or rows_override is not None or template_override is not None
            or (model_id and model_id != params["preset"].model_id)
        ):
            raise ValueError("Rehearsal requires a stock lecture-advisor PEFT LoRA Pilot.")
        if params["kind"] == "course":
            if (seed != 42 or model_id or dataset_path or rows_override is not None or trackio_project
                    or template_override is not None or lora_override is not None):
                raise ValueError("Course uses a fixed model, dataset and monitoring configuration")
            eff_through = params["through"] if params["through"] is not None else 2
            if not 0 <= eff_through <= 7:
                raise ValueError("Invalid course unit")
            steps = build_course_plan("you/mt-course", eff_through)
            quote = course_quote(self.provider, api, steps, params["budget_usd"])
            revision = resolve_course_revision(sha) if eff_through and (api or sha) else None
            warnings.append(
                "Course runs launch sequential child HF Jobs via a private Space controller and do not enforce a hard billing cap."
            )
            plan = JobPlan(
                recipe=spec.key,
                preset_id=params["preset_id"],
                kind="course",
                model_repo=spec.repo,
                method="lora",
                backend="peft",
                metric=params["metric"],
                flavor="cpu-basic",
                epochs=params["epochs"],
                minutes=1380,
                budget_usd=params["budget_usd"],
                dataset="upstream-course",
                train_rows=0,
                eval_rows=0,
                quote=quote,
                cli_command="",
                paid_cli_command="",
                course_steps=steps,
                warnings=warnings,
            )

            return seal(
                plan,
                owner=owner,
                through=eff_through,
                sha=revision,
                slug=slug,
                worker_sha256=digest(_build_standalone_course_controller().encode()),
            )

        if sha or slug or through is not None:
            raise ValueError("Course-only options on adapter job")
        if not 1 <= params["epochs"] <= 5 or not 5 <= params["minutes"] <= 720:
            raise ValueError("Invalid epochs or timeout")
        if params["flavor"].startswith(("cpu", "t4")):
            raise ValueError("BF16 GPU required")
        profile, settings = catalog.resolve(
            self.registry, model_id or (params["preset"].model_id if params["preset"] else None)
            or spec.default_model or spec.key, params["backend"], params["method"]
        )
        if params["preset"] and params["preset"].template is not None:
            settings["template"] = params["preset"].template
        if template_override is not None:
            if template_override not in ("task", "chat"):
                raise ValueError("Unsupported prompt template")
            settings.update(template=template_override, template_override=template_override)
        elif not params["preset"] and any(
            preset.template is not None and preset.template != settings["template"]
            for preset in spec.presets if preset.kind == "adapter"
        ):
            warnings.append(
                f"No preset selected; using model template '{settings['template']}'. "
                "Choose a preset or explicitly override the template if needed."
            )
        if (params["preset"] and model_id and params["preset"].model_id
                and model_id != params["preset"].model_id):
            warnings.append("Model differs from the preset; its dataset and template still apply.")
        if settings["template"] == "chat" and not re.search(
            r"(?:^|/)qwen3(?:[-_/]|$)", profile.repo, re.IGNORECASE
        ):
            warnings.append(
                "Automatic Qwen3 thinking-off is recognized by repository name; verify renamed Qwen3 models separately."
            )
        if lora_override is not None:
            try:
                override = catalog.LoraOverride.model_validate(lora_override).model_dump()
            except ValidationError:
                raise ValueError(
                    "Invalid LoRA override: provide integer r and alpha and unique module names."
                ) from None
            settings.update(
                lora_override=override, lora_r=override["r"], lora_alpha=override["alpha"],
                target_modules=override["target_modules"],
            )
            warnings.append("Explicit LoRA targets are validated against the loaded model before evaluation or training.")
        if not 0 <= seed <= 2147483647:
            raise ValueError("Invalid seed")
        settings.update(seed=seed, limit=spec.generation_limit)
        if trackio_project:
            if params["backend"] != "trl":
                raise ValueError("Trackio requires TRL")
            settings["trackio_project"] = trackio_project
        if api:
            try:
                api.auth_check(profile.repo, repo_type="model")
                revision = api.model_info(profile.repo).sha
            except Exception as exc:
                raise ValueError(f"Cannot access {profile.repo}. Check model terms and token permissions.") from exc
        else:
            revision = None
        worker = bundle_worker(
            backend=params["backend"], method=params["method"], trackio=bool(trackio_project)
        )
        if lecture_mix is not None:
            from model_training.study.design import prepare_mix

            options = prepare_mix(self, params["preset"].model_id, lecture_mix)
            study = options["lecture_study"]
            if study["model_revision"] != revision or settings["template"] != "chat":
                raise ValueError("Model revision or template changed. Stage and review again.")
            settings["lecture_study"] = study
            rows_override = options["rows_override"]
        val = self.validate_dataset(
            recipe_key=spec.key,
            allow_rehearsal=lecture_mix is not None,
            dataset_path=dataset_path if dataset_path is not None else params["dataset_explicit"],
            metric=params["metric"],
            method=params["method"],
            rows_override=rows_override,
        )
        if not val.valid:
            raise ValueError("Dataset validation failed: " + "; ".join(val.errors))

        from model_training.service.held_snapshots import refuse_held_snapshot

        refuse_held_snapshot(val.data_sha256, None if rows_override is not None else val.dataset)
        quote = self.provider.quote(
            api,
            params["flavor"],
            params["minutes"],
            Decimal(str(params["budget_usd"])),
            strict=False,
        )
        if not quote.within_budget:
            warnings.append(
                f"Estimated max timeout cost (${quote.estimated_max_usd}) exceeds admission budget (${quote.budget_usd})."
            )
        if profile.gated:
            warnings.append(
                f"Gated model ({profile.repo}): ensure terms are accepted on Hugging Face and token has canReadGatedRepos."
            )
        if params["method"] == "qlora":
            warnings.append("QLoRA requires a CUDA GPU with bitsandbytes support.")

        plan = JobPlan(
            data_sha256=val.data_sha256,
            recipe=spec.key,
            preset_id=params["preset_id"],
            kind="adapter",
            model_repo=profile.repo,
            method=params["method"],
            backend=params["backend"],
            metric=params["metric"],
            flavor=params["flavor"],
            epochs=params["epochs"],
            minutes=params["minutes"],
            budget_usd=params["budget_usd"],
            dataset=val.dataset,
            train_rows=val.train_rows,
            eval_rows=val.eval_rows,
            quote=quote,
            cli_command="",
            paid_cli_command="",
            warnings=warnings,
        )

        return seal(
            plan, owner=owner, settings=settings, revision=revision, worker_sha256=digest(worker.encode()),
            eval_ids_sha256=val.eval_ids_sha256
        )

    def submit_job(
        self,
        *,
        recipe_key: str | None = None,
        preset_id: str | None = None,
        dataset_path: str | Path | None = None,
        metric: MetricKind | None = None,
        method: MethodKind | None = None,
        backend: BackendKind | None = None,
        flavor: str | None = None,
        epochs: int | None = None,
        minutes: int | None = None,
        budget_usd: float | None = None,
        through: int | None = None,
        plan_id: str | None = None,
        model_id: str | None = None,
        template_override: str | None = None,
        lora_override: dict[str, Any] | None = None,
        seed: int = 42,
        lecture_mix: str | None = None,
        paid: bool = False,
        idempotency_key: str | None = None,
        trackio_project: str | None = None,
        slug: str | None = None,
        sha: str | None = None,
        rows_override: list[dict[str, Any]] | None = None,
        init_adapter: str | None = None,
    ) -> RunRecord:
        if not paid:
            raise PermissionError(
                "Paid Hugging Face compute requires explicit confirmation (`--paid` in CLI or paid=true in API)."
            )

        if lecture_mix is not None and init_adapter:
            raise ValueError("Rehearsal studies require a fresh base.")
        plan = self.plan_job(
            lecture_mix=lecture_mix,
            recipe_key=recipe_key,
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
            rows_override=rows_override,
            model_id=model_id,
            template_override=template_override,
            lora_override=lora_override,
            seed=seed,
            sha=sha,
            slug=slug,
            trackio_project=trackio_project,
        )
        if init_adapter:
            from model_training.cli.finetune.warmstart import resolve_init_adapter

            plan = resolve_init_adapter(self, plan, init_adapter)
        if not plan.quote.live or not plan.quote.within_budget:
            raise ValueError("Missing live quote or estimate exceeds admission budget")
        if plan_id != plan.plan_id:
            raise ValueError("Missing or changed plan ID. Review a fresh jobs plan before submitting.")
        token = self.auth.require_token()
        api = self.auth.get_api(token)
        if api.whoami()["name"] != plan.manifest["owner"]:
            raise ValueError("Account changed since planning")
        if plan.kind == "course":
            existing = self.store.reserve(idempotency_key, plan_id)
            if existing:
                return existing
            return submit_course_pipeline(
                api,
                token,
                self.store,
                through=plan.manifest["through"],
                slug=slug,
                sha=plan.manifest["sha"],
                preset_id=plan.preset_id,
                idempotency_key=idempotency_key,
                plan=plan,
            )

        if lecture_mix is not None:
            from model_training.study.design import archive, prepare_mix

            study_model = plan.manifest["settings"]["model_id"]
            options = prepare_mix(self, study_model, lecture_mix)
            if options["lecture_study"] != plan.manifest["settings"]["lecture_study"]:
                raise ValueError("Study changed before staging.")
            archive(self, study_model, lecture_mix, options)
            rows_override = options["rows_override"]
        rows = (
            validate_rows(rows_override, plan.metric, method=plan.method, allow_rehearsal=lecture_mix is not None)
            if rows_override is not None
            else load_rows(plan.dataset, plan.metric, method=plan.method)
        )
        if any("image" in row for row in rows):
            raise ValueError("Text-only worker cannot consume images")
        spec = self.registry.get(plan.recipe).model_copy(update={"repo": plan.model_repo})
        settings = {
            **plan.manifest["settings"],
            "metric": plan.metric,
            "epochs": plan.epochs,
            "method": plan.method,
            "backend": plan.backend,
            "flavor": plan.flavor,
            "plan_id": plan_id,
            "manifest": plan.manifest,
        }
        if plan.manifest.get("init_adapter"):
            # The worker reads this top-level key to attach the warm-start adapter.
            settings["init_adapter"] = plan.manifest["init_adapter"]
        return self.provider.submit_adapter(
            api,
            token,
            spec,
            rows,
            settings,
            minutes=plan.minutes,
            budget=Decimal(str(plan.budget_usd)),
            preset_id=plan.preset_id,
            idempotency_key=idempotency_key,
        )

    # ── Job Monitoring, Logs, Cancel, Export ──────────────────────────────

    def list_runs(
        self,
        *,
        sync: bool = False,
        status: str | None = None,
        recipe: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[RunRecord]:
        if sync:
            token, _ = self.auth.resolve_token()
            if token:
                api = self.auth.get_api(token)
                self.provider.sync_remote_jobs(api)
        return self.store.list(status=status, recipe=recipe, limit=limit, offset=offset)

    def get_run(self, identifier: str, *, refresh: bool = True) -> RunRecord:
        record = self.store.get(identifier)
        if record is None:
            raise KeyError(f"Run '{identifier}' not found. Run `uv run train jobs list` to inspect runs.")
        if refresh and record.job_id and record.stage.upper() not in TERMINAL_STAGES:
            token, _ = self.auth.resolve_token()
            if token:
                api = self.auth.get_api(token)
                record = self.provider.refresh_status(api, record)
        return record

    def get_logs(self, identifier: str, *, tail: int | None = None) -> list[str]:
        record = self.get_run(identifier, refresh=False)
        api = self.auth.get_api()
        return self.provider.fetch_logs(api, record, tail=tail)

    def stream_logs(self, identifier: str) -> Iterator[str]:
        record = self.get_run(identifier, refresh=False)
        api = self.auth.get_api()
        yield from self.provider.stream_logs(api, record)

    def wait_for_run(self, identifier: str, *, poll_seconds: int = 30) -> RunRecord:
        record = self.get_run(identifier, refresh=True)
        while record.stage.upper() not in TERMINAL_STAGES:
            if not record.job_id:
                raise RuntimeError("Missing job ID. Reconcile the submission with jobs list --sync.")
            time.sleep(max(1, poll_seconds))
            record = self.get_run(identifier, refresh=True)
        return record

    def cancel_run(self, identifier: str) -> RunRecord:
        record = self.get_run(identifier, refresh=False)
        api = self.auth.get_api()
        return self.provider.cancel(api, record)

    def export_run(self, identifier: str) -> RunRecord:
        record = self.get_run(identifier, refresh=False)
        api = self.auth.get_api()
        if record.kind == "course":
            raise ValueError("Inspect the course Space for per-step outputs")
        return self.provider.export(api, record)

    # ── Evaluation, Comparison & Smoke Test ───────────────────────────────

    def load_report(self, identifier_or_path: str | Path) -> PairedReport:
        p = Path(identifier_or_path)
        if p.is_file():
            data = json.loads(p.read_text(encoding="utf-8"))
            return PairedReport.model_validate(data)
        record = self.store.get(str(identifier_or_path))
        if record and record.report_path and Path(record.report_path).is_file():
            data = json.loads(Path(record.report_path).read_text(encoding="utf-8"))
            return PairedReport.model_validate(data)
        raise FileNotFoundError(
            f"No report.json found for '{identifier_or_path}'. Export a completed run first (`uv run train jobs export <run_id>`)."
        )

    def score_predictions(
        self,
        recipe_key: str,
        predictions_path: str | Path,
        *,
        baseline_path: str | Path | None = None,
        dataset_path: str | Path | None = None,
        metric: MetricKind | None = None,
    ) -> dict[str, Any]:
        spec = self.registry.get(recipe_key)
        eff_metric = metric or spec.metric
        ds_path = self.registry.dataset_path(recipe_key, explicit=dataset_path)
        rows = load_rows(ds_path, eff_metric)
        cand_preds = json.loads(Path(predictions_path).read_text(encoding="utf-8"))
        cand_flags = evaluate(rows, cand_preds, eff_metric)
        if baseline_path:
            base_preds = json.loads(Path(baseline_path).read_text(encoding="utf-8"))
            base_flags = evaluate(rows, base_preds, eff_metric)
            out = paired(base_flags, cand_flags)
            out["metric"] = eff_metric
            out["recipe"] = recipe_key
            return out
        return {
            "recipe": recipe_key,
            "metric": eff_metric,
            "n": len(cand_flags),
            "passed": sum(cand_flags.values()),
            "score": sum(cand_flags.values()) / len(cand_flags) if cand_flags else 0.0,
            "by_id": cand_flags,
        }

    def compare_adapter(self, identifier_or_dir: str | Path, prompt: str) -> dict[str, Any]:
        p = Path(identifier_or_dir)
        if p.is_dir() and (p / "report.json").is_file():
            return run_local_compare(p, prompt)
        record = self.store.get(str(identifier_or_dir))
        if record and record.adapter_path and Path(record.adapter_path).is_dir():
            return run_local_compare(record.adapter_path, prompt)
        raise FileNotFoundError(
            f"Exported adapter directory not found for '{identifier_or_dir}'. Run `uv run train jobs export <run_id>` first."
        )

    def run_smoke(self, output_dir: str | Path | None = None) -> dict[str, Any]:
        target = Path(output_dir) if output_dir else (self.store.runs_dir / f"smoke-{secrets.token_hex(4)}")
        return run_local_smoke(target)


_DEFAULT_SERVICE: TrainingService | None = None


def get_service() -> TrainingService:
    global _DEFAULT_SERVICE
    if _DEFAULT_SERVICE is None:
        _DEFAULT_SERVICE = TrainingService()
    return _DEFAULT_SERVICE
