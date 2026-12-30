"""Hugging Face Jobs compute provider: quoting, private staging, submission, logs, cancel, export."""

from __future__ import annotations

import json
import logging
import re
import secrets
import tempfile
import time
from collections import deque
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterator

from huggingface_hub import HfApi, Volume

from model_training.backends.workers.bundler import bundle_worker
from model_training.core.auth import redact_secrets
from model_training.core.models import HardwareQuote, RecipeSpec, RunRecord
from model_training.eval import canonical, digest
from model_training.state import RunStore

TERMINAL_STAGES = {
    "COMPLETED",
    "CANCELED",
    "CANCELLED",
    "ERROR",
    "DELETED",
    "FAILED",
    "FAILED_BEFORE_SUBMIT",
    "TIMEOUT",
}

# Stages that never reached a remote job and are safe to retry with the same key.
RETRYABLE_STAGES = {"FAILED_BEFORE_SUBMIT"}
# A remote call may have succeeded; reconcile before any retry.
UNCERTAIN_STAGES = {"SUBMISSION_UNCERTAIN", "SUBMITTING"}

# Indicative fallback rates for offline dry-run previews only (never used for paid admission)
FALLBACK_PER_MINUTE_USD: dict[str, float] = {
    "cpu-basic": 0.001,
    "t4-small": 0.0125,
    "t4-medium": 0.025,
    "l4x1": 0.035,
    "a10g-small": 0.058,
    "a10g-large": 0.083,
    "a100-large": 0.14,
    "h200": 0.20,
    "h200x2": 0.40,
}


def export_origin(folder: Path) -> dict:
    """Legacy downloads have no recorded commit. Never infer it from the current Hub head."""
    path = folder / ".export.json"
    if not path.exists():
        return {}
    origin = json.loads(path.read_text())
    if (not isinstance(origin, dict) or set(origin) != {"adapter_revision", "report_sha256"}
            or not re.fullmatch("[0-9a-f]{40}", str(origin["adapter_revision"]))):
        raise ValueError("Malformed export record")
    if origin["report_sha256"] != digest((folder / "report.json").read_bytes()):
        raise ValueError("Cached report digest differs from export")
    return origin


def verify_adapter_files(folder: Path, report: dict) -> None:
    for name in ("adapter_config.json", "adapter_model.safetensors"):
        if report.get("artifacts", {}).get(name) != digest((folder / name).read_bytes()):
            raise ValueError(f"Missing or mismatched artifact digest for {name}")


class HFJobsProvider:
    """Executes and manages model training jobs on Hugging Face Jobs infrastructure."""

    def __init__(self, store: RunStore) -> None:
        self.store = store

    def quote(
        self,
        api: HfApi | None,
        flavor: str,
        minutes: int,
        budget: Decimal,
        *,
        strict: bool = False,
    ) -> HardwareQuote:
        if not budget.is_finite() or budget <= 0:
            raise ValueError("Budget admission threshold must be a positive finite USD amount")

        if api is not None:
            try:
                hw = next((h for h in api.list_jobs_hardware() if h.name == flavor), None)
            except Exception as exc:
                if strict:
                    raise ValueError(f"Unable to query live HF Jobs hardware rates: {redact_secrets(str(exc))}") from exc
                hw = None

            if hw is not None and getattr(hw, "unit_label", None) == "minute":
                unit_cost = Decimal(str(hw.unit_cost_usd))
                cost = unit_cost * minutes
                if not cost.is_finite() or cost <= 0:
                    raise ValueError(f"Unknown hardware rate for flavor '{flavor}'")
                within = cost <= budget
                if strict and not within:
                    raise ValueError(
                        f"Timeout estimate USD {cost:.4f} exceeds admission budget USD {budget:.2f}"
                    )
                return HardwareQuote(
                    flavor=flavor,
                    unit_label="minute",
                    unit_cost_usd=float(unit_cost),
                    minutes=minutes,
                    estimated_max_usd=float(cost),
                    budget_usd=float(budget),
                    within_budget=within,
                    live=True,
                    note="Live Hugging Face Jobs per-minute rate multiplied by timeout. Admission check only, not a billing cap.",
                )
            if strict:
                raise ValueError(f"Missing live per-minute hardware rate for flavor '{flavor}'")

        if strict:
            raise ValueError("Live Hugging Face authentication is required for paid job admission")

        approx_rate = FALLBACK_PER_MINUTE_USD.get(flavor)
        est = round(approx_rate * minutes, 4) if approx_rate is not None else None
        within = (est <= float(budget)) if est is not None else False
        return HardwareQuote(
            flavor=flavor,
            unit_label="minute",
            unit_cost_usd=approx_rate,
            minutes=minutes,
            estimated_max_usd=est,
            budget_usd=float(budget),
            within_budget=within,
            live=False,
            note="Offline estimate only. Connect HF_TOKEN to fetch live Hugging Face Jobs hardware pricing.",
        )

    def submit_adapter(
        self,
        api: HfApi,
        token: str,
        spec: RecipeSpec,
        rows: list[dict[str, Any]],
        settings: dict[str, Any],
        *,
        minutes: int,
        budget: Decimal,
        preset_id: str | None = None,
        idempotency_key: str | None = None,
    ) -> RunRecord:
        if spec.mode != "trainable":
            raise ValueError(f"Recipe '{spec.key}' is evaluation-only and cannot launch GPU training.")

        if settings.get("architecture") == "vision_lm" and (
            "init_adapter" in settings
            and settings["init_adapter"] is not None
            or (settings.get("manifest") or {}).get("init_adapter") is not None
        ):
            raise ValueError(
                "Warm-start (init_adapter) is not supported for vision_lm models. "
                "Remove the warm-start adapter or choose a causal_lm model."
            )

        flavor = settings.get("flavor") or spec.default_flavor
        quote = self.quote(api, flavor, minutes, budget, strict=True)

        owner = api.whoami()["name"]
        revision = api.model_info(spec.repo).sha
        if not revision:
            raise ValueError(f"Missing commit revision for model '{spec.repo}'")
        api.auth_check(spec.repo, repo_type="model")

        run_id = f"mt-{spec.key}-{secrets.token_hex(5)}"
        output_repo = f"{owner}/{run_id}"
        output_url = f"https://huggingface.co/{output_repo}"

        encoded = ("\n".join(map(canonical, rows)) + "\n").encode("utf-8")
        backend = settings.get("backend", "peft")
        method = settings.get("method", "lora")
        code = bundle_worker(
            backend=backend,
            method=method,
            trackio=bool(settings.get("trackio_project")),
        )

        cfg: dict[str, Any] = {
            **settings,
            "recipe": spec.key,
            "model": spec.repo,
            "revision": revision,
            "output": output_repo,
            "data_sha256": digest(encoded),
            "worker_sha256": digest(code.encode("utf-8")),
            "flavor": flavor,
            "backend": backend,
            "method": method,
        }

        manifest = settings["manifest"]
        if (manifest["revision"] != revision or manifest["owner"] != owner
                or manifest["data_sha256"] != cfg["data_sha256"]
                or manifest["worker_sha256"] != cfg["worker_sha256"]
                or manifest["quote"] != quote.model_dump()):
            raise ValueError("Plan inputs changed before staging")
        existing = self.store.reserve(
            idempotency_key, settings["plan_id"], allow_retry_failed=True
        )
        if existing:
            return existing
        now = int(time.time())
        record = RunRecord(
            run_id=run_id,
            recipe=spec.key,
            preset_id=preset_id,
            kind="adapter",
            model_repo=spec.repo,
            method=method,
            backend=backend,
            metric=cfg["metric"],
            flavor=flavor,
            stage="staging",
            output_repo=output_repo,
            output_url=output_url,
            timeout_minutes=minutes,
            admission_usd=str(budget),
            estimated_max_compute_usd=str(quote.estimated_max_usd),
            idempotency_key=idempotency_key,
            created_at=now,
            updated_at=now,
            config=cfg,
        )
        self.store.upsert(record)

        try:
            for repo_kind in ("dataset", "model"):
                api.create_repo(output_repo, repo_type=repo_kind, private=True, exist_ok=False)
                if not api.repo_info(output_repo, repo_type=repo_kind).private:
                    raise RuntimeError(f"Expected private {repo_kind} repository for {output_repo}")

            if cfg.get("architecture") == "vision_lm":
                base = Path(settings["dataset_dir"]) if settings.get("dataset_dir") else None
                for rel in sorted({row["image"] for row in rows if "image" in row}):
                    source = (base / rel) if base else None
                    if source is None or not source.is_file():
                        raise ValueError(f"Missing image for vision-language training: {rel}")
                    api.upload_file(
                        path_or_fileobj=str(source),
                        path_in_repo=rel,
                        repo_id=output_repo,
                        repo_type="dataset",
                    )
            cfg["data_revision"] = api.upload_file(
                path_or_fileobj=encoded,
                path_in_repo="data.jsonl",
                repo_id=output_repo,
                repo_type="dataset",
            ).oid
            record.config = cfg
            if not re.fullmatch("[0-9a-f]{40}", cfg["data_revision"] or ""):
                raise ValueError("Missing dataset commit revision")
            # Warm-start adapters must be available to the remote worker. Local
            # exports are staged into this run's private model repo; Hub sources
            # are pinned by revision and downloaded with the job token.
            init_adapter = cfg.get("init_adapter")
            if init_adapter:
                local_path = init_adapter.get("local_path")
                if local_path:
                    folder = Path(local_path)
                    for name in ("adapter_config.json", "adapter_model.safetensors"):
                        if not (folder / name).is_file():
                            raise ValueError(f"Warm-start adapter missing {name}")
                        api.upload_file(
                            path_or_fileobj=str(folder / name),
                            path_in_repo=f"init_adapter/{name}",
                            repo_id=output_repo,
                            repo_type="model",
                        )
                    init_adapter = {
                        **init_adapter,
                        "repo": output_repo,
                        "revision": api.repo_info(output_repo, repo_type="model").sha,
                        "local_path": None,
                    }
                    cfg["init_adapter"] = init_adapter
                elif not init_adapter.get("repo"):
                    raise ValueError("Warm-start adapter source is missing.")
            # Staging can take minutes. Recheck the approved price and both destinations.
            if self.quote(api, flavor, minutes, budget, strict=True) != quote:
                raise ValueError("Hardware price changed during staging. Review a fresh plan.")
            for kind in ("dataset", "model"):
                if api.repo_info(output_repo, repo_type=kind).private is not True:
                    raise ValueError(f"Expected private {kind} repository before launch")
        except Exception:
            record.stage = "FAILED_BEFORE_SUBMIT"
            self.store.upsert(record)
            raise

        volume = Volume(
            type="dataset",
            source=output_repo,
            revision=cfg["data_revision"],
            mount_path="/mnt/training",
            read_only=True,
        )

        with tempfile.TemporaryDirectory() as tmp_dir:
            script_path = Path(tmp_dir) / "train.py"
            script_path.write_text(code, encoding="utf-8")
            record.stage = "submitting"
            self.store.upsert(record)

            try:
                job = api.run_uv_job(
                    str(script_path),
                    python="3.12",
                    labels={"plan": settings["plan_id"], "run": run_id},
                    flavor=flavor,
                    attempts=1,
                    timeout=f"{minutes}m",
                    env={"AP_CONFIG": canonical(cfg)},
                    secrets={"HF_TOKEN": token},
                    volumes=[volume],
                )
            except Exception:
                # The provider may have accepted the job. Never replay blindly.
                record.stage = "SUBMISSION_UNCERTAIN"
                self.store.upsert(record)
                raise

        record.stage = "submitted"
        record.job_id = job.id
        record.job_url = getattr(job, "url", None)
        return self.store.upsert(record)

    def refresh_status(self, api: HfApi, record: RunRecord) -> RunRecord:
        if not record.job_id:
            return record
        job = api.inspect_job(job_id=record.job_id)
        stage = getattr(getattr(job, "status", None), "stage", None)
        if stage:
            record.stage = str(getattr(stage, "value", stage))
        url = getattr(job, "url", None)
        if url:
            record.job_url = url
        return self.store.upsert(record)

    def fetch_logs(self, api: HfApi, record: RunRecord, *, tail: int | None = None) -> list[str]:
        if not record.job_id:
            raise ValueError(f"Run '{record.run_id}' has no recorded Hugging Face job_id.")
        raw = api.fetch_job_logs(job_id=record.job_id)
        lines = deque(maxlen=tail if tail and tail > 0 else None)
        for chunk in raw:
            for line in str(chunk).splitlines():
                lines.append(redact_secrets(line))
        return list(lines)

    def stream_logs(self, api: HfApi, record: RunRecord) -> Iterator[str]:
        if not record.job_id:
            raise ValueError(f"Run '{record.run_id}' has no recorded Hugging Face job_id.")
        for chunk in api.fetch_job_logs(job_id=record.job_id):
            for line in str(chunk).splitlines():
                yield redact_secrets(line)

    def cancel(self, api: HfApi, record: RunRecord) -> RunRecord:
        if not record.job_id:
            raise ValueError(f"Run '{record.run_id}' has no recorded Hugging Face job_id.")
        if record.stage.upper() in TERMINAL_STAGES:
            return record
        api.cancel_job(job_id=record.job_id)
        # Acknowledging a cancellation request does not prove billing has stopped.
        return self.refresh_status(api, record)

    def export(self, api: HfApi, record: RunRecord) -> RunRecord:
        if not record.job_id:
            raise ValueError(f"Run '{record.run_id}' has no recorded job_id.")
        record = self.refresh_status(api, record)
        if record.stage != "COMPLETED":
            raise ValueError(f"Run '{record.run_id}' is in stage '{record.stage}'. Wait for COMPLETED before exporting.")

        run_folder = self.store.run_dir(record.run_id)
        out_dir = run_folder / "adapter"
        files = ["report.json", "adapter_model.safetensors", "adapter_config.json"]

        def verify(folder):
            if any(not (folder / name).is_file() for name in files):
                raise ValueError("Incomplete adapter export")
            report = json.loads((folder / "report.json").read_text(encoding="utf-8"))
            if any(report.get(k) != v for k, v in record.config.items()):
                raise ValueError("Mismatched report metadata against local receipt")
            verify_adapter_files(folder, report)

        repo = record.config["output"]
        if api.whoami()["name"] != record.config["manifest"]["owner"]:
            raise ValueError("Reconnect the account that owns this run")
        info = api.repo_info(repo, repo_type="model")
        if info.private is not True or api.repo_info(repo, repo_type="dataset").private is not True:
            raise ValueError("Check Hub visibility. Both run repositories must remain private.")
        if out_dir.exists():
            verify(out_dir)
            export_origin(out_dir)
        else:
            with tempfile.TemporaryDirectory(dir=run_folder) as tmp_dir:
                if not re.fullmatch("[0-9a-f]{40}", info.sha or ""):
                    raise ValueError("Missing adapter commit revision")
                api.snapshot_download(repo, revision=info.sha, local_dir=tmp_dir, allow_patterns=files)
                folder = Path(tmp_dir)
                verify(folder)
                origin = dict(adapter_revision=info.sha, report_sha256=digest((folder / "report.json").read_bytes()))
                (folder / ".export.json").write_text(canonical(origin))
                folder.rename(out_dir)

        record.adapter_path = str(out_dir.resolve())
        record.report_path = str((out_dir / "report.json").resolve())
        return self.store.upsert(record)

    def sync_remote_jobs(self, api: HfApi) -> list[RunRecord]:
        """Recover a lost submission response only on an unambiguous label match."""
        for rec in self.store.list(limit=200):
            stage = rec.stage.upper()
            if stage in TERMINAL_STAGES and stage not in UNCERTAIN_STAGES:
                continue
            if rec.config.get("provider") == "local":
                continue
            try:
                if not rec.job_id and stage in {"SUBMITTING", "SUBMISSION_UNCERTAIN"} and rec.config.get("plan_id"):
                    matches = list(api.list_jobs(labels={"plan": rec.config["plan_id"], "run": rec.run_id}))
                    if len(matches) == 1:
                        rec.job_id = matches[0].id
                        rec.stage = "submitted"
                    elif len(matches) > 1:
                        raise RuntimeError(f"Ambiguous remote jobs for {rec.run_id}")
                if rec.job_id:
                    self.refresh_status(api, rec)
            except Exception as exc:
                logging.getLogger(__name__).warning("Sync failed for %s (%s)", rec.run_id, type(exc).__name__)
        return self.store.list(limit=200)
