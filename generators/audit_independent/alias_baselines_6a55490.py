#!/usr/bin/env python3
"""N5 | KR1.3 — Prompt-only baselines for 6a55490, including in-prompt aliases."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import baselines, conflict_baselines_66bbd7f, component_baselines_bd3a9eb, reconstructed_baselines

def resolve_aliases(prompt, reverse=False):
    m = re.search(r"\nAccount directory:\n((?:\s*-\s*ALIAS-\d+\s*=\s*acc_(?:us|eu)_\w+[^\n]*(?:\n|$))+)", prompt)
    if not m:
        return prompt
    mapping = dict(re.findall(r"-\s*(ALIAS-\d+)\s*=\s*(acc_(?:us|eu)_\w+)", m.group(1)))
    body = prompt[:m.start()] + "\n" + prompt[m.end():]
    if reverse:
        # Every changed row uses ALIAS-<four digits> = acc_us_<four digits>.
        def suffix(a):
            alias = a.group(0)
            return "acc_us_" + alias.split("-", 1)[1]
        return re.sub(r"ALIAS-\d+", suffix, body)
    return re.sub(r"ALIAS-\d+", lambda a: mapping.get(a.group(0), a.group(0)), body)

def normalize(family, prompt, reverse=False):
    if family == "vespera_tools":
        return conflict_baselines_66bbd7f.normalize(family, resolve_aliases(prompt, reverse))
    if family in component_baselines_bd3a9eb.FAMILIES:
        return component_baselines_bd3a9eb.normalize(family, prompt)
    return conflict_baselines_66bbd7f.normalize(family, prompt)

def score(family, rows, fn):
    z = baselines.run_strong_baseline(family, [dict(r, prompt=fn(family, r["prompt"])) for r in rows])
    return f"{z['correct']}/{z['n']}"

if __name__ == "__main__":
    root = Path(sys.argv[1])
    for family, group in reconstructed_baselines.FAMILIES.items():
        for split in ("challenge", "gold_anchor_60"):
            rows = [json.loads(l) for l in (root/group/family/(split+".jsonl")).read_text().splitlines() if l.strip()]
            result = {"family":family,"split":split,
                      "fresh":score(family,rows,normalize)}
            if family == "vespera_tools":
                result["previous"] = score(family,rows,conflict_baselines_66bbd7f.normalize)
                result["suffix_variant"] = score(family,rows,lambda f,p:normalize(f,p,True))
            print(json.dumps(result))
