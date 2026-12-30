"""Unified Hugging Face token resolution, persistence, secret redaction, and live preflight checks."""

from __future__ import annotations

import os
import re
import stat
from pathlib import Path
from typing import Callable

from huggingface_hub import HfApi
from huggingface_hub import get_token as hf_get_cached_token

from model_training.core.config import ENV_FILE, PREFILLED_HF_TOKEN_URL
from model_training.core.models import (
    AuthStatus,
    ModelAccessCheck,
    PersistMode,
    RecipeSpec,
    TokenSource,
)

REDACT_PATTERN = re.compile(r"hf_[A-Za-z0-9]{8,}")


def redact_secrets(text: str) -> str:
    """Redact any Hugging Face token pattern from logs or error messages."""
    return REDACT_PATTERN.sub("[redacted]", text)


def mask_token(token: str | None) -> str | None:
    if not token:
        return None
    clean = token.strip()
    if len(clean) <= 10:
        return "hf_***"
    return f"{clean[:6]}...{clean[-4:]}"


def _read_dotenv_token(env_path: Path) -> str | None:
    if not env_path.is_file():
        return None
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        if key.strip() == "HF_TOKEN":
            cleaned = val.strip().strip('"').strip("'")
            if cleaned:
                return cleaned
    return None


def _write_dotenv_token(env_path: Path, token: str | None) -> None:
    lines: list[str] = []
    replaced = False
    if env_path.is_file():
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            stripped = raw_line.strip()
            if stripped and not stripped.startswith("#") and "=" in stripped:
                key, _, _ = stripped.partition("=")
                if key.strip() == "HF_TOKEN":
                    if token is not None:
                        lines.append(f"HF_TOKEN={token}")
                        replaced = True
                    continue
            lines.append(raw_line)
    if token is not None and not replaced:
        lines.append(f"HF_TOKEN={token}")

    content = ("\n".join(lines).rstrip() + "\n") if lines else ""
    tmp = env_path.with_suffix(".env.tmp")
    fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
    except Exception:
        if tmp.exists():
            tmp.unlink()
        raise
    os.chmod(tmp, stat.S_IRUSR | stat.S_IWUSR)
    tmp.replace(env_path)


class AuthManager:
    """Manages HF_TOKEN resolution, secure persistence, and live Hub capability verification."""

    def __init__(
        self,
        env_file: Path | None = None,
        api_factory: Callable[[str], HfApi] | None = None,
    ) -> None:
        self.env_file = (env_file or ENV_FILE).resolve()
        self._api_factory = api_factory or (lambda tok: HfApi(token=tok))
        self._memory_token: str | None = None

    def resolve_token(self) -> tuple[str | None, TokenSource]:
        if self._memory_token:
            return self._memory_token, "memory"
        env_tok = os.environ.get("HF_TOKEN", "").strip()
        if env_tok:
            return env_tok, "env"
        dotenv_tok = _read_dotenv_token(self.env_file)
        if dotenv_tok:
            return dotenv_tok, "dotenv"
        try:
            cached = hf_get_cached_token()
            if cached and cached.strip():
                return cached.strip(), "hf_cache"
        except Exception:
            pass
        return None, "none"

    def require_token(self) -> str:
        token, _ = self.resolve_token()
        if not token:
            raise PermissionError(
                "Hugging Face token not configured. Set HF_TOKEN in the localhost UI "
                "(`uv run train ui`) or run `uv run train auth set --stdin`."
            )
        return token

    def get_api(self, token: str | None = None) -> HfApi:
        tok = token or self.require_token()
        return self._api_factory(tok)

    def set_token(
        self,
        token: str,
        *,
        persist: PersistMode = "env",
        verify: bool = True,
        recipes: list[RecipeSpec] | None = None,
    ) -> AuthStatus:
        cleaned = token.strip()
        if not cleaned or any(ch in cleaned for ch in ("\n", "\r", " ")):
            raise ValueError("Invalid Hugging Face token format (must be a single non-empty line).")

        if verify:
            status = self.check_status(recipes=recipes or [], token_override=cleaned, source_override=persist_to_source(persist))
            if not status.authenticated:
                detail = "; ".join(status.warnings) or "Token rejected by Hugging Face Hub."
                raise ValueError(f"Token verification failed: {detail}")

        if persist == "memory":
            self._memory_token = cleaned
        elif persist == "env":
            self._memory_token = None
            _write_dotenv_token(self.env_file, cleaned)
            os.environ["HF_TOKEN"] = cleaned
        elif persist == "hf":
            self._memory_token = None
            _write_dotenv_token(self.env_file, cleaned)
            os.environ["HF_TOKEN"] = cleaned
            try:
                from huggingface_hub.utils import HfFolder

                HfFolder.save_token(cleaned)
            except Exception:
                # Fallback if HfFolder API changes in future huggingface_hub releases
                from huggingface_hub import login

                login(token=cleaned, add_to_git_credential=False)
        else:
            raise ValueError(f"Unsupported persist mode: {persist}")

        return self.check_status(recipes=recipes or [])

    def clear_token(self) -> None:
        self._memory_token = None
        os.environ.pop("HF_TOKEN", None)
        if self.env_file.is_file():
            _write_dotenv_token(self.env_file, None)

    def check_status(
        self,
        *,
        recipes: list[RecipeSpec] | None = None,
        token_override: str | None = None,
        source_override: TokenSource | None = None,
    ) -> AuthStatus:
        if token_override is not None:
            token = token_override
            source: TokenSource = source_override or "memory"
        else:
            token, source = self.resolve_token()

        if not token:
            return AuthStatus(
                authenticated=False,
                source="none",
                prefilled_token_url=PREFILLED_HF_TOKEN_URL,
            )

        warnings: list[str] = []
        api = self._api_factory(token)
        try:
            who = api.whoami()
            username = who.get("name") or who.get("fullname")
        except Exception as exc:
            return AuthStatus(
                authenticated=False,
                source=source,
                token_masked=mask_token(token),
                warnings=[redact_secrets(str(exc))],
                prefilled_token_url=PREFILLED_HF_TOKEN_URL,
            )

        jobs_available = False
        hardware_count = 0
        try:
            hw_list = list(api.list_jobs_hardware())
            hardware_count = len(hw_list)
            jobs_available = hardware_count > 0
        except Exception as exc:
            warnings.append(f"Jobs hardware check failed: {redact_secrets(str(exc))}")

        model_checks: list[ModelAccessCheck] = []
        can_read_gated: bool | None = None
        seen = set()
        for spec in recipes or []:
            if spec.mode != "trainable" or spec.repo in seen:
                continue
            seen.add(spec.repo)
            try:
                api.auth_check(spec.repo, repo_type="model")
                accessible = True
                msg = "Ready"
                consent_url = None
                if spec.gated:
                    can_read_gated = True
            except Exception as exc:
                accessible = False
                msg = redact_secrets(str(exc))
                consent_url = f"https://huggingface.co/{spec.repo}" if spec.gated else None
                if spec.gated and can_read_gated is None:
                    can_read_gated = False
            model_checks.append(
                ModelAccessCheck(
                    key=spec.key,
                    repo=spec.repo,
                    gated=spec.gated,
                    accessible=accessible,
                    message=msg,
                    consent_url=consent_url,
                )
            )

        return AuthStatus(
            authenticated=True,
            source=source,
            username=username,
            token_masked=mask_token(token),
            jobs_available=jobs_available,
            hardware_count=hardware_count,
            can_read_gated=can_read_gated,
            model_access=model_checks,
            warnings=warnings,
            prefilled_token_url=PREFILLED_HF_TOKEN_URL,
        )


def persist_to_source(persist: PersistMode) -> TokenSource:
    if persist == "memory":
        return "memory"
    if persist == "hf":
        return "dotenv"
    return "dotenv"
