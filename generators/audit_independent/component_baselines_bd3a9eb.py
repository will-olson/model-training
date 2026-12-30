#!/usr/bin/env python3
"""N5 | KR1.3 — Recompute document values from components at bd3a9eb.
Predictions use prompts only."""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import baselines, conflict_baselines_66bbd7f

FAMILIES = ["purchase_orders", "payroll_stubs", "insurance_claims", "medical_billing"]
NUM = r"\$\s*([\d,]+\.\d{2})"

def money(c):
    return ("-" if c < 0 else "") + "$" + f"{abs(c)/100:.2f}"

def normalize(family, prompt):
    p = prompt
    c = baselines._cents
    if family == "purchase_orders":
        lines = re.findall(r"^\s*\d+\s+SKU-\d+\s+(\d+)\s+" + NUM + r"\s+" + NUM, p, re.M)
        if lines:
            subtotal = sum(int(q) * c(u) for q, u, _ in lines)
            p = re.sub(r"\bMerchandise:\s*" + NUM, "Merchandise: " + money(subtotal), p)
    elif family == "payroll_stubs":
        m = re.search(r"Regular Hours:\s*(\d+)\s+Overtime Hours:\s*(\d+)\s+Hourly Rate:\s*" + NUM, p)
        if m and re.search(r"\bWages:", p):
            rate = c(m.group(3))
            gross = int(m.group(1)) * rate + (int(m.group(2)) * rate * 3) // 2
            p = re.sub(r"\bWages:\s*" + NUM, "Wages: " + money(gross), p)
    elif family == "insurance_claims":
        seen = set()
        out = []
        for line in p.splitlines():
            m = re.match(r"\s*(ITEM-\d+)\b", line)
            if m:
                if m.group(1) in seen:
                    continue
                seen.add(m.group(1))
            out.append(line)
        p = "\n".join(out)
    elif family == "medical_billing":
        def fix(m):
            billed, allowed, copay = c(m.group(2)), c(m.group(3)), c(m.group(4))
            return f"{m.group(1)} {money(billed)} {money(allowed)} {money(copay)} {money(allowed-copay)}"
        p = re.sub(r"(SYN-CPT-\d+(?:\s+svc)?)\s+" + r"\s+".join([NUM]*4), fix, p)
    return conflict_baselines_66bbd7f.normalize(family, p)

if __name__ == "__main__":
    root = Path(sys.argv[1])
    for family in FAMILIES:
        for split in ("challenge", "gold_anchor_60", "train_eval"):
            path = root / "multimodal" / family / (split + ".jsonl")
            rows = [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
            prev = baselines.run_strong_baseline(family, [dict(r, prompt=conflict_baselines_66bbd7f.normalize(family, r["prompt"])) for r in rows])
            fresh = baselines.run_strong_baseline(family, [dict(r, prompt=normalize(family, r["prompt"])) for r in rows])
            print(json.dumps({"family":family,"split":split,"previous":f"{prev['correct']}/{prev['n']}","recomputed":f"{fresh['correct']}/{fresh['n']}"}))
