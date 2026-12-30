"""Repository path resolution, constants, and prefilled Hugging Face token links."""

from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import urlencode

PACKAGE_DIR = Path(__file__).resolve().parents[1]


def find_repo_root(start: Path | None = None) -> Path:
    """Resolve the repository root containing `recipes/` and `pyproject.toml`."""
    env_root = os.getenv("MODEL_TRAINING_ROOT")
    if env_root:
        return Path(env_root).expanduser().resolve()

    candidates = [
        start or Path.cwd(),
        PACKAGE_DIR.parents[1],  # src/model_training -> repo root
    ]
    for base in candidates:
        cur = base.resolve()
        for p in (cur, *cur.parents):
            if (p / "recipes").is_dir() and (p / "pyproject.toml").is_file():
                return p
    return Path.cwd().resolve()


REPO_ROOT = find_repo_root()
RESOURCE_ROOT = REPO_ROOT if (REPO_ROOT / "recipes").is_dir() else PACKAGE_DIR / "resources"
RECIPES_DIR = RESOURCE_ROOT / "recipes"
RUNS_DIR = REPO_ROOT / "runs"
ENV_FILE = REPO_ROOT / ".env"
WEB_DIR = PACKAGE_DIR / "web"
TRAIN_REQUIREMENTS = RESOURCE_ROOT / "requirements-train.txt"

DEFAULT_UI_HOST = "127.0.0.1"
DEFAULT_UI_PORT = 8420

HF_TOKEN_PERMISSIONS = [
    "repo.content.read",
    "repo.write",
    "job.read",
    "job.write",
    "user.billing.read",
]


def build_prefilled_token_url(
    display_name: str = "model-training-local",
    include_gated: bool = True,
) -> str:
    """Build a 1-click Hugging Face fine-grained token creation URL with least-privilege scopes."""
    params: list[tuple[str, str]] = [
        ("tokenType", "fineGrained"),
        ("displayName", display_name),
    ]
    for perm in HF_TOKEN_PERMISSIONS:
        params.append(("ownUserPermissions", perm))
    if include_gated:
        params.append(("canReadGatedRepos", "true"))
    return "https://huggingface.co/settings/tokens/new?" + urlencode(params)


PREFILLED_HF_TOKEN_URL = build_prefilled_token_url()
