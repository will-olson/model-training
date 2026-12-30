# Morning Brief — Model-Training Corpus Expansion Run (Wave 3)

**Updated:** 2026-12-30 05:17 PT  
**Branch / PR:** bots/data-run-20261230 — PR #1 (https://github.com/will-olson/model-training/pull/1)  
**Zero Paid Jobs Submitted:** All estimates are offline dry-run plans (uv run train jobs plan --json). William holds exclusive GO/merge authority.

## Wave 3 Scale & Deltas (vs. Wave 2 ee960d8)

| Metric | Wave 2 (ee960d8) | Wave 3 (Now) | Delta |
|---|---:|---:|---:|
| Disk footprint (out/) | 128.4 MB | **335M** | **+~204 MB** (well under 6 GB cap) |
| Total files in out/ | 5,581 | **10,177** | **+4,596** |
| Total PDFs | 1,190 | **4,790** | **+3,600** |
| Total PNGs | 778 | **1,678** | **+900** |
| High-ROI private rows | 8,697 | **19,600** (4k/400/500 x 4) | **+10,903** |
| Multi-step workflow scenarios | 200 | **1,200** (6 suites, 0 safety violations) | **+1,000** |
| Families inventoried | 17 | **25** | **+8** |

## Peer Audit & Job-Queue Reconciliation
- **Feldy queue.json bugs fixed (a/b/c):** (a) removed invalid specialize try/challenge flags and documented verified offline train eval score command; (b) Ranks 2 & 5 now use real qwen-small-doc-to-json-quick ($1.05); (c) Rank 4 now uses real mistral-reconciliation-messy-quick ($6.30).
- **NZChiefy M2 Blockers fixed (001-004):** BLOCKER-001 (vespera_support nn_ngram_3=6.60%), BLOCKER-002 (kestrel_reconcile 0 ungrounded amounts + messy prose, nn_ngram_3=0.00%), BLOCKER-003 (vespera_doc_to_json integer-floor rounding documented + messy prose, nn_ngram_3=0.00%), BLOCKER-004 (vespera_tools clarify field aligned to account_id + indirect NL horizons/negated reads/disguised mutations, nn_ngram_3=0.40%).
- **MadiPeni VLM Handoff:** out/vlm_staging/ has 600 scanned-look rotated/noisy PNGs + 600 scanned PDFs + JSON targets with DATASET_CARD.md referencing /workspace/mt-growth/MODEL_SCOUT.md.

## Ranked Paid-Job Queue (trial/20261230/queue.json, Offline-Plan Verified)

| Rank | ID | Preset | Model | Offline Max USD | Feldy Alignment |
|---:|---|---|---|---:|---|
| 1 | Q1-vespera-support-llama3b | llama-support-escalation-quick | meta-llama/Llama-3.2-3B-Instruct | $1.05 | Feldy P1 (#1 rank) |
| 2 | Q2-vespera-doc-to-json-qwen06b | qwen-small-doc-to-json-quick | Qwen/Qwen3-0.6B | $1.05 | Feldy top pick: Vespera doc schema on Qwen 0.6B |
| 3 | Q3-vespera-tools-nemotron4b | nemotron-tool-router-quick | nvidia/NVIDIA-Nemotron-Nano-4B-v1.1 | $6.3 | Feldy top pick: Vespera tools on Nemotron |
| 4 | Q4-kestrel-reconcile-mistral7b | mistral-reconciliation-messy-quick | mistralai/Mistral-7B-Instruct-v0.3 | $6.3 | Feldy top pick: Kestrel reconcile on Mistral |
| 5 | Q5-multimodal-claims-doc-to-json-qwen06b | qwen-small-doc-to-json-quick | Qwen/Qwen3-0.6B | $1.05 | Wave 3 Multimodal Document Mountain showcase |
| 6 | Q6-vlm-scanned-docs-HOLD | none | TBD (MadiPeni PR #4 / VLM proposal) | $None | HOLD until VLM recipe merges |
