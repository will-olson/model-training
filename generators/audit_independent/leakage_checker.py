#!/usr/bin/env python3
"""Independent exact + near-duplicate leakage checker against all locked/eval sets."""
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple
from common import iter_jsonl, jaccard, norm_text, sha256_text, word_ngrams

REPO = Path("/workspace/mt-audit")
RECIPES = REPO / "recipes"
INDEX_PATH = REPO / "audit_tools" / "locked_index.json"


class LockedLeakageAuditor:
    def __init__(self, ngram_n: int = 5, near_dup_threshold: float = 0.70, warn_threshold: float = 0.60):
        self.ngram_n = ngram_n
        self.near_dup_threshold = near_dup_threshold
        self.warn_threshold = warn_threshold
        self.index = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
        self.exact_prompts = self.index["exact_prompts"]
        self.exact_pairs = self.index["exact_pairs"]
        self.locked_lectures = set(self.index["locked_lectures"])
        self.locked_excerpts = self.index["locked_excerpts"]

        # Build inverted index of word n-grams over all locked/eval prompts
        self.docs: List[Tuple[str, str, Set[str]]] = []  # (file:id, split, ngrams)
        self.inv: Dict[str, List[int]] = defaultdict(list)
        for rel, info in self.index["indexed_files"].items():
            if rel.endswith("cards.jsonl"):
                continue
            p = REPO / rel
            is_locked = "locked" in p.name
            for row in iter_jsonl(p):
                sp = str(row.get("split", "")).lower()
                if not is_locked and sp not in ("eval", "locked", "test", "selection"):
                    continue
                grams = word_ngrams(str(row.get("prompt", "")), self.ngram_n)
                if not grams:
                    continue
                doc_id = len(self.docs)
                self.docs.append((f"{rel}::{row.get('id', '')}", sp or "locked", grams))
                # Index up to 40 deterministic grams per doc to keep memory small while ensuring high recall
                sorted_grams = sorted(grams)
                step = max(1, len(sorted_grams) // 40)
                for g in sorted_grams[::step]:
                    self.inv[g].append(doc_id)

    def check_file(self, path: Path, is_lecture: bool = False) -> Dict[str, Any]:
        total = 0
        exact_prompt_hits = []
        exact_pair_hits = []
        near_dup_hits = []
        near_dup_warns = []
        locked_lecture_hits = []
        locked_excerpt_hits = []

        for row in iter_jsonl(path):
            total += 1
            rid = str(row.get("id", f"row_{total}"))
            prompt = str(row.get("prompt", ""))
            target = str(row.get("target", ""))
            np = norm_text(prompt)
            nt = norm_text(target)
            hp = sha256_text(np)
            hpair = sha256_text(np + "\n" + nt)

            if hp in self.exact_prompts:
                exact_prompt_hits.append({"id": rid, "matches": self.exact_prompts[hp][:3]})
            if hpair in self.exact_pairs:
                exact_pair_hits.append({"id": rid, "matches": self.exact_pairs[hpair][:3]})

            # Near-duplicate check via inverted index
            grams = word_ngrams(prompt, self.ngram_n)
            if grams:
                cand_counts = defaultdict(int)
                for g in grams:
                    if g in self.inv:
                        for doc_id in self.inv[g]:
                            cand_counts[doc_id] += 1
                # Only compute full Jaccard for candidates sharing >= 2 indexed grams (or >= 1 for short prompts)
                min_shared = 1 if len(grams) < 10 else 2
                best_sim = 0.0
                best_doc = None
                for doc_id, cnt in cand_counts.items():
                    if cnt < min_shared:
                        continue
                    sim = jaccard(grams, self.docs[doc_id][2])
                    if sim > best_sim:
                        best_sim = sim
                        best_doc = self.docs[doc_id][0]
                if best_sim >= self.near_dup_threshold:
                    near_dup_hits.append({"id": rid, "jaccard": round(best_sim, 4), "match": best_doc})
                elif best_sim >= self.warn_threshold:
                    near_dup_warns.append({"id": rid, "jaccard": round(best_sim, 4), "match": best_doc})

            # Lecture-specific locked-lecture and excerpt check
            if is_lecture:
                ctx = row.get("context")
                ctx_obj = {}
                if isinstance(ctx, dict):
                    ctx_obj = ctx
                elif isinstance(ctx, str) and ctx.strip().startswith("{"):
                    try:
                        ctx_obj = json.loads(ctx)
                    except Exception:
                        pass
                tgt_obj = {}
                if isinstance(target, str) and target.strip().startswith("{"):
                    try:
                        tgt_obj = json.loads(target)
                    except Exception:
                        pass
                for cit in (ctx_obj.get("citation"), tgt_obj.get("citation")):
                    if cit and str(cit).strip().casefold() in self.locked_lectures:
                        locked_lecture_hits.append({"id": rid, "citation": cit})
                        break
                # Also check course|lecture
                course = str(ctx_obj.get("course", "")).strip()
                lecture = str(ctx_obj.get("lecture", "")).strip()
                if course and lecture:
                    if f"{course}|{lecture}".casefold() in self.locked_lectures or f"{course} {lecture}".casefold() in self.locked_lectures:
                        locked_lecture_hits.append({"id": rid, "citation": f"{course} {lecture}"})
                for field_name in ("excerpt", "quote"):
                    val = ctx_obj.get(field_name) or tgt_obj.get(field_name)
                    if val and len(str(val)) >= 24:
                        hv = sha256_text(norm_text(val))
                        if hv in self.locked_excerpts:
                            locked_excerpt_hits.append({"id": rid, "field": field_name, "match": self.locked_excerpts[hv]})

        return {
            "file": str(path),
            "rows": total,
            "method": f"exact SHA-256 + word {self.ngram_n}-gram Jaccard >= {self.near_dup_threshold}",
            "exact_prompt_leaks": len(exact_prompt_hits),
            "exact_pair_leaks": len(exact_pair_hits),
            "near_dup_leaks": len(near_dup_hits),
            "near_dup_warnings_060_070": len(near_dup_warns),
            "locked_lecture_leaks": len(locked_lecture_hits),
            "locked_excerpt_leaks": len(locked_excerpt_hits),
            "samples": {
                "exact_prompt": exact_prompt_hits[:5],
                "exact_pair": exact_pair_hits[:5],
                "near_dup": near_dup_hits[:5],
                "near_dup_warn": near_dup_warns[:5],
                "locked_lecture": locked_lecture_hits[:5],
                "locked_excerpt": locked_excerpt_hits[:5],
            },
        }


if __name__ == "__main__":
    auditor = LockedLeakageAuditor()
    is_lec = "--lecture" in sys.argv
    files = [Path(a) for a in sys.argv[1:] if not a.startswith("--")]
    out = [auditor.check_file(f, is_lecture=is_lec) for f in files]
    print(json.dumps(out, indent=2))
