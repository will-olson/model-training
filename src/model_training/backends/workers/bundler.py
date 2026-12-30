"""Clean PEP 723 UV script bundler for PEFT and TRL remote workers."""

from __future__ import annotations

import json
import re
from pathlib import Path

from model_training.core.config import PACKAGE_DIR, TRAIN_REQUIREMENTS

WORKERS_DIR = Path(__file__).resolve().parent
EVAL_DIR = PACKAGE_DIR / "eval"
EMBED_MARKER = "# __EMBED_EVALUATION__"

_RELATIVE_IMPORT_RE = re.compile(r"^from\s+\.\w+\s+import\s+.*$", re.MULTILINE)
_FUTURE_IMPORT_RE = re.compile(r"^from\s+__future__\s+import\s+annotations\s*$", re.MULTILINE)
_PKG_GUARD_RE = re.compile(
    r"if __package__:\n(?:\s+.*\n)+",
    re.MULTILINE,
)


def _strip_module_boilerplate(source: str) -> str:
    cleaned = _FUTURE_IMPORT_RE.sub("", source)
    cleaned = _RELATIVE_IMPORT_RE.sub("", cleaned)
    return cleaned.strip()


def _inline_evaluation_source() -> str:
    parts = [
        _strip_module_boilerplate((EVAL_DIR / name).read_text(encoding="utf-8"))
        for name in ("graders.py", "validator.py", "bootstrap.py")
    ]
    return "\n\n".join(parts)


def bundle_worker(
    *,
    backend: str = "peft",
    method: str = "lora",
    trackio: bool = False,
) -> str:
    """Build and syntax-verify a standalone PEP 723 UV script for Hugging Face Jobs."""
    if backend not in ("peft", "trl"):
        raise ValueError(f"Unsupported worker backend '{backend}'. Expected 'peft' or 'trl'.")

    deps = [
        line.strip()
        for line in TRAIN_REQUIREMENTS.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    if method == "qlora":
        deps.append("bitsandbytes==0.48.2")
    if backend == "trl":
        deps.extend(["trl>=0.16.0,<1.0.0", "datasets>=3.0.0,<4.0.0"])
    if trackio:
        deps.append("trackio")

    worker_file = WORKERS_DIR / ("trl_worker.py" if backend == "trl" else "peft_worker.py")
    worker_src = _FUTURE_IMPORT_RE.sub("", worker_file.read_text(encoding="utf-8"))
    if EMBED_MARKER not in worker_src:
        raise RuntimeError(f"Missing {EMBED_MARKER} marker in {worker_file}")

    worker_src = _PKG_GUARD_RE.sub("", worker_src)
    inlined = worker_src.replace(EMBED_MARKER, _inline_evaluation_source(), 1)

    header = (
        "# /// script\n"
        '# requires-python = ">=3.10,<3.13"\n'
        f"# dependencies = {json.dumps(deps)}\n"
        "# ///\n"
        "from __future__ import annotations\n\n"
    )
    script = header + inlined.lstrip()
    compile(script, f"bundled_{backend}_worker.py", "exec")
    return script
