#!/usr/bin/env python3
"""N5 | KR1.3 — Prompt-only shortcuts for 66bbd7f conflicting evidence."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import baselines, normalized_b9f6f25

FAMILIES = normalized_b9f6f25.reconstructed_baselines.FAMILIES

def normalize(family, prompt):
    p = prompt
    if family == "kestrel_reconcile":
        m = re.search(r'The controlling advice is "([^"]+)"', p)
        if m:
            p = p[:m.start()] + '"' + m.group(1) + '"' + p[m.end():]
            p = re.sub(r"\nAdvice:\s*settled KCH-STD-0000 for USD 1\.00\.", "", p)
    elif family == "vespera_doc_to_json":
        p = re.sub(r"\(\s*ignore closed prior batch;[^()]*\)", " ", p, flags=re.I)
    elif family in {"purchase_orders", "payroll_stubs", "insurance_claims", "medical_billing"}:
        # Drop the superseded $1.00 summary and the sentence that says to ignore it.
        p = re.sub(r"(?m)^.*(?:Amount payable:|Take-home:|Sum requested:|TOTALS —).*$", "", p)
        p = re.sub(r"(?m)^.*superseded quote.*$", "", p)
    return normalized_b9f6f25.normalize(family, p)

def conflict_shortcut(family, prompt):
    """Conflict-pattern shortcut: discard evidence marked superseded or non-controlling,
    then apply the same prompt-only reconstruction. Does not read targets."""
    return normalize(family, prompt)

if __name__ == "__main__":
    root = Path(sys.argv[1])
    for family, group in FAMILIES.items():
        for split in ("challenge", "gold_anchor_60"):
            rows = [json.loads(l) for l in (root/group/family/(split+".jsonl")).read_text().splitlines() if l.strip()]
            prev = baselines.run_strong_baseline(family, [dict(r, prompt=normalized_b9f6f25.normalize(family, r["prompt"])) for r in rows])
            fresh = baselines.run_strong_baseline(family, [dict(r, prompt=normalize(family, r["prompt"])) for r in rows])
            conflict = baselines.run_strong_baseline(family, [dict(r, prompt=conflict_shortcut(family, r["prompt"])) for r in rows])
            print(json.dumps({"family":family,"split":split,"previous_normalized":f"{prev['correct']}/{prev['n']}","fresh_normalized":f"{fresh['correct']}/{fresh['n']}","conflict_shortcut":f"{conflict['correct']}/{conflict['n']}"}))
