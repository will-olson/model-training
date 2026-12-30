"""Clean PEP 723 UV script bundler for PEFT and TRL remote workers."""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path

from model_training.core.config import PACKAGE_DIR, TRAIN_REQUIREMENTS

WORKERS_DIR = Path(__file__).resolve().parent
EVAL_DIR = PACKAGE_DIR / "eval"
EMBED_MARKER = "# __EMBED_EVALUATION__"
PROMPTS_MARKER = "# __EMBED_PROMPTS__"
LORA_MARKER = "# __EMBED_LORA_TARGETS__"

_RELATIVE_IMPORT_RE = re.compile(r"^from\s+\.\w+\s+import\s+.*$", re.MULTILINE)
_FUTURE_IMPORT_RE = re.compile(r"^from\s+__future__\s+import\s+annotations\s*$", re.MULTILINE)


def _remove_package_imports(source: str) -> str:
    lines = source.splitlines(keepends=True)
    for node in reversed(ast.parse(source).body):
        if isinstance(node, ast.If) and isinstance(node.test, ast.Name) and node.test.id == "__package__":
            if node.orelse or not all(isinstance(stmt, ast.ImportFrom) for stmt in node.body):
                raise ValueError("Unexpected worker package guard")
            del lines[node.lineno - 1 : node.end_lineno]
    return "".join(lines)


def _strip_module_boilerplate(source: str) -> str:
    cleaned = _FUTURE_IMPORT_RE.sub("", source)
    cleaned = _RELATIVE_IMPORT_RE.sub("", cleaned)
    return cleaned.strip()


def _inline_evaluation_source() -> str:
    parts = [
        _strip_module_boilerplate((EVAL_DIR / name).read_text(encoding="utf-8"))
        for name in ("graders.py", "task_graders.py", "validator.py", "bootstrap.py")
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
        deps.extend(["trl==0.24.0", "datasets==4.3.0"])
    if trackio:
        deps.append("trackio")

    worker_file = WORKERS_DIR / ("trl_worker.py" if backend == "trl" else "peft_worker.py")
    worker_src = _FUTURE_IMPORT_RE.sub("", worker_file.read_text(encoding="utf-8"))
    if any(marker not in worker_src for marker in (EMBED_MARKER, PROMPTS_MARKER, LORA_MARKER)):
        raise RuntimeError(f"Missing worker embedding marker in {worker_file}")

    worker_src = _remove_package_imports(worker_src)
    inlined = worker_src.replace(EMBED_MARKER, _inline_evaluation_source(), 1)
    inlined = inlined.replace(
        PROMPTS_MARKER, _strip_module_boilerplate((WORKERS_DIR / "prompts.py").read_text(encoding="utf-8")), 1
    )
    inlined = inlined.replace(
        LORA_MARKER, _strip_module_boilerplate((WORKERS_DIR / "lora_targets.py").read_text(encoding="utf-8")), 1
    )

    header = (
        "# /// script\n"
        '# requires-python = ">=3.10,<3.13"\n'
        f"# dependencies = {json.dumps(deps)}\n"
        "# ///\n"
        "from __future__ import annotations\n\n"
    )
    script = header + inlined.lstrip()
    compile(script, f"bundled_{backend}_worker.py", "exec")
    functions = {node.name for node in ast.parse(script).body if isinstance(node, ast.FunctionDef)}
    if not {"remote", "generate", "evaluate", "load_rows"} <= functions:
        raise RuntimeError("Incomplete worker bundle")
    return script
