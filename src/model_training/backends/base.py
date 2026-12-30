"""Protocol contracts for pluggable compute providers."""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Iterator, Protocol

from huggingface_hub import HfApi

from model_training.core.models import HardwareQuote, RecipeSpec, RunRecord


class ComputeProvider(Protocol):
    """Abstract compute provider for quoting, launching, monitoring, and exporting jobs."""

    def quote(
        self,
        api: HfApi | None,
        flavor: str,
        minutes: int,
        budget: Decimal,
        *, strict: bool = False,
    ) -> HardwareQuote: ...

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
    ) -> RunRecord: ...

    def refresh_status(self, api: HfApi, record: RunRecord) -> RunRecord: ...

    def fetch_logs(self, api: HfApi, record: RunRecord, *, tail: int | None = None) -> list[str]: ...

    def stream_logs(self, api: HfApi, record: RunRecord) -> Iterator[str]: ...

    def cancel(self, api: HfApi, record: RunRecord) -> RunRecord: ...

    def export(self, api: HfApi, record: RunRecord) -> RunRecord: ...

    def sync_remote_jobs(self, api: HfApi) -> list[RunRecord]: ...
