"""Pydantic v2 domain models shared across CLI, FastAPI, MCP, and state store."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

MethodKind = Literal["lora", "dpo", "qlora"]
BackendKind = Literal["peft", "trl"]
MetricKind = Literal["exact", "python", "json", "crm", "sql", "formula", "grounded"]
RecipeMode = Literal["trainable", "eval_only"]
PresetKind = Literal["adapter", "course"]
TokenSource = Literal["env", "dotenv", "hf_cache", "memory", "none"]
PersistMode = Literal["env", "hf", "memory"]


class JobPreset(BaseModel):
    model_id: str | None = None
    template: Literal["task", "chat"] | None = None
    tier: Literal["quick", "pilot"] | None = None
    id: str
    name: str
    summary: str
    kind: PresetKind = "adapter"
    method: MethodKind = "lora"
    backend: BackendKind = "peft"
    flavor: str = "l4x1"
    epochs: int = Field(default=2, ge=1, le=5)
    minutes: int = Field(default=45, ge=5, le=720)
    budget_usd: float = Field(default=5.0, gt=0)
    dataset: str | None = None
    through: int | None = Field(default=None, ge=0, le=7)


class RecipeSpec(BaseModel):
    model_config = ConfigDict(json_schema_extra={
        "anyOf": [
            {"required": ["repo"], "properties": {"repo": {"type": "string", "pattern": r"\S"}}},
            {"required": ["default_model"], "properties": {"default_model": {"type": "string", "pattern": r"\S"}}},
        ],
    })
    generation_limit: int = Field(default=128, ge=1, le=256)
    collection: Literal["general", "stanford"] = "general"
    default_model: str | None = Field(default=None, pattern=r"^[a-z0-9][a-z0-9_-]*$")
    key: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]*$")
    name: str
    repo: str = ""
    logo: str
    domain: str
    metric: MetricKind
    task: str
    goal: str
    note: str
    mode: RecipeMode = "trainable"
    gated: bool = False
    default_flavor: str = "l4x1"
    default_dataset: str = "data.jsonl"
    preferences_dataset: str | None = None
    oracle: str = "oracle.json"
    presets: list[JobPreset] = Field(default_factory=list)

    @model_validator(mode="after")
    def require_model_source(self):
        if not self.repo.strip() and not self.default_model:
            raise ValueError("A recipe requires repo or default_model")
        return self


class ModelAccessCheck(BaseModel):
    key: str
    repo: str
    gated: bool
    accessible: bool
    message: str = ""
    consent_url: str | None = None


class AuthStatus(BaseModel):
    authenticated: bool
    source: TokenSource = "none"
    username: str | None = None
    token_masked: str | None = None
    jobs_available: bool = False
    hardware_count: int = 0
    can_read_gated: bool | None = None
    model_access: list[ModelAccessCheck] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    prefilled_token_url: str = ""


class ValidationResult(BaseModel):
    eval_ids_sha256: str | None = None
    valid: bool
    recipe: str
    metric: MetricKind
    method: MethodKind
    dataset: str
    total_rows: int = 0
    train_rows: int = 0
    eval_rows: int = 0
    data_sha256: str | None = None
    errors: list[str] = Field(default_factory=list)


class HardwareQuote(BaseModel):
    flavor: str
    unit_label: str = "minute"
    unit_cost_usd: float | None = None
    minutes: int
    estimated_max_usd: float | None = None
    budget_usd: float
    within_budget: bool
    live: bool = False
    note: str = ""


class JobPlan(BaseModel):
    plan_id: str = ""
    manifest: dict[str, Any] = Field(default_factory=dict)
    data_sha256: str | None = None
    recipe: str
    preset_id: str | None = None
    kind: PresetKind = "adapter"
    model_repo: str
    method: MethodKind = "lora"
    backend: BackendKind = "peft"
    metric: MetricKind
    flavor: str
    epochs: int
    minutes: int
    budget_usd: float
    dataset: str
    train_rows: int
    eval_rows: int
    quote: HardwareQuote
    cli_command: str
    paid_cli_command: str
    course_steps: list[dict[str, Any]] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class RunRecord(BaseModel):
    run_id: str
    recipe: str
    preset_id: str | None = None
    kind: PresetKind = "adapter"
    model_repo: str
    method: str = "lora"
    backend: str = "peft"
    metric: str = "exact"
    flavor: str = "l4x1"
    stage: str = "staging"
    job_id: str | None = None
    job_url: str | None = None
    output_repo: str | None = None
    output_url: str | None = None
    space_url: str | None = None
    timeout_minutes: int = 60
    admission_usd: str = "5"
    estimated_max_compute_usd: str | None = None
    idempotency_key: str | None = None
    receipt_path: str | None = None
    adapter_path: str | None = None
    report_path: str | None = None
    created_at: int
    updated_at: int
    config: dict[str, Any] = Field(default_factory=dict)


class PairedReport(BaseModel):
    n: int
    baseline: float
    candidate: float
    gain: float
    interval: list[float]
    better: int
    tied: int
    worse: int
    by_id: dict[str, list[int]]
    warning: str
    metric: str | None = None
    model: str | None = None
    method: str | None = None
    loss: list[float] | None = None
    config: dict[str, Any] | None = None
