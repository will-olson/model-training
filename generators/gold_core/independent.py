"""Second-opinion re-derivation using NZChiefy's independent checkers when importable."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any

AUDIT_ROOT = Path("/workspace/mt-audit")
API_PATH = AUDIT_ROOT / "generators" / "audit_independent" / "api.py"

_API = None
_IMPORT_ERROR = ""


def load_independent_api() -> Any | None:
    global _API, _IMPORT_ERROR
    if _API is not None:
        return _API
    if not API_PATH.exists():
        _IMPORT_ERROR = f"missing {API_PATH}"
        return None
    try:
        spec = importlib.util.spec_from_file_location("nzchiefy_audit_independent_api", API_PATH)
        if spec is None or spec.loader is None:
            _IMPORT_ERROR = "could not create module spec"
            return None
        mod = importlib.util.module_from_spec(spec)
        sys.modules["nzchiefy_audit_independent_api"] = mod
        spec.loader.exec_module(mod)
        _API = mod
        return mod
    except Exception as exc:  # pragma: no cover - reported in gate output
        _IMPORT_ERROR = f"{type(exc).__name__}: {exc}"
        return None


def independent_agreement(family: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    api = load_independent_api()
    if api is None:
        return {"available": False, "reason": _IMPORT_ERROR or "not importable", "agreement": None, "n": len(rows)}
    registry = getattr(api, "CHECKER_REGISTRY", {})
    if family not in registry:
        return {
            "available": False,
            "reason": "no independent checker registered",
            "agreement": None,
            "n": len(rows),
            "api_version": getattr(api, "API_VERSION", None),
        }
    ok = 0
    failures: list[dict[str, str]] = []
    for row in rows:
        try:
            res = api.rederive(family, row)
            agrees = bool(res.agrees)
            reason = str(res.reason)
        except Exception as exc:
            agrees = False
            reason = f"{type(exc).__name__}: {exc}"
        if agrees:
            ok += 1
        elif len(failures) < 3:
            failures.append({"id": str(row.get("id")), "reason": reason[:220]})
    n = len(rows)
    return {
        "available": True,
        "agreement": round(ok / n, 4) if n else 0.0,
        "ok": ok,
        "n": n,
        "failures": failures,
        "api_version": getattr(api, "API_VERSION", None),
    }


BASELINES_PATH = AUDIT_ROOT / "generators" / "audit_independent" / "baselines.py"
_BASE = None
_BASE_ERROR = ""

# gold_gate family names -> NZChiefy strong-baseline registry names
STRONG_FAMILY_ALIASES = {
    "mm_purchase_orders": "purchase_orders",
    "mm_payroll_stubs": "payroll_stubs",
    "mm_insurance_claims": "insurance_claims",
    "mm_medical_billing": "medical_billing",
    "mm_shipping_manifests": "shipping_manifests",
}


def load_strong_baselines() -> Any | None:
    global _BASE, _BASE_ERROR
    if _BASE is not None:
        return _BASE
    if not BASELINES_PATH.exists():
        _BASE_ERROR = f"missing {BASELINES_PATH}"
        return None
    try:
        spec = importlib.util.spec_from_file_location("nzchiefy_audit_independent_baselines", BASELINES_PATH)
        if spec is None or spec.loader is None:
            _BASE_ERROR = "could not create module spec"
            return None
        mod = importlib.util.module_from_spec(spec)
        sys.modules["nzchiefy_audit_independent_baselines"] = mod
        spec.loader.exec_module(mod)
        _BASE = mod
        return mod
    except Exception as exc:
        _BASE_ERROR = f"{type(exc).__name__}: {exc}"
        return None


def strong_baseline(family: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Run NZChiefy's strong spec/regex baseline as an auditor second opinion.

    Reported beside the first-party verdict. A correct spec solver scoring near
    100% is expected when the label is spec-computable, and the >=98%
    independent-agreement gate requires that same recoverability.
    """
    mod = load_strong_baselines()
    if mod is None:
        return {"available": False, "reason": _BASE_ERROR or "not importable"}
    key = STRONG_FAMILY_ALIASES.get(family, family)
    registry = getattr(mod, "STRONG_BASELINE_REGISTRY", {})
    if key not in registry:
        return {"available": False, "reason": "no strong baseline registered"}
    try:
        res = mod.run_strong_baseline(key, rows)
    except Exception as exc:
        return {"available": False, "reason": f"{type(exc).__name__}: {exc}"}
    out = {k: res[k] for k in res if k != "preds"}
    out["available"] = True
    out["registry_family"] = key
    return out
