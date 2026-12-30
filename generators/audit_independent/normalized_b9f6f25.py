#!/usr/bin/env python3
"""N5 | KR1.3 — Fresh prompt-only normalization for b9f6f25 surfaces."""
import json, re, sys
from pathlib import Path

try:
    from . import baselines, reconstructed_baselines
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import baselines, reconstructed_baselines


def normalize(family, prompt):
    p = prompt
    if family == "kestrel_reconcile":
        p = re.sub(r"\(\s*Note:\s*ignore closed prior batch\.[^()]*\)\s*", " ", p, flags=re.I)
    elif family == "vespera_doc_to_json":
        p = re.sub(r"\(\s*Note:\s*ignore closed prior batch;[^()]*\)", " ", p, flags=re.I)
    elif family == "vespera_tools":
        p = re.sub(r"^\s*Do not suspend\.\s*", "", p, flags=re.I)
        replacements = [
            ("previous half-year", 180), ("previous six months", 180),
            ("previous three months", 90), ("previous quarter", 90),
            ("previous two months", 60), ("previous billing cycle", 30),
            ("previous month", 30), ("previous fortnight", 14),
            ("past fortnight", 14), ("previous week", 7), ("past week", 7),
            ("past 24 hours", 1),
        ]
        for phrase, days in replacements:
            unit = "day" if days == 1 else "days"
            p = re.sub(r"\b" + re.escape(phrase) + r"\b", f"{days} {unit}", p, flags=re.I)
    elif family == "purchase_orders":
        p = re.sub(r"\bMerchandise:", "Subtotal:", p)
        p = re.sub(r"\bCarriage:", "Freight:", p)
        p = re.sub(r"\bLevy:", "Tax:", p)
    elif family == "payroll_stubs":
        p = re.sub(r"\bWages:", "Gross Pay:", p)
    elif family == "insurance_claims":
        p = re.sub(r"\bNOT INCLUDED\b", "EXCLUDED", p)
        p = re.sub(r"\bINCLUDED\b", "COVERED", p)
    elif family == "medical_billing":
        p = re.sub(r"\b(SYN-CPT-\d+)\s+svc\b", r"\1", p)
    return reconstructed_baselines.normalize(family, p)


if __name__ == "__main__":
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "/workspace/mt-run/out")
    for family, group in reconstructed_baselines.FAMILIES.items():
        for split in ("challenge", "gold_anchor_60", "train_eval"):
            path = root / group / family / (split + ".jsonl")
            rows = [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
            result = baselines.run_strong_baseline(family, [dict(r, prompt=normalize(family, r["prompt"])) for r in rows])
            print(json.dumps({k: v for k, v in dict(split=split, **result).items() if k != "preds"}))
