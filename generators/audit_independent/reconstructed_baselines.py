#!/usr/bin/env python3
"""N5 | KR1.3 — Prompt-only reconstruction for the 820a144 challenge surfaces."""
import json, re, sys
from pathlib import Path

try:
    from . import baselines, surface_baselines
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import baselines, surface_baselines


def money(cents):
    return ("-" if cents < 0 else "") + "$" + f"{abs(cents) / 100:.2f}"


def normalize(family, prompt):
    p = prompt
    c = baselines._cents
    if family == "kestrel_reconcile":
        m = re.search(r"\bAdvice:\s*", p)
        if m:
            seg = p[m.end():]
            for pat in baselines._KCH_ADV_PATTERNS:
                found = re.match(pat, seg)
                if found:
                    before = p[:m.start()].replace('"', "'")
                    after = seg[found.end():].replace('"', "'")
                    p = before + '"' + found.group(0) + '" ' + after
                    break
    elif family == "vespera_doc_to_json":
        p = re.sub(r"\([^()]*superseded draft[^()]*\)", " ", p, flags=re.I)
    elif family == "vespera_tools":
        p = re.sub(r"The operator did not ask to suspend\.\s*", "", p, flags=re.I)
        replacements = [
            ("thirty-day window", "30 days"), ("past billing cycle", "30 days"),
            ("past month", "30 days"), ("month and a half", "45 days"),
            ("six and a half weeks", "45 days"), ("past two months", "60 days"),
            ("past quarter", "90 days"), ("past six months", "180 days"),
            ("fourteen days", "14 days"), ("seven days", "7 days"),
            ("one day", "1 day"), ("yesterday", "1 day"),
        ]
        for new, old in replacements:
            p = re.sub(r"\b" + re.escape(new) + r"\b", old, p, flags=re.I)
    p = surface_baselines.normalize_surface(family, p)
    num = r"\$\s*([\d,]+\.\d{2})"
    try:
        if family == "purchase_orders" and "TOTAL DUE:" not in p:
            vals = [c(re.search(k + r":\s*" + num, p).group(1)) for k in ("Subtotal", "Freight", "Tax")]
            p += "\nTOTAL DUE: " + money(sum(vals))
        elif family == "payroll_stubs" and "NET PAY:" not in p:
            gross = c(re.search(r"Gross Pay:\s*" + num, p).group(1))
            deds = [c(x) for x in re.findall(r"(?:Federal Tax|State Tax|FICA \(7\.65%\)|Health Plan):\s*-" + num, p)]
            p += "\nNET PAY: " + money(gross - sum(deds))
        elif family == "insurance_claims" and "Total Claimed:" not in p:
            items = re.findall(r"ITEM-\d+\s+(.+?)\s+" + num + r"\s+(COVERED|EXCLUDED)", p)
            claimed = sum(c(a) for _, a, _ in items)
            covered = sum(c(a) for _, a, status in items if status == "COVERED")
            ded = c(re.search(r"Deductible:\s*" + num, p).group(1))
            payable = max(0, covered - ded)
            cap = re.search(r"Cap:\s*" + num, p)
            if cap:
                payable = min(payable, c(cap.group(1)))
            p += f"\nTotal Claimed: {money(claimed)} | Covered: {money(covered)} | Net Payable: {money(payable)}"
        elif family == "medical_billing" and "TOTALS" not in p:
            rows = re.findall(r"SYN-CPT-\d+\s+" + r"\s+".join([num] * 4), p)
            sums = [money(sum(c(r[i]) for r in rows)) for i in range(4)]
            p += f"\nTOTALS — Billed: {sums[0]} | Allowed: {sums[1]} | Copay: {sums[2]} | Insurer Owed: {sums[3]}"
    except (AttributeError, ValueError):
        pass
    return p


FAMILIES = {
    "kestrel_reconcile": "high_roi_private", "vespera_doc_to_json": "high_roi_private",
    "vespera_tools": "high_roi_private", "purchase_orders": "multimodal",
    "payroll_stubs": "multimodal", "insurance_claims": "multimodal",
    "medical_billing": "multimodal",
}

if __name__ == "__main__":
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "/workspace/mt-run/out")
    for family, group in FAMILIES.items():
        for split in ("challenge", "gold_anchor_60"):
            rows = [json.loads(l) for l in (root / group / family / (split + ".jsonl")).read_text().splitlines() if l.strip()]
            result = baselines.run_strong_baseline(family, [dict(r, prompt=normalize(family, r["prompt"])) for r in rows])
            print(json.dumps({k: v for k, v in dict(split=split, **result).items() if k != "preds"}))
