"""Local SQLite run registry paired with immutable per-run receipt.json files."""

from __future__ import annotations

import json
import re
import sqlite3
import tempfile
import time
from pathlib import Path
from typing import Any

from model_training.core.config import RUNS_DIR
from model_training.core.models import RunRecord

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS submissions (
    key TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, created INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS runs (
    run_id TEXT PRIMARY KEY,
    recipe TEXT NOT NULL,
    preset_id TEXT,
    kind TEXT NOT NULL DEFAULT 'adapter',
    model_repo TEXT NOT NULL,
    method TEXT NOT NULL,
    backend TEXT NOT NULL DEFAULT 'peft',
    metric TEXT NOT NULL,
    flavor TEXT NOT NULL,
    stage TEXT NOT NULL,
    job_id TEXT,
    job_url TEXT,
    output_repo TEXT,
    output_url TEXT,
    space_url TEXT,
    timeout_minutes INTEGER NOT NULL,
    admission_usd TEXT NOT NULL,
    estimated_max_compute_usd TEXT,
    idempotency_key TEXT,
    receipt_path TEXT,
    adapter_path TEXT,
    report_path TEXT,
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL,
    config_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_runs_created_at ON runs(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_runs_idempotency ON runs(idempotency_key);
CREATE INDEX IF NOT EXISTS idx_runs_job_id ON runs(job_id);
"""


class RunStore:
    """Persists training run records in `runs/registry.db` and mirrors each run's `receipt.json`."""

    def __init__(self, runs_dir: Path | None = None) -> None:
        self.runs_dir = (runs_dir or RUNS_DIR).resolve()
        self.runs_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.runs_dir / "registry.db"
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(SCHEMA_SQL)

    def reserve(
        self, key: str, fingerprint: str, *, allow_retry_failed: bool = False
    ) -> RunRecord | None:
        """Commit the claim before any staging. Never replay an uncertain remote call.

        When ``allow_retry_failed`` is true, a prior attempt that failed before any
        remote job was submitted may be retried with the same key. Uncertain or
        submitted attempts still require provider reconciliation.
        """
        if not key or not key.strip() or len(key) > 200:
            raise ValueError("A stable idempotency key is required")
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            claim = conn.execute("SELECT fingerprint FROM submissions WHERE key=?", (key,)).fetchone()
            existing = self.find_by_idempotency_key(key)
            if claim is None and existing is None:
                conn.execute("INSERT INTO submissions VALUES (?,?,?)", (key, fingerprint, int(time.time())))
                return None
            if claim is None or claim[0] != fingerprint:
                raise ValueError("Idempotency key already used for a different or legacy plan")
            if existing is None:
                raise RuntimeError("Submission pending or uncertain. Reconcile with provider before retrying.")
            if existing.job_id:
                return existing
            if allow_retry_failed and existing.stage.upper() == "FAILED_BEFORE_SUBMIT":
                conn.execute("DELETE FROM submissions WHERE key=?", (key,))
                conn.execute("INSERT INTO submissions VALUES (?,?,?)", (key, fingerprint, int(time.time())))
                return None
            raise RuntimeError("Submission pending or uncertain. Reconcile with provider before retrying.")

    def run_dir(self, run_id: str) -> Path:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", run_id):
            raise ValueError("Invalid run identifier")
        path = self.runs_dir / run_id
        path.mkdir(parents=True, exist_ok=True)
        return path

    def write_receipt(self, record: RunRecord) -> Path:
        run_folder = self.run_dir(record.run_id)
        receipt = run_folder / "receipt.json"
        payload = {
            "run_id": record.run_id,
            "recipe": record.recipe,
            "preset_id": record.preset_id,
            "kind": record.kind,
            "stage": record.stage,
            "job_id": record.job_id,
            "job_url": record.job_url,
            "output_repo": record.output_repo,
            "output_url": record.output_url,
            "space_url": record.space_url,
            "timeout_minutes": record.timeout_minutes,
            "admission_usd": record.admission_usd,
            "estimated_max_compute_usd": record.estimated_max_compute_usd,
            "idempotency_key": record.idempotency_key,
            "created_at": record.created_at,
            "updated_at": record.updated_at,
            "config": record.config,
        }
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=run_folder, delete=False) as tmp:
            json.dump(payload, tmp, indent=2)
        Path(tmp.name).replace(receipt)
        return receipt

    def upsert(self, record: RunRecord, *, write_receipt_file: bool = True) -> RunRecord:
        record.updated_at = int(time.time())
        if write_receipt_file:
            receipt = self.write_receipt(record)
            record.receipt_path = str(receipt)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO runs (
                    run_id, recipe, preset_id, kind, model_repo, method, backend, metric,
                    flavor, stage, job_id, job_url, output_repo, output_url, space_url,
                    timeout_minutes, admission_usd, estimated_max_compute_usd,
                    idempotency_key, receipt_path, adapter_path, report_path,
                    created_at, updated_at, config_json
                ) VALUES (
                    :run_id, :recipe, :preset_id, :kind, :model_repo, :method, :backend, :metric,
                    :flavor, :stage, :job_id, :job_url, :output_repo, :output_url, :space_url,
                    :timeout_minutes, :admission_usd, :estimated_max_compute_usd,
                    :idempotency_key, :receipt_path, :adapter_path, :report_path,
                    :created_at, :updated_at, :config_json
                )
                ON CONFLICT(run_id) DO UPDATE SET
                    stage=excluded.stage,
                    job_id=COALESCE(excluded.job_id, runs.job_id),
                    job_url=COALESCE(excluded.job_url, runs.job_url),
                    output_repo=COALESCE(excluded.output_repo, runs.output_repo),
                    output_url=COALESCE(excluded.output_url, runs.output_url),
                    space_url=COALESCE(excluded.space_url, runs.space_url),
                    receipt_path=COALESCE(excluded.receipt_path, runs.receipt_path),
                    adapter_path=COALESCE(excluded.adapter_path, runs.adapter_path),
                    report_path=COALESCE(excluded.report_path, runs.report_path),
                    updated_at=excluded.updated_at,
                    config_json=excluded.config_json
                """,
                {
                    **record.model_dump(exclude={"config"}),
                    "config_json": json.dumps(record.config, sort_keys=True),
                },
            )
        return record

    def _row_to_record(self, row: sqlite3.Row) -> RunRecord:
        data: dict[str, Any] = dict(row)
        data["config"] = json.loads(data.pop("config_json") or "{}")
        return RunRecord.model_validate(data)

    def get(self, identifier: str) -> RunRecord | None:
        # Support passing a path to receipt.json directly
        candidate_path = Path(identifier)
        if candidate_path.is_file() and candidate_path.name == "receipt.json":
            imported = self.import_receipt_file(candidate_path)
            if imported:
                return imported

        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM runs WHERE run_id = ? OR job_id = ?",
                (identifier, identifier),
            ).fetchone()
            if row:
                return self._row_to_record(row)
            # Prefix match on run_id
            rows = conn.execute(
                "SELECT * FROM runs WHERE run_id LIKE ? ORDER BY created_at DESC LIMIT 2",
                (f"{identifier}%",),
            ).fetchall()
            if len(rows) == 1:
                return self._row_to_record(rows[0])
        return None

    def find_by_idempotency_key(self, idempotency_key: str) -> RunRecord | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT * FROM runs
                WHERE idempotency_key = ?
                ORDER BY created_at DESC
                LIMIT 1
                """,
                (idempotency_key,),
            ).fetchone()
            return self._row_to_record(row) if row else None

    def list(
        self,
        *,
        status: str | None = None,
        recipe: str | None = None,
        limit: int = 100,
        offset: int = 0,
        scan_receipts: bool = True,
    ) -> list[RunRecord]:
        if scan_receipts:
            self._scan_unregistered_receipts()
        clauses: list[str] = []
        params: list[Any] = []
        if status:
            clauses.append("UPPER(stage) = UPPER(?)")
            params.append(status)
        if recipe:
            clauses.append("recipe = ?")
            params.append(recipe)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        if limit is not None and limit >= 0:
            params.extend([int(limit), max(0, int(offset))])
            page = " LIMIT ? OFFSET ?"
        else:
            page = ""
        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM runs {where} ORDER BY created_at DESC{page}",
                params,
            ).fetchall()
        return [self._row_to_record(r) for r in rows]

    def count(self, *, status: str | None = None, recipe: str | None = None) -> int:
        clauses: list[str] = []
        params: list[Any] = []
        if status:
            clauses.append("UPPER(stage) = UPPER(?)")
            params.append(status)
        if recipe:
            clauses.append("recipe = ?")
            params.append(recipe)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._connect() as conn:
            return int(conn.execute(f"SELECT COUNT(*) FROM runs {where}", params).fetchone()[0])

    def _scan_unregistered_receipts(self) -> None:
        if not self.runs_dir.is_dir():
            return
        with self._connect() as conn:
            known = {r["run_id"] for r in conn.execute("SELECT run_id FROM runs").fetchall()}
        for receipt_file in self.runs_dir.glob("*/receipt.json"):
            run_id = receipt_file.parent.name
            if run_id not in known:
                self.import_receipt_file(receipt_file)

    def import_receipt_file(self, receipt_file: Path) -> RunRecord | None:
        try:
            raw = json.loads(receipt_file.read_text(encoding="utf-8"))
        except Exception:
            return None
        cfg = raw.get("config", {})
        run_id = raw.get("run_id") or receipt_file.parent.name
        adapter_dir = receipt_file.parent / ("result" if cfg.get("provider") == "local" else "adapter")
        report_file = adapter_dir / "report.json"
        now = int(receipt_file.stat().st_mtime)
        record = RunRecord(
            run_id=run_id,
            recipe=raw.get("recipe") or cfg.get("recipe") or "custom",
            preset_id=raw.get("preset_id"),
            kind=raw.get("kind", "adapter"),
            model_repo=cfg.get("model", "unknown"),
            method=cfg.get("method", "lora"),
            backend=cfg.get("backend", "peft"),
            metric=cfg.get("metric", "exact"),
            flavor=cfg.get("flavor", "l4x1"),
            stage=raw.get("stage", "submitted"),
            job_id=raw.get("job_id"),
            job_url=raw.get("job_url"),
            output_repo=raw.get("output_repo") or cfg.get("output"),
            output_url=raw.get("output_url")
            or (f"https://huggingface.co/{cfg['output']}" if cfg.get("output") else None),
            space_url=raw.get("space_url"),
            timeout_minutes=int(raw.get("timeout_minutes", 60)),
            admission_usd=str(raw.get("admission_usd", "5")),
            estimated_max_compute_usd=raw.get("estimated_max_compute_usd"),
            idempotency_key=raw.get("idempotency_key"),
            receipt_path=str(receipt_file.resolve()),
            adapter_path=str(adapter_dir.resolve()) if adapter_dir.is_dir() else None,
            report_path=str(report_file.resolve()) if report_file.is_file() else None,
            created_at=int(raw.get("created_at", now)),
            updated_at=int(raw.get("updated_at", now)),
            config=cfg,
        )
        return self.upsert(record, write_receipt_file=False)
