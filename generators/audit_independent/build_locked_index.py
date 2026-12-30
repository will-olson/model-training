#!/usr/bin/env python3
"""Hash all existing locked and eval sets in /workspace/mt-audit/recipes
and compute baseline diversity metrics for today's packs.
"""
import json
from pathlib import Path
from common import diversity_metrics, iter_jsonl, norm_text, sha256_text, word_ngrams

REPO = Path("/workspace/mt-audit")
RECIPES = REPO / "recipes"
OUT = REPO / "audit_tools" / "locked_index.json"

exact_prompts = {}       # sha256 -> list of {file, id, split}
exact_pairs = {}         # sha256 -> list of {file, id, split}
locked_lectures = {}     # "course|lecture" -> split
locked_excerpts = {}     # sha256(norm(excerpt)) -> {course, lecture, card_id}
ngram_docs = []          # [{file, id, split, ngrams_count, prompt_len}]
file_counts = {}

# Collect all locked/eval rows across all recipes
for path in sorted(RECIPES.rglob("*.jsonl")):
    rel = str(path.relative_to(REPO))
    name = path.name
    if name == "cards.jsonl":
        # Stanford cards: record locked lectures and locked excerpts
        locked_cards = 0
        for row in iter_jsonl(path):
            sp = row.get("split", "")
            course = str(row.get("course", "")).strip()
            lecture = str(row.get("lecture", "")).strip()
            if sp == "locked":
                locked_cards += 1
                key = f"{course}|{lecture}".casefold()
                locked_lectures[key] = "locked"
                src_text = ""
                if isinstance(row.get("source"), dict):
                    src_text = row["source"].get("text", "")
                elif isinstance(row.get("source"), str):
                    src_text = row["source"]
                if src_text:
                    locked_excerpts[sha256_text(norm_text(src_text))] = {
                        "course": course,
                        "lecture": lecture,
                        "id": row.get("id", ""),
                    }
                q = row.get("quote", "")
                if q and len(q) >= 24:
                    locked_excerpts[sha256_text(norm_text(q))] = {
                        "course": course,
                        "lecture": lecture,
                        "id": row.get("id", ""),
                        "kind": "quote",
                    }
        file_counts[rel] = {"locked_cards": locked_cards}
        continue

    is_locked_file = "locked" in name
    indexed = 0
    total = 0
    for row in iter_jsonl(path):
        total += 1
        sp = str(row.get("split", "")).lower()
        # Index every row in any *locked*.jsonl, plus every eval/locked/test row in any other jsonl
        if not is_locked_file and sp not in ("eval", "locked", "test", "selection"):
            continue
        indexed += 1
        prompt = str(row.get("prompt", ""))
        target = str(row.get("target", ""))
        np = norm_text(prompt)
        nt = norm_text(target)
        hp = sha256_text(np)
        hpair = sha256_text(np + "\n" + nt)
        meta = {"file": rel, "id": row.get("id", ""), "split": sp or ("locked" if is_locked_file else "")}
        exact_prompts.setdefault(hp, []).append(meta)
        exact_pairs.setdefault(hpair, []).append(meta)
        # Also record locked lecture citations if present in lecture-advisor/lecture-check locked files
        if is_locked_file and ("lecture-advisor" in rel or "lecture-check" in rel):
            try:
                t_obj = json.loads(target) if target.startswith("{") else {}
                cit = str(t_obj.get("citation", "")).strip()
                if cit:
                    locked_lectures[cit.casefold()] = "locked_citation"
            except Exception:
                pass
    if indexed > 0:
        file_counts[rel] = {"total": total, "indexed": indexed}

index = {
    "base_sha": "7f58472",
    "indexed_files": file_counts,
    "exact_prompt_count": len(exact_prompts),
    "exact_pair_count": len(exact_pairs),
    "locked_lectures": sorted(locked_lectures.keys()),
    "locked_excerpts_count": len(locked_excerpts),
    "exact_prompts": exact_prompts,
    "exact_pairs": exact_pairs,
    "locked_excerpts": locked_excerpts,
}
OUT.write_text(json.dumps(index, indent=2), encoding="utf-8")

# Baseline diversity for the 7 target packs
TARGET_RECIPES = [
    "lecture-advisor",
    "support-escalation",
    "reconciliation",
    "reconciliation-messy",
    "api-snippets",
    "tool-router",
    "sql-query",
    "clause-extract",
]
baselines = {}
samples = {}
for rname in TARGET_RECIPES:
    rdir = RECIPES / rname
    baselines[rname] = {}
    for fname in ("data.jsonl", "pilot.jsonl", "locked.jsonl"):
        p = rdir / fname
        if p.exists():
            rows = list(iter_jsonl(p))
            baselines[rname][fname] = diversity_metrics(rows)
            if fname == "data.jsonl" and rows:
                r0 = rows[0]
                samples[rname] = {
                    "keys": sorted(r0.keys()),
                    "id": r0.get("id"),
                    "split": r0.get("split"),
                    "prompt_preview": str(r0.get("prompt", ""))[:260],
                    "target_preview": str(r0.get("target", ""))[:260],
                    "context_preview": str(r0.get("context", ""))[:180],
                }

(REPO / "audit_tools" / "baseline_diversity.json").write_text(
    json.dumps(baselines, indent=2), encoding="utf-8"
)

print("=== LOCKED INDEX BUILT ===")
print("Files indexed:", len(file_counts))
print("Unique locked/eval prompt hashes:", len(exact_prompts))
print("Unique locked/eval pair hashes:", len(exact_pairs))
print("Locked lecture keys:", len(locked_lectures))
print("Locked excerpt/quote hashes:", len(locked_excerpts))
print("\n=== BASELINE DIVERSITY (data.jsonl & locked.jsonl) ===")
for rname, stats in baselines.items():
    for fname, m in stats.items():
        if fname in ("data.jsonl", "locked.jsonl"):
            print(f"{rname}/{fname}: rows={m['rows']} skel/row={m['skeletons_per_row']} top_skel={m['top_skeleton_share']} dist_tgt={m['distinct_targets']}")
print("\n=== SAMPLE ROWS ===")
for rname, s in samples.items():
    print(f"--- {rname} (keys={s['keys']}) ---")
    print("  prompt:", s["prompt_preview"].replace("\n", " \\n "))
    print("  target:", s["target_preview"].replace("\n", " \\n "))
    if s["context_preview"]:
        print("  context:", s["context_preview"].replace("\n", " \\n "))
