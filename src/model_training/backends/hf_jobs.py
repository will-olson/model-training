"""Hugging Face Jobs compute provider: quoting, private staging, submission, logs, cancel, export."""

from __future__ import annotations

import json
import secrets
import tempfile
import time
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
    "TIMEOUT",
}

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
                    estimated_max_usd=round(float(cost), 4),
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
        within = (est <= float(budget)) if est is not None else True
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

        if idempotency_key:
            existing = self.store.find_by_idempotency_key(idempotency_key)
            if existing is not None:
                return existing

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

        for repo_kind in ("dataset", "model"):
            api.create_repo(output_repo, repo_type=repo_kind, private=True, exist_ok=False)
            if not api.repo_info(output_repo, repo_type=repo_kind).private:
                raise RuntimeError(f"Expected private {repo_kind} repository for {output_repo}")

        cfg["data_revision"] = api.upload_file(
            path_or_fileobj=encoded,
            path_in_repo="data.jsonl",
            repo_id=output_repo,
            repo_type="dataset",
        ).oid
        record.config = cfg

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

            job = api.run_uv_job(
                str(script_path),
                python="3.12",
                flavor=flavor,
                attempts=1,
                timeout=f"{minutes}m",
                env={"AP_CONFIG": canonical(cfg)},
                secrets={"HF_TOKEN": token},
                volumes=[volume],
            )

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
            record.stage = str(stage)
        url = getattr(job, "url", None)
        if url:
            record.job_url = url
        return self.store.upsert(record)

    def fetch_logs(self, api: HfApi, record: RunRecord, *, tail: int | None = None) -> list[str]:
        if not record.job_id:
            raise ValueError(f"Run '{record.run_id}' has no recorded Hugging Face job_id.")
        raw = api.fetch_job_logs(job_id=record.job_id)
        lines: list[str] = []
        for chunk in raw:
            for line in str(chunk).splitlines():
                lines.append(redact_secrets(line))
        if tail is not None and tail > 0:
            return lines[-tail:]
        return lines

    def stream_logs(self, api: HfApi, record: RunRecord) -> Iterator[str]:
        if not record.job_id:
            raise ValueError(f"Run '{record.run_id}' has no recorded Hugging Face job_id.")
        for chunk in api.fetch_job_logs(job_id=record.job_id):
            for line in str(chunk).splitlines():
                yield redact_secrets(line)

    def cancel(self, api: HfApi, record: RunRecord) -> RunRecord:
        if not record.job_id:
            raise ValueError(f"Run '{record.run_id}' has no recorded Hugging Face job_id.")
        api.cancel_job(job_id=record.job_id)
        record.stage = "CANCELED"
        return self.store.upsert(record)

    def export(self, api: HfApi, record: RunRecord) -> RunRecord:
        if not record.job_id:
            raise ValueError(f"Run '{record.run_id}' has no recorded job_id.")
        record = self.refresh_status(api, record)
        if record.stage != "COMPLETED":
            raise ValueError(f"Run '{record.run_id}' is in stage '{record.stage}'. Wait for COMPLETED before exporting.")

        run_folder = self.store.run_dir(record.run_id)
        out_dir = run_folder / "adapter"
        if out_dir.exists():
            record.adapter_path = str(out_dir.resolve())
            report_file = out_dir / "report.json"
            if report_file.is_file():
                record.report_path = str(report_file.resolve())
            return self.store.upsert(record)

        files = ["report.json", "adapter_model.safetensors", "adapter_config.json"]
        with tempfile.TemporaryDirectory(dir=run_folder) as tmp_dir:
            api.snapshot_download(
                record.config["output"],
                local_dir=tmp_dir,
                allow_patterns=files,
            )
            if any(not (Path(tmp_dir) / name).is_file() for name in files):
                raise ValueError("Incomplete adapter export: missing expected artifact files")
            report = json.loads((Path(tmp_dir) / "report.json").read_text(encoding="utf-8"))
            if any(report.get(k) != v for k, v in record.config.items()):
                raise ValueError("Mismatched report metadata against local receipt")
            Path(tmp_dir).rename(out_dir)

        record.adapter_path = str(out_dir.resolve())
        record.report_path = str((out_dir / "report.json").resolve())
        return self.store.upsert(record)

    def sync_remote_jobs(self, api: HfApi) -> list[RunRecord]:
        """Refresh active local runs and discover any remote HF Jobs launched externally."""
        local_runs = self.store.list(limit=200)
        for rec in local_runs:
            if rec.job_id and rec.stage.upper() not in TERMINAL_STAGES:
                try:
                    self.refresh_status(api, rec)
                except Exception:
                    pass
        return self.store.list(limit=200)
