# model-training: Product Roadmap, Vision & OKRs

Owner: William (final review, merges, paid GO). Maintained by Grok Bot. Started 2026-12-30.
Status markers: `[ ]` not started, `[~]` in progress, `[x]` done (linked to commit/PR), `[!]` blocked.

## Vision
Every paid fine-tune William approves is backed by **verified, gold-standard synthetic data** and a
**measured, obvious capability gain per dollar**: tasks that genuinely demand a fine-tune (private rules,
strict output contracts, volume) where a small tuned model beats a large prompted one.

## Principles
1. Quality over volume: no row ships without passing the gold gate.
2. Spec is the single source of truth; prose is generated from it.
3. Base model first: a fine-tune is funded only if the base misses the pass line.
4. Every job is measurable: pass line, old-vs-new ablation, cost, payback (estimates sourced).
5. Synthetic is labeled SYNTHETIC; no fake data presented as real.
6. Bots open PRs and push milestones; William alone merges and approves spend.

## OKRs (cycle: 2026-12-30 → 2027-01-13)

### O1: A verified gold-standard training corpus
- KR1.1: 100% of promoted families pass the gold gate (grounding 100%, uniqueness 100%, independent re-derivation ≥98%, every shortcut baseline <70%, schema valid).
- KR1.2: ≥10 families have a 50–100 row hand-verified gold set.
- KR1.3: 0 leakage vs all locked/eval sets; 100% byte-identical determinism on every family.
- KR1.4: spec-lint reports 0 prose/table mismatches across all rule specs.

### O2: A review-ready pipeline of high-ROI fine-tune jobs
- KR2.1: ≥5 base-eval-first job trios (base eval → new-data fine-tune → old-data ablation) with commands validated offline against the real CLI.
- KR2.2: every promoted job has pass line, offline cost estimate, and sourced serving economics + payback.
- KR2.3: first approved paid pair shows ≥10-point lift vs old data on the challenge set with 0 critical misses.

### O3: Grow what the platform can fine-tune
- KR3.1: ≥4 new trainable model profiles merged (PR #4: Qwen3 4B/8B/14B, Qwen2.5 Coder 7B).
- KR3.2: VLM (page image → JSON) training path PR with tests passing.
- KR3.3: ≥2 licensed public gold anchor datasets identified and mapped to families.

### O4: An operating cadence William doesn't have to babysit
- KR4.1: every milestone = pushed commit + updated PR body + MILESTONES.md entry tagged with its KR ID.
- KR4.2: one consolidated review packet (corpus, quality report, ranked jobs, merge list) per run.

## Roadmap

### NOW: today's run (review packet within 4–6h)
| ID | Deliverable | KRs | Owner | PR | Status |
|---|---|---|---|---|---|
| N1 | Gold-gate architecture (spec-first, world→solve→render, per-row gates, quarantine, `generators.gold_gate`, QUALITY_REPORT.md) | KR1.1, KR1.4 | Data run | #1 | [x] 3ce5867, independent re-audit pending |
| N2 | Fix BLOCKER-002 kestrel_reconcile, 003 vespera_doc_to_json, 004 vespera_tools | KR1.1 | Data run | #1 | [x] 3ce5867 (shortcuts 0/0/50%), re-audit pending |
| N3 | Migrate all families to the gold gate; support_escalation retrieval <70% | KR1.1, KR1.3 | Data run | #1 | [x] 3ce5867: 15/15 pass gold gate; multimodal gating in progress |
| N4 | Gold sets (50–100 rows/family) + importable independent checkers | KR1.2 | NZChiefy | #2 | [~] |
| N5 | Full re-audit + determinism on every family | KR1.3 | NZChiefy | #2 | [~] |
| N6 | Verified job list: promote only gold-gate families; HOLD the rest with reason | KR2.1, KR2.2 | Feldy | #3 | [~] |
| N7 | New model profiles (Qwen3 4B/8B/14B, Coder 7B; Glimmer eval-only) | KR3.1 | MadiPeni | #4 | [x] ready to merge |
| N8 | VLM training support proposal + tested PR | KR3.2 | MadiPeni | new | [ ] |
| N9 | Public gold anchors (licensed) | KR3.3 | MadiPeni | #4 | [ ] |
| N10 | Review packet: corpus inventory, QUALITY_REPORT, ranked jobs, merge order | KR4.2 | Grok Bot | #5 | [ ] |

### NEXT: this week (after William's review)
- Run base-model evals for promoted jobs; fund one training pair (default: Vespera support on Llama 3.2 3B). (KR2.3)
- Merge PR #4, then add new-model trios for passing families. (KR3.1)
- Scale passing families to Pilot+ with tiered, compositional held-out challenge sets. (KR1.1)
- Land VLM path; first page-image extraction base eval. (KR3.2)

### LATER: next cycle
- Nightly bounded routine that regenerates, gates, and refreshes the job queue for morning review.
- Continuous evaluation harness tracking value.py ledger outcomes per job.
- Expand private-knowledge domains only where the base-eval gap is proven.

## Milestone log convention
Each bot logs to `/workspace/mt-log/<bot>/MILESTONES.md` and its PR body:
`<PT time> | <roadmap ID> | <KR IDs> | <what> | <commit SHA> | <validation command → result>`
