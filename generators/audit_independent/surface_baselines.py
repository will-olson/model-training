#!/usr/bin/env python3
"""N5 | KR1.3 — Supplemental surface-normalized shortcuts for fa7bfa0.

These normalize only prompt formatting and explicit synonyms, without reading labels.
They are supplemental measurements; the original baselines remain unchanged.
"""
import json
import re
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

try:
    from . import baselines
except ImportError:
    import baselines

ALIASES = {
    "purchase_orders": [("Amount payable:", "TOTAL DUE:"), ("Supplier:", "Vendor:")],
    "payroll_stubs": [("Take-home:", "NET PAY:"), ("Earnings before deductions:", "Gross Pay:")],
    "insurance_claims": [("Sum requested:", "Total Claimed:"), ("Amount to pay:", "Net Payable:")],
    "medical_billing": [("Charged:", "Billed:"), ("Approved:", "Allowed:"), ("Plan pays:", "Insurer Owed:")],
}
HORIZONS = [
    ("one hundred eighty days", "the previous half-year"),
    ("the past 24 hours", "the most recent day"),
    ("1 week", "the trailing week"),
    ("2 weeks", "the past fortnight"),
    ("thirty days", "the last thirty-day window"),
    ("forty-five days", "a forty-five day lookback"),
    ("sixty days", "the last two billing cycles"),
    ("ninety days", "a full quarterly lookback"),
]


def normalize_surface(family, prompt):
    p = prompt
    if family == "kestrel_reconcile":
        def replace(m):
            seg = m.group(1)
            for pat in baselines._KCH_ADV_PATTERNS:
                found = re.match(pat, seg)
                if found:
                    return '"' + found.group(0) + '"' + seg[found.end():]
            return '"' + seg.rstrip(".") + '"'
        p = re.sub(r"Remittance:\s*(.+)", replace, p)
    elif family == "vespera_doc_to_json":
        def replace_date(m):
            d, mo, y = map(int, m.groups())
            return date(y, mo, d).isoformat()
        p = re.sub(r"\b(\d{2})/(\d{2})/(\d{4})\s*\(dd/mm/yyyy\)", replace_date, p)
    elif family == "vespera_tools":
        for new, old in HORIZONS:
            p = re.sub(r"\b" + re.escape(new) + r"\b", old, p, flags=re.I)
    elif family in ALIASES:
        for new, old in ALIASES[family]:
            p = p.replace(new, old)
    return p


def run_surface_baseline(family, rows):
    normalized = [dict(r, prompt=normalize_surface(family, str(r.get("prompt", "")))) for r in rows]
    return baselines.run_strong_baseline(family, normalized)


if __name__ == "__main__":
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "/workspace/mt-run/out")
    families = {
        "kestrel_reconcile": "high_roi_private",
        "vespera_doc_to_json": "high_roi_private",
        "vespera_tools": "high_roi_private",
        "purchase_orders": "multimodal",
        "payroll_stubs": "multimodal",
        "insurance_claims": "multimodal",
        "medical_billing": "multimodal",
    }
    for family, group in families.items():
        for split in ("challenge", "gold_anchor_60", "train_eval"):
            path = root / group / family / (split + ".jsonl")
            rows = [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
            result = run_surface_baseline(family, rows)
            result.pop("preds", None)
            print(json.dumps(dict(split=split, **result)))
