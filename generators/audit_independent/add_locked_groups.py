#!/usr/bin/env python3
"""Augment locked_index.json with group-level and family-level locked identifiers."""
import json
from pathlib import Path

REPO = Path("/workspace/mt-audit")
RECIPES = REPO / "recipes"
INDEX_PATH = REPO / "audit_tools" / "locked_index.json"

idx = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
locked_groups = {}      # recipe -> {"families": [...], "groups": [...], "ids": [...]}

for p in sorted(RECIPES.rglob("*locked-groups.json")):
    rel = str(p.relative_to(REPO))
    recipe = p.parent.name
    data = json.loads(p.read_text(encoding="utf-8"))
    fams = set()
    grps = set()
    ids = set()
    if isinstance(data, dict):
        for rid, meta in data.items():
            ids.add(str(rid))
            if isinstance(meta, dict):
                if meta.get("family"):
                    fams.add(str(meta["family"]))
                for g in meta.get("groups", []) or []:
                    grps.add(str(g))
                if meta.get("group"):
                    grps.add(str(meta["group"]))
    locked_groups[recipe] = {
        "file": rel,
        "id_count": len(ids),
        "families": sorted(fams),
        "groups": sorted(grps),
    }

# Also inspect metadata.json for recipes with locked.jsonl
for p in sorted(RECIPES.rglob("metadata.json")):
    recipe = p.parent.name
    locked_jsonl = p.parent / "locked.jsonl"
    if not locked_jsonl.exists():
        continue
    locked_ids = set()
    with locked_jsonl.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                locked_ids.add(str(json.loads(line).get("id", "")))
    data = json.loads(p.read_text(encoding="utf-8"))
    fams = set()
    grps = set()
    if isinstance(data, dict):
        for rid, meta in data.items():
            if str(rid) in locked_ids and isinstance(meta, dict):
                if meta.get("family"):
                    fams.add(str(meta["family"]))
                if meta.get("group"):
                    grps.add(str(meta["group"]))
                for g in meta.get("groups", []) or []:
                    grps.add(str(g))
    entry = locked_groups.setdefault(recipe, {"file": str(p.relative_to(REPO)), "id_count": len(locked_ids), "families": [], "groups": []})
    entry["families"] = sorted(set(entry["families"]) | fams)
    entry["groups"] = sorted(set(entry["groups"]) | grps)

idx["locked_groups_by_recipe"] = locked_groups
INDEX_PATH.write_text(json.dumps(idx, indent=2), encoding="utf-8")

print("=== LOCKED GROUPS/FAMILIES INDEXED ===")
for r, info in sorted(locked_groups.items()):
    print(f"  {r}: {info['id_count']} locked ids, {len(info['families'])} locked families, {len(info['groups'])} group tags ({info['groups'][:8]})")
