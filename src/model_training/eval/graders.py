"""Pluggable, auditable reference graders. Never executes generated code or live tools."""

from __future__ import annotations

import ast
import hashlib
import json
from typing import Callable


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical(obj: object) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def crm_call(value: str) -> dict[str, list[str]]:
    """Apply one proposed write to a fresh in-memory CRM."""
    args = json.loads(value)
    if (
        not isinstance(args, dict)
        or set(args) != {"account", "action", "tool"}
        or args["tool"] != "log_note"
    ):
        raise ValueError("Expected log_note tool call with keys account, action, tool")
    if not all(isinstance(v, str) and v.strip() for v in args.values()):
        raise ValueError("CRM fields must be non-empty strings")
    return {args["account"]: [args["action"]]}


def _grade_python(text: str) -> str:
    return ast.dump(ast.parse(text.strip()), include_attributes=False)


def _grade_crm(text: str) -> str:
    return canonical(crm_call(text))


def _grade_json(text: str) -> str:
    return canonical(json.loads(text))


def _grade_exact(text: str) -> str:
    return " ".join(text.split())


GRADER_REGISTRY: dict[str, Callable[[str], str]] = {
    "python": _grade_python,
    "crm": _grade_crm,
    "json": _grade_json,
    "exact": _grade_exact,
}


def normalize(text: str, metric: str) -> str:
    grader = GRADER_REGISTRY.get(metric)
    if grader is None:
        supported = ", ".join(sorted(GRADER_REGISTRY))
        raise ValueError(f"Unsupported metric '{metric}'. Supported: {supported}")
    return grader(text)
