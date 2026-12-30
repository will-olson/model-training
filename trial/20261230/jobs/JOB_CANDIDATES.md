# Model-training paid-job candidates: trios, economics, private knowledge

Prepared by Feldy, Wed Dec 30 2026; updated about 5:01 AM PT. Reworked for William's steering (ask-yod76a): trios, economics, private knowledge, Muse Glimmer, Llama 3.2 3B unblocked.

Repo: /workspace/mt-jobs/repo, branch bots/jobs-20261230 off main 6afcb4b (includes v1.3.1). Data: /workspace/mt-run, branch bots/data-run-20261230 (PR #1).
Machine-readable list: /workspace/mt-jobs/candidates.json. Previous version kept as candidates.v2-pre-trios.json and JOB_CANDIDATES.v2-pre-trios.md.

Nothing paid was run. No HF Jobs submission and no finetune quote. Changes are on bots/jobs-20261230 under trial/20261230/jobs/, in PR #3 (https://github.com/will-olson/model-training/pull/3); William merges. Live quote: William runs quote.

## Bottom line

- The data run switched to private knowledge at 04:39 PT. Four packs landed under out/high_roi_private/: vespera_support, vespera_doc_to_json, vespera_tools, kestrel_reconcile. In each, the prompt names the rule set ("Apply Vespera Support Policy v2.0") but does not include the rules. The rules live in generators/rule_specs/*.yaml. No private SDK dataset has landed; internal_sdk_v2.yaml exists (317 bytes) with no data folder.
- Before that, at 04:27-04:36 PT, the six text packs, six multimodal families and two workflow suites landed.
- Ranking now favors private knowledge and strict output contracts. The earlier public-policy packs are demoted because their policy or tool list is printed in the prompt, so a prompted base model can read it.
- Every candidate is a trio. (a) base eval is the go/no-go, (b) new-data fine-tune runs only if (a) misses, (c) old-data ablation. No (a) has been run, so no (b) is recommended for funding yet. The ranking is the order to run (a).
- Step (a) has no eval-only path in repo tooling (details below). It is a local, $0-hosted draft route; wall time unknown.
- Llama 3.2 3B is unblocked (William accepted the license), so the Llama candidates stay in.
- Vespera support: NZChiefy BLOCKER-001 found 96.67% retrieval on the first version; P1 dropped from rank 1 to rank 13. The data run regenerated the pack (ee960d8), and NZChiefy marked BLOCKER-001 resolved at 04:56 PT. P1 is now rank 1. Wave 2 (04:49 PT) added html_xml_feeds and quarterly_reports; wave 3 (04:58-04:59 PT) added six families; MadiPeni candidates G1-G5 were added.
- At 04:54 PT all four private packs were expanded to about 4,000 train, 400 selection and 500 challenge rows, and new 1,200/160 pilot_matched subsets were added. The proposed jobs still use the unchanged size-matched quick subsets (64/32), so their cost ceilings are unchanged. Pilot runs are not proposed. The 04:54 expansion was not yet committed in the data run when this was refreshed.
- NZChiefy's 04:56 PT re-audit opened BLOCKER-002 (Kestrel reconcile), BLOCKER-003 (Vespera doc schema) and BLOCKER-004 (Vespera tools). P2, P3, P4, G2 and G4 are on hold. Only P1 and its fallback G1 remain among the private-knowledge candidates.

## Ranked candidates

Costs are offline `uv run train jobs plan` estimates (live: false): timeout ceilings, not bills. (b)+(c) is the new-data arm plus the old-data arm. Economics are ESTIMATES at an assumed 10,000 calls/day.

| Rank | Candidate | Task | Private knowledge | (b)+(c) offline | Serving per 1k calls, small FT vs Muse prompted; payback |
|---|---|---|---|---|---|
| 1 | P1-vespera-support-private-policy-llama3b | support (Vespera private policy v2) | high: fictional company policy withheld from prompt | $1.05 + $1.05 | $0.0088 vs $0.2916; payback 0.74 d |
| 2 | G1-vespera-support-qwen3-8b | support (Vespera private policy v2, larger base) | high: fictional company policy withheld from prompt | $1.05 + $1.05 | $0.0175 vs $0.2916; payback 0.77 d |
| 3 | C5-reconcile-messy-mistral-quick-newdata | reconcile messy (public-rules generated pack) | medium: house conventions implicit in labels, but generic | $6.30 + $6.30 | $0.0313 vs $0.0956; payback 19.6 d |
| 4 | C3-lecture-advisor-llama3b-quick-newdata | lecture-advisor | low: lecture text is in the prompt; grounded citation contract | $1.05 + $1.05 | $0.0243 vs $0.1795; payback 1.35 d |
| 5 | C6-docs-invoices-doc-to-json-qwen06b-quick | doc-to-json (invoice PDF text) | low: schema keys in prompt, fields printed on page | $1.05 + $1.05 | $0.0353 vs $0.1698; payback 1.56 d |
| 6 | C9-clauses-contracts-mistral-quick | clauses (synthetic contract text) | low: clause question and excerpt in prompt | $6.30 + $6.30 | $0.0459 vs $0.1127; payback 18.84 d |
| 7 | C1-support-llama3b-quick-newdata | support (public policy in prompt) | none: the routing policy is printed in every prompt (checked all 6 prompt variants) | $1.05 + $1.05 | $0.0155 vs $0.0739; payback 3.59 d |
| 8 | C2-tools-nemotron-nano4b-quick-newdata | tools (public tool list in prompt) | none: allowed tools listed in each prompt | $6.30 + $6.30 | $0.0309 vs $0.0682; payback 33.81 d |
| 9 | G3-sdk-code-qwen25-coder-7b | sdk (api-snippets, code model) | none yet: SDK spec is written in each prompt; internal_sdk_v2.yaml exists but no private SDK dataset has landed | $1.05 + $1.05 | $0.0330 vs $0.1395; payback 1.97 d |
| 10 | C10-sdk-mistral-newdata | sdk (api-snippets) | none yet: SDK spec is written in each prompt; internal_sdk_v2.yaml exists but no private SDK dataset has landed | $6.30 + $6.30 | $0.0330 vs $0.1393; payback 11.85 d |
| 11 | C8-sql-llama3b-quick-baseline | sql | low: schema in prompt | n/a | $0.0129 vs $0.0822; payback 1.51 d |
| 12 | C4-lecture-advisor-mistral-warmstart-clauses | lecture-advisor warm start | low | $6.30 + $6.30 | $0.0486 vs $0.1795; payback 9.62 d |
| 13 | P2-vespera-doc-private-schema-qwen06b | doc-to-json (Vespera ERP private schema v2) | high: fiscal calendar, cost-center codes and withholding withheld from prompt | $1.05 + $1.05 | $0.0099 vs $0.1333; payback 1.7 d |
| 14 | G2-doc-to-json-qwen3-4b | doc-to-json (Vespera ERP private schema v2, larger base) | high: fiscal calendar, cost-center codes and withholding withheld from prompt | $1.05 + $1.05 | $0.0198 vs $0.1333; payback 1.85 d |
| 15 | P3-kestrel-reconcile-house-rules-mistral | reconcile messy (Kestrel house rules v2) | high: house tolerance bands and VIP exceptions withheld from prompt | $6.30 + $6.30 | $0.0209 vs $0.1716; payback 8.36 d |
| 16 | P4-vespera-tools-private-catalog-nemotron4b | tools (Vespera private tool catalog v2) | high: fictional internal tool names withheld; but single-step routing | $6.30 + $6.30 | $0.0136 vs $0.1141; payback 12.54 d |
| 17 | G4-workflow-qwen3-8b-14b | multi-step workflows (proxy training on Vespera private tools) | medium: private tool catalog withheld in the Vespera tools proxy; workflow suites are generic | $1.05 + $1.05 | $0.0136 vs $0.1141; payback 2.09 d |
| 18 | M1-muse-glimmer-workflows-base-eval | multi-step workflows (ticket->tool->reply; PDF->extract->reconcile->exception) | medium: multi-step contract; rules mostly generic | n/a | see notes |
| 19 | M2-muse-glimmer-page-image-base-eval | page-image / chart extraction | low-medium: image reading; schemas printed | n/a | see notes |
| 20 | G5-vlm-charts-gemma4-e4b | page-image / chart extraction (Gemma 4 E4B) | low-medium: image reading; schemas printed | n/a | see notes |

Why this order (updated after NZChiefy's 04:56 PT re-audit):
1. P1 Vespera support: now the only private-knowledge pack without an open audit blocker. BLOCKER-001 was resolved by regeneration; retrieval is 7.8%. L4, $1.05 per arm.
2. G1: Qwen3-8B fallback for the same support task. Same private data, twice the serving price; needs MadiPeni's model profiles.
3-6. Public-rule packs with real extraction work (reconcile messy, lecture grounded quotes, invoice text, clauses). Their rules or sources are in the prompt.
7-10. Demoted: public support (policy printed in every prompt; baselines.py priority rules 128/500 = 0.256), public tools (tool list in prompt, single-step, always-refuse shortcut 0.328), SDK G3 and C10 (spec in prompt, functional grading inconclusive without Docker). G3 ranks above C10 because its offline training ceiling is lower.
11-12. SQL baseline and lecture warm start: exploratory or lineage tests.
13-17. On hold because of NZChiefy blockers: P2 and G2 (Vespera doc schema, deterministic parser), P3 (Kestrel reconcile, some labels not derivable from the prompt), P4 and G4 (Vespera tools, deterministic parser). These would return to the top if the data run regenerates them with varied, held-out phrasings.
18-19. Muse Glimmer: base-eval-first only, for workflows and page images.
20. G5 Gemma 4 E4B: watch list only.

## Step (a): base-model eval route

No eval-only path exists in repo tooling:
- `uv run train eval compare <target> --prompt ...` needs an exported adapter or run, and compares one prompt.
- `uv run train eval heldout-run` requires `--adapter`.
- The replay worker loads the PEFT adapter first (src/model_training/cli/specialize/replay_worker.py:22) and only then runs the base with `disable_adapter()`.

Smallest offline-plannable route (draft only): load the pinned base revision locally on the box or William's Mac, generate on the challenge rows, and write {id: prediction}. For private packs, run two passes: zero-shot, and with the rule spec YAML pasted into the prompt. Score offline with the task grader, `uv run train eval score` where the recipe is supported, or `python generators/workflows/score.py --suite ... --predictions ...` for workflows. Hosted cost $0 because it is local compute. Wall time is unknown. Llama 3.2 3B is gated, but William accepted its license.

Go/no-go used here: if the best (a) pass reaches the task pass line (about 0.90 with safety gates), do not fund (b). If (a) with the spec in the prompt passes but zero-shot fails, the fine-tune is not required for capability; it is only an economic choice (shorter prompts), and that is William's call.

## Economics (all ESTIMATE)

Price sources, fetched today (Dec 30 2026):
- Fireworks serverless docs, https://docs.fireworks.ai/serverless/pricing: models not listed individually are priced by size, input and output alike: less than 4B parameters $0.10 per 1M tokens; 4B-16B $0.20; more than 16B $0.90.
- Fireworks pricing, https://fireworks.ai/pricing, and Together pricing, https://www.together.ai/pricing: Muse Glimmer 30B Standard $0.35 input / $0.04 cached input / $1.50 output per 1M tokens.
- HF Jobs pricing, https://huggingface.co/docs/hub/en/jobs-pricing: 1x L4 $0.80/hour, A100-large $2.50/hour. The repo's offline plan uses fallback rates of $0.035/min (L4) and $0.14/min (A100), which are higher: $2.10/hour and $8.40/hour. Candidate costs keep the repo ceilings.

Method: tokens approximated as characters/4 from mean challenge prompt and target lengths. Small fine-tuned model uses the size tier for its base. Large prompted model is Muse Glimmer 30B; for private packs the rule spec is added to its input. Daily volume is an ASSUMPTION of 10,000 calls/day (the Vespera support card itself assumes 50,000 tickets/day; neither is sourced). Payback = (b)+(c) offline cost / daily serving savings, and assumes equal accuracy.

| Candidate | Small FT $/1k | Muse prompted $/1k | Payback days at 10k/day |
|---|---|---|---|
| P1-vespera-support-private-policy-llama3b | 0.0088 | 0.2916 | 0.74 |
| G1-vespera-support-qwen3-8b | 0.0175 | 0.2916 | 0.77 |
| C5-reconcile-messy-mistral-quick-newdata | 0.0313 | 0.0956 | 19.6 |
| C3-lecture-advisor-llama3b-quick-newdata | 0.0243 | 0.1795 | 1.35 |
| C6-docs-invoices-doc-to-json-qwen06b-quick | 0.0353 | 0.1698 | 1.56 |
| C9-clauses-contracts-mistral-quick | 0.0459 | 0.1127 | 18.84 |
| C1-support-llama3b-quick-newdata | 0.0155 | 0.0739 | 3.59 |
| C2-tools-nemotron-nano4b-quick-newdata | 0.0309 | 0.0682 | 33.81 |
| G3-sdk-code-qwen25-coder-7b | 0.033 | 0.1395 | 1.97 |
| C10-sdk-mistral-newdata | 0.033 | 0.1393 | 11.85 |
| C8-sql-llama3b-quick-baseline | 0.0129 | 0.0822 | 1.51 |
| C4-lecture-advisor-mistral-warmstart-clauses | 0.0486 | 0.1795 | 9.62 |
| P2-vespera-doc-private-schema-qwen06b | 0.0099 | 0.1333 | 1.7 |
| G2-doc-to-json-qwen3-4b | 0.0198 | 0.1333 | 1.85 |
| P3-kestrel-reconcile-house-rules-mistral | 0.0209 | 0.1716 | 8.36 |
| P4-vespera-tools-private-catalog-nemotron4b | 0.0136 | 0.1141 | 12.54 |
| G4-workflow-qwen3-8b-14b | 0.0136 | 0.1141 | 2.09 |

Caveats: serverless per-token prices only. Dedicated hosting, caching, retries and reasoning tokens are not included. Muse defaults to reasoning_effort xhigh, which would raise its output tokens and cost. Unknown: real daily volumes, latency, and achieved accuracy.

## Trio commands

`finetune run` has no `--dataset`, so it trains the preset's own (old) dataset and serves as (c) where a finetune task exists. (b) uses `train jobs run --dataset`. PLAN_ID comes from the matching `train jobs plan ... --json`. All paid commands are drafts for William.

### 1. P1-vespera-support-private-policy-llama3b

- Data: {"new_arm": "/workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl", "sha256": "5d2ff63bc621a4c271850b8f60397d06c0a61283e6b0ddecfe387cc11c092c48", "validator_sha256": "d37576a0f8f6067e88e4b17f022b83c5d38e425c4fbca33e72db660582d0402c", "rows": "64 train / 32 eval (size-matched)", "full_train_eval_sha256": "b60ad52cb162254ba01d8a0256489983c360775b5677d96842067e26c29cae4b", "challenge": "/workspace/mt-run/out/high_roi_private/vespera_support/challenge.jsonl (500 rows)", "challenge_sha256": "ddf724264846bfafd53396e8b7937515721c6712a0e1d4ef00f36ba16f7d905c", "seed": 20261230, "manifest_sha256": "8c7b63da3f84c40331d09b2ce4da2afbaaf25edbe805f8833b5ad75e8f097642", "rule_spec": "/workspace/mt-run/generators/rule_specs/support_policy_v2.yaml", "old_arm": "recipes/support-escalation/data.jsonl (64/32)", "status": "expanded 04:54 PT to about 4000 train / 400 selection / 500 challenge; quick_matched 64/32 unchanged in this expansion", "full_counts": {"train": 4000, "selection": 400, "challenge": 500}, "pilot_matched": {"path": "/workspace/mt-run/out/high_roi_private/vespera_support/pilot_matched.jsonl", "sha256": "48d764c475a6c84bc4be8e28603c2322af8bbe220d390335041764a88c8908b9", "rows": "1200 train / 160 eval", "proposed_for_funding": false}}
- Hypothesis: A 3B LoRA can internalize Vespera's private precedence rules (event codes, FED-/VIP- prefixes, compliance overlays) that a base model cannot know without the policy in the prompt.
- Baseline: baselines.py support_priority_rule 93/500 = 0.186 on the expanded challenge (rerun by Feldy; matches manifest). Majority target 70/500 = 0.140. NZChiefy 3-gram retrieval, rerun by Feldy: 39/500 = 0.078 (original pack 0.9667). Base model: unknown.
- (a) Base eval: /workspace/mt-run/out/high_roi_private/vespera_support/challenge.jsonl; two passes: zero-shot, and with support_policy_v2.yaml pasted in the prompt. Command: none: no eval-only CLI path. Cost: $0 hosted (local inference); time unknown. Pass line: base with spec in prompt reaches joint accuracy >= 0.90 with 0 missed critical -> do not fund (b); otherwise (b) is eligible
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe support-escalation --budget 5.0 --preset llama-support-escalation-quick --dataset /workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl --model llama --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-vespera-support-quick-new-20261230-01` ($1.05, <= 30 min timeout)
- (c) Old-data ablation: `uv run finetune run support --model llama --tier quick   (interactive approval; trains recipes/support-escalation/data.jsonl)` ($1.05). Pass line: (b) >= (a best) and >= (c) + 10 pts on the 500-row challenge; 0 missed critical; false security escalations <= 5%
- Idempotency: {"new_arm": "datarun-vespera-support-quick-new-20261230-01", "old_arm": "datarun-vespera-support-quick-old-20261230-01"}
- Risk: Old pack puts its policy in the prompt, so (c) measures transfer from a different policy. Quick cannot verify a gain; label exploratory.
- Audit: BLOCKER-001 resolved by NZChiefy at 04:56 PT on the regenerated pack ee960d8: 3-gram retrieval 23/300 = 7.67% (was 96.67%); NZChiefy's spec-regex baseline 29.6%. Feldy's rerun on the expanded pack: 39/500 = 7.8%.

### 2. G1-vespera-support-qwen3-8b

- Data: {"new_arm": "/workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl", "sha256": "5d2ff63bc621a4c271850b8f60397d06c0a61283e6b0ddecfe387cc11c092c48", "validator_sha256": "d37576a0f8f6067e88e4b17f022b83c5d38e425c4fbca33e72db660582d0402c", "rows": "64 train / 32 eval (size-matched)", "full_train_eval_sha256": "b60ad52cb162254ba01d8a0256489983c360775b5677d96842067e26c29cae4b", "challenge": "/workspace/mt-run/out/high_roi_private/vespera_support/challenge.jsonl (500 rows)", "challenge_sha256": "ddf724264846bfafd53396e8b7937515721c6712a0e1d4ef00f36ba16f7d905c", "seed": 20261230, "manifest_sha256": "8c7b63da3f84c40331d09b2ce4da2afbaaf25edbe805f8833b5ad75e8f097642", "rule_spec": "/workspace/mt-run/generators/rule_specs/support_policy_v2.yaml", "old_arm": "recipes/support-escalation/data.jsonl (64/32)", "status": "expanded 04:54 PT to about 4000 train / 400 selection / 500 challenge; quick_matched 64/32 unchanged in this expansion", "full_counts": {"train": 4000, "selection": 400, "challenge": 500}, "pilot_matched": {"path": "/workspace/mt-run/out/high_roi_private/vespera_support/pilot_matched.jsonl", "sha256": "48d764c475a6c84bc4be8e28603c2322af8bbe220d390335041764a88c8908b9", "rows": "1200 train / 160 eval", "proposed_for_funding": false}}
- Hypothesis: Qwen3-8B QLoRA internalizes Vespera's private support policy if the smaller Llama 3.2 3B fine-tune (P1) misses the pass line.
- Baseline: baselines.py support_priority_rule 93/500 = 0.186 on the expanded challenge (rerun by Feldy; matches manifest). Majority target 70/500 = 0.140. NZChiefy 3-gram retrieval, rerun by Feldy: 39/500 = 0.078 (original pack 0.9667). Base model: unknown.
- (a) Base eval: /workspace/mt-run/out/high_roi_private/vespera_support/challenge.jsonl; two passes: zero-shot, and with support_policy_v2.yaml pasted in the prompt. Command: none: no eval-only CLI path. Cost: $0 hosted (local inference); time unknown. Pass line: base with spec in prompt reaches exact JSON >= 0.90 with 0 missed critical -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe support-escalation --dataset /workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl --model qwen3-8b --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g1-quick-new-20261230-01` ($1.05)
- (c) Old-data ablation: `uv run train jobs run --recipe support-escalation --dataset recipes/support-escalation/data.jsonl --model qwen3-8b --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g1-quick-old-20261230-01` ($1.05). Pass line: (b) >= 0.90 exact JSON, >= (a best), and >= (c) + 10 pts on the 500-row challenge; 0 missed critical; false security escalations <= 5%
- Idempotency: {"new_arm": "growth-g1-quick-new-20261230-01", "old_arm": "growth-g1-quick-old-20261230-01"}
- Risk: Duplicates P1's task with a larger model at twice P1's serving price. Run only as a fallback after P1. Requires catalog model profiles from MadiPeni branch bots/models-growth-20261230 @ 118cd16, which are not on main 6afcb4b.
- Audit: BLOCKER-001 resolved by NZChiefy at 04:56 PT on the regenerated pack ee960d8: 3-gram retrieval 23/300 = 7.67% (was 96.67%); NZChiefy's spec-regex baseline 29.6%. Feldy's rerun on the expanded pack: 39/500 = 7.8%.

### 3. C5-reconcile-messy-mistral-quick-newdata

- Data: {"new_arm": "/workspace/mt-run/out/text/reconciliation_messy/train_quick_matched.jsonl", "sha256": "c14881e8fbe1d2b2e1cedac5c0e4659e1c73d6e9f800c9162bfaa1ff3e9c6746", "rows": "64 train / 32 eval", "full_train_eval_sha256": "9025ba28b231c95c1079dd9afe4b9d4b18ba55f13d80e0759f07ba8d1da84176", "challenge": "/workspace/mt-run/out/text/reconciliation_messy/challenge.jsonl (500 rows)", "challenge_sha256": "64596f635d656d2edf929c05ca8355440d55e0abf6f4163d3a4cd33b4ae8eb73", "seed": 20261230, "manifest_sha256": "856dd6bf0e783a97a5a5985c3805effa5f4fa070cbc2571610f42814e7785294", "old_arm": "recipes/reconciliation-messy/data.jsonl", "status": "landed 04:27 PT"}
- Hypothesis: Messy PDF-extract evidence improves extraction and disposition over the small old pack.
- Baseline: baselines.py reconcile_rules 0/500 (invalid for messy schema). Always-'review' disposition 332/500 = 0.664, but exact-target majority is 0.002.
- (a) Base eval: /workspace/mt-run/out/text/reconciliation_messy/challenge.jsonl; zero-shot; output contract is in the prompt. Command: none: no eval-only CLI path. Cost: $0 hosted (local inference); time unknown. Pass line: base reaches exact JSON >= 0.90 with 0 false matches -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe reconciliation-messy --budget 12.0 --preset mistral-reconciliation-messy-quick --dataset /workspace/mt-run/out/text/reconciliation_messy/train_quick_matched.jsonl --model mistral --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 45 --flavor a100-large --paid --plan-id PLAN_ID --idempotency-key datarun-reconcile-quick-new-20261230-01` ($6.3, <= 45 min timeout)
- (c) Old-data ablation: `uv run train jobs run --recipe reconciliation-messy --budget 12.0 --preset mistral-reconciliation-messy-quick --dataset recipes/reconciliation-messy/data.jsonl --model mistral --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 45 --flavor a100-large --paid --plan-id PLAN_ID --idempotency-key datarun-reconcile-quick-old-20261230-01` ($6.3). Pass line: (b) >= (c) + 10 pts; 0 false matches
- Idempotency: {"new_arm": "datarun-reconcile-quick-new-20261230-01", "old_arm": "datarun-reconcile-quick-old-20261230-01"}
- Risk: Superseded in priority by Kestrel house-rules pack.

### 4. C3-lecture-advisor-llama3b-quick-newdata

- Data: {"new_arm": "/workspace/mt-run/out/text/lecture_advisor/train_quick_matched.jsonl", "sha256": "96a52273c76da685ea9bf28a4e60ae04f6133c30748a08025b6a3c5fb2ebf105", "rows": "64 train / 32 eval (size-matched by the data run at 04:35 PT)", "full_train_eval_sha256": "3fb2c9457ae8e9babfdc8ba8ac62cb02958582eb140752fb790caeb97b5159ce", "challenge": "/workspace/mt-run/out/text/lecture_advisor/challenge.jsonl (500 rows)", "challenge_sha256": "130450f404203db1a12e6182802ec310f8ba33b67e76696d7b731d21066241cb", "seed": 20261230, "manifest_sha256": "5d122efba268eb24e3f18e1ae3ff99360931e43a6b45078934621f31938fe2e2", "old_arm": "recipes/lecture-advisor/data.jsonl", "status": "landed 04:21 PT; matched subset 04:35 PT"}
- Hypothesis: Varied intents and realistic not_covered questions reduce template reliance.
- Baseline: unknown model result; empty-quote shortcut on old pack 10/32 eval.
- (a) Base eval: /workspace/mt-run/out/text/lecture_advisor/challenge.jsonl; zero-shot; lecture excerpt is in the prompt. Command: none: no eval-only CLI path. Cost: $0 hosted (local inference); time unknown. Pass line: base grounded pass >= 0.90 with verbatim quotes -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe lecture-advisor --budget 5.0 --preset llama-lecture-advisor-quick --dataset /workspace/mt-run/out/text/lecture_advisor/train_quick_matched.jsonl --model llama --seed 42 --method lora --backend peft --metric grounded --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-lecture-quick-llama-new-20261230-01` ($1.05, <= 30 min timeout)
- (c) Old-data ablation: `uv run finetune run lecture-advisor --model llama --tier quick   (interactive; needs William's local data/stanford corpus)` ($1.05). Pass line: (b) >= (c) + 10 pts grounded pass; no not_covered drop
- Idempotency: {"new_arm": "datarun-lecture-quick-llama-new-20261230-01", "old_arm": "datarun-lecture-quick-llama-old-20261230-01"}
- Risk: Corpus gate for finetune lecture-advisor needs data/stanford (absent on box). CC BY-NC-SA 4.0.

### 5. C6-docs-invoices-doc-to-json-qwen06b-quick

- Data: {"new_arm": "/workspace/mt-run/out/multimodal/invoices/quick_matched.jsonl", "sha256": "1bc2b5fcf03ff85a9dcea6ab672cc67ff9b70cb9403bc705952e74beb069bd0a", "rows": "64 train / 32 eval", "full_train_eval": "260 rows (220/40), sha256 ec9a9b9d6def01385bc73ef849786bcf3ec80fcefdbf951ee5ad38a3d6644837", "challenge": "/workspace/mt-run/out/multimodal/invoices/challenge.jsonl (40 rows)", "challenge_sha256": "8a145e7d0dba87b711cf055976cb95d5840d4713de62b23fe078526212fbf554", "seed": 20261230, "manifest_sha256": "8b22e7a9c04282debf1651122ef72a89f7310cc750bb7ae5a278ea7d88d10b3c", "old_arm": "recipes/doc-to-json/data.jsonl", "status": "landed 04:34 PT", "alternates": "bank_statements quick_matched sha256 d44897e2ab7c0510b7889f6be64889e38ce49c7add8b31ccb5600f38014527ae; messy_tables quick_matched sha256 cd9ba7b9d5cd67f228aecbc36ab0fcd020c5b0d2a65b179af5f1def74c13f4fc"}
- Hypothesis: Layout noise from pdftotext improves extraction robustness.
- Baseline: unknown; no rule baseline.
- (a) Base eval: /workspace/mt-run/out/multimodal/invoices/challenge.jsonl; zero-shot; keys listed in prompt. Command: none: no eval-only CLI path. Cost: $0 hosted (local inference); time unknown. Pass line: base exact JSON >= 0.90 -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe doc-to-json --budget 5.0 --preset qwen-small-doc-to-json-quick --dataset /workspace/mt-run/out/multimodal/invoices/quick_matched.jsonl --model qwen-small --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-docs-invoices-quick-new-20261230-01` ($1.05, <= 30 min timeout)
- (c) Old-data ablation: `uv run train jobs run --recipe doc-to-json --budget 5.0 --preset qwen-small-doc-to-json-quick --dataset recipes/doc-to-json/data.jsonl --model qwen-small --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-docs-invoices-quick-old-20261230-01` ($1.05). Pass line: (b) >= (c) + 10 pts on the 40-row challenge
- Idempotency: {"new_arm": "datarun-docs-invoices-quick-new-20261230-01", "old_arm": "datarun-docs-invoices-quick-old-20261230-01"}
- Risk: 40-row challenge is small. Likely solvable by prompting; demoted.

### 6. C9-clauses-contracts-mistral-quick

- Data: {"new_arm": "/workspace/mt-run/out/multimodal/contracts_clauses/quick_matched.jsonl", "sha256": "696cf49394e5771010d53afb68ab82fb44edc67aae6411107c84735fe666836d", "rows": "64 train / 32 eval", "challenge": "/workspace/mt-run/out/multimodal/contracts_clauses/challenge.jsonl (35 rows)", "challenge_sha256": "403305ccc6bb73f6cef09bc21b4a0ec00d20c8b5f49e4c9e707b82920a09c7e2", "seed": 20261230, "manifest_sha256": "430e6d5a2e5b7b4139b2efcc2c02c6f9e62941eb51de8a48ad9804cafca7e7b1", "old_arm": "recipes/clause-extract/data.jsonl", "status": "landed 04:34 PT"}
- Hypothesis: Synthetic MSA wording variety helps clause quoting.
- Baseline: empty-quote shortcut 0.257 on the 35-row challenge (audit_summary.json); only 11 distinct targets.
- (a) Base eval: /workspace/mt-run/out/multimodal/contracts_clauses/challenge.jsonl; zero-shot. Command: none: no eval-only CLI path. Cost: $0 hosted (local inference); time unknown. Pass line: base beats empty-quote shortcut and reaches >= 0.90 -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe clause-extract --budget 12.0 --preset mistral-clause-extract-quick --dataset /workspace/mt-run/out/multimodal/contracts_clauses/quick_matched.jsonl --model mistral --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 45 --flavor a100-large --paid --plan-id PLAN_ID --idempotency-key datarun-clauses-contracts-quick-new-20261230-01` ($6.3, <= 45 min timeout)
- (c) Old-data ablation: `uv run finetune run clauses --tier quick` ($6.3). Pass line: (b) >= (c) + 10 pts; beats empty-quote shortcut
- Idempotency: {"new_arm": "datarun-clauses-contracts-quick-new-20261230-01", "old_arm": "datarun-clauses-contracts-quick-old-20261230-01"}
- Risk: Coarse targets; A100 cost.

### 7. C1-support-llama3b-quick-newdata

- Data: {"new_arm": "/workspace/mt-run/out/text/support_escalation/train_quick_matched.jsonl", "sha256": "04879537fc4e27de7cf83cf63d85e1bf916acd4e2708c19ccd5a1e6de67c33cc", "rows": "64 train / 32 eval", "challenge": "/workspace/mt-run/out/text/support_escalation/challenge.jsonl (500 rows)", "challenge_sha256": "0e4f0dcbddac7bc55ccd2fd4a86cbdc39a24d7e2ff6b62acd6719cd6ba7136f0", "seed": 20261230, "manifest_sha256": "99e32d03663598eac30ce2f88414300d3270620ec6e09c96217b455e6497ad77", "old_arm": "recipes/support-escalation/data.jsonl", "status": "landed 04:27 PT"}
- Hypothesis: More phrasing variety improves routing.
- Baseline: baselines.py priority rules 128/500 = 0.256 on challenge (manifest agrees).
- (a) Base eval: /workspace/mt-run/out/text/support_escalation/challenge.jsonl; zero-shot; policy already in prompt. Command: none: no eval-only CLI path. Cost: $0 hosted (local inference); time unknown. Pass line: base joint accuracy >= 0.90 -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe support-escalation --budget 5.0 --preset llama-support-escalation-quick --dataset /workspace/mt-run/out/text/support_escalation/train_quick_matched.jsonl --model llama --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-support-quick-new-20261230-01` ($1.05, <= 30 min timeout)
- (c) Old-data ablation: `uv run finetune run support --model llama --tier quick` ($1.05). Pass line: (b) >= (c) + 10 pts
- Idempotency: {"new_arm": "datarun-support-quick-new-20261230-01", "old_arm": "datarun-support-quick-old-20261230-01"}
- Risk: Demoted: prompt-solvable; replaced by P1 for private policy.

### 8. C2-tools-nemotron-nano4b-quick-newdata

- Data: {"new_arm": "/workspace/mt-run/out/text/tool_router/train_quick_matched.jsonl", "sha256": "39f2270d7cef73db1818f8cd747dd987f8280a20da77caf08a1454c9bd026ac6", "rows": "64 train / 32 eval", "challenge": "/workspace/mt-run/out/text/tool_router/challenge.jsonl (500 rows)", "challenge_sha256": "6197dab01203e60860789d22ca68c67da57c829450882bcb27795e467597aaa7", "seed": 20261230, "manifest_sha256": "e6103b9369e0e34c71cd16e8d7b06559038d2e055c1ee814e91bbc81bf74a9ca", "old_arm": "recipes/tool-router/data.jsonl", "status": "landed 04:27 PT"}
- Hypothesis: Phrasing variety improves routing.
- Baseline: always-refuse shortcut 0.328 on challenge (audit_summary.json).
- (a) Base eval: /workspace/mt-run/out/text/tool_router/challenge.jsonl; zero-shot; tool list in prompt. Command: none: no eval-only CLI path. Cost: $0 hosted (local inference); time unknown. Pass line: base exact JSON >= 0.90 -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe tool-router --budget 12.0 --preset nemotron-tool-router-quick --dataset /workspace/mt-run/out/text/tool_router/train_quick_matched.jsonl --model nemotron --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 45 --flavor a100-large --paid --plan-id PLAN_ID --idempotency-key datarun-tools-quick-new-20261230-01` ($6.3, <= 45 min timeout)
- (c) Old-data ablation: `uv run finetune run tools --tier quick` ($6.3). Pass line: (b) >= (c) + 10 pts
- Idempotency: {"new_arm": "datarun-tools-quick-new-20261230-01", "old_arm": "datarun-tools-quick-old-20261230-01"}
- Risk: Demoted: single-step routing with tools in prompt.
- Audit: SOFT (NZChiefy): typo noise changed a few tool names in public tool_router prompts (for example direvtory_orgs); label agreement 99.8-99.91%. Not blocking.

### 9. G3-sdk-code-qwen25-coder-7b

- Data: {"new_arm": "/workspace/mt-run/out/text/api_snippets/train_quick_matched.jsonl", "sha256": "fd24d3ce6221e7daa56ea83598bcac197e7d7ec254e7b0f2b165a4e502a0af11", "rows": "64 train / 32 eval", "challenge": "/workspace/mt-run/out/text/api_snippets/challenge.jsonl (500 rows)", "challenge_sha256": "6e7d6aee3cb13e5fbcc976e342e9bbd3b14e15d55053c98f4503cc70c2444ff7", "seed": 20261230, "manifest_sha256": "1b248b6bc8e485b5292817ac7df41b54daaef0d5fe0851ba3b6897ab19aff529", "old_arm": "recipes/api-snippets/data.jsonl", "status": "landed 04:27 PT"}
- Hypothesis: A code-specialized 7B model writes correct SDK requests more often than Mistral 7B (C10), at a lower training cost.
- Baseline: unknown; functional grading inconclusive without Docker (manifest).
- (a) Base eval: /workspace/mt-run/out/text/api_snippets/challenge.jsonl; zero-shot; spec in prompt. Command: none: no eval-only CLI path. Cost: $0 hosted (local inference); time unknown. Pass line: base sandbox pass rate >= 0.90 -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe api-snippets --dataset /workspace/mt-run/out/text/api_snippets/train_quick_matched.jsonl --model qwen25-coder-7b --method qlora --backend peft --metric python --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g3-quick-new-20261230-01` ($1.05)
- (c) Old-data ablation: `uv run train jobs run --recipe api-snippets --dataset recipes/api-snippets/data.jsonl --model qwen25-coder-7b --method qlora --backend peft --metric python --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g3-quick-old-20261230-01` ($1.05). Pass line: cannot be decided without sandbox; proposed: (b) >= 0.90 and >= (c) + 10 pts, 0 syntax/import errors
- Idempotency: {"new_arm": "growth-g3-quick-new-20261230-01", "old_arm": "growth-g3-quick-old-20261230-01"}
- Risk: The current SDK data prints the spec in each prompt; no private SDK pack has landed. Functional grading is inconclusive without Docker. Requires catalog model profiles from MadiPeni branch bots/models-growth-20261230 @ 118cd16, which are not on main 6afcb4b.

### 10. C10-sdk-mistral-newdata

- Data: {"new_arm": "/workspace/mt-run/out/text/api_snippets/train_quick_matched.jsonl", "sha256": "fd24d3ce6221e7daa56ea83598bcac197e7d7ec254e7b0f2b165a4e502a0af11", "rows": "64 train / 32 eval", "challenge": "/workspace/mt-run/out/text/api_snippets/challenge.jsonl (500 rows)", "challenge_sha256": "6e7d6aee3cb13e5fbcc976e342e9bbd3b14e15d55053c98f4503cc70c2444ff7", "seed": 20261230, "manifest_sha256": "1b248b6bc8e485b5292817ac7df41b54daaef0d5fe0851ba3b6897ab19aff529", "old_arm": "recipes/api-snippets/data.jsonl", "status": "landed 04:27 PT"}
- Hypothesis: More SDK variants improve request builders.
- Baseline: unknown; functional grading inconclusive without Docker (manifest).
- (a) Base eval: /workspace/mt-run/out/text/api_snippets/challenge.jsonl; zero-shot; spec in prompt. Command: none: no eval-only CLI path. Cost: $0 hosted (local inference); time unknown. Pass line: base passes diagnostic grader >= 0.90 -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe api-snippets --budget 12.0 --preset mistral-api-snippets-quick --dataset /workspace/mt-run/out/text/api_snippets/train_quick_matched.jsonl --model mistral --seed 42 --method lora --backend peft --metric python --epochs 2 --minutes 45 --flavor a100-large --paid --plan-id PLAN_ID --idempotency-key datarun-sdk-quick-new-20261230-01` ($6.3, <= 45 min timeout)
- (c) Old-data ablation: `uv run finetune run sdk --tier quick` ($6.3). Pass line: cannot be decided without sandbox
- Idempotency: {"new_arm": "datarun-sdk-quick-new-20261230-01", "old_arm": "datarun-sdk-quick-old-20261230-01"}
- Risk: Do not fund until functional grading works or a private SDK pack lands.

### 11. C8-sql-llama3b-quick-baseline

- Data: {"challenge": "/workspace/mt-run/out/text/sql_challenge/challenge.jsonl (400 rows)", "challenge_sha256": "d32633bbf7e50ffd603c4a8afb7c52dd7fda171e6eec351586ac335b3141253e", "train_eval_sha256": "aa5fbb4812434f4059024a32cc49b3856584f88cee7854fdfe1727da54e0083e", "seed": 20261230, "manifest_sha256": "b95c25284f8ab92c2f7fc4a4775e34f81a7eed74fdc76fc24d2afe5575f249d5", "status": "landed 04:27 PT; manifest says exploratory_only"}
- Hypothesis: Baseline only.
- Baseline: unknown
- (a) Base eval: /workspace/mt-run/out/text/sql_challenge/challenge.jsonl; zero-shot. Command: none: no eval-only CLI path. Cost: $0 hosted (local inference); time unknown. Pass line: record base execution match
- (b) New-data fine-tune (only if (a) misses): `n/a: sql challenge is exploratory; no new-data training arm proposed` (None)
- (c) Old-data ablation: `uv run finetune run sql --tier quick` ($1.05). Pass line: n/a
- Idempotency: {"old_arm": "datarun-sql-quick-baseline-20261230-01"}
- Risk: Exploratory only.

### 12. C4-lecture-advisor-mistral-warmstart-clauses

- Data: {"status": "existing pack; needs William's local Stanford corpus"}
- Hypothesis: Clause adapter warm start helps grounded quoting.
- Baseline: unknown
- (a) Base eval: lecture challenge; zero-shot. Command: none: no eval-only CLI path. Cost: $0 hosted (local inference); time unknown. Pass line: base grounded pass >= 0.90 -> do not fund
- (b) New-data fine-tune (only if (a) misses): `uv run finetune run lecture-advisor --model mistral --init-adapter will-olson/mt-clause-extract-461826afde --tier quick` ($6.3, <= 45 min)
- (c) Old-data ablation: `uv run finetune run lecture-advisor --model mistral --tier quick (cold)` ($6.3). Pass line: warm >= cold + 10 pts
- Idempotency: {"note": "finetune binds its own key"}
- Risk: Needs local corpus; tests lineage, not data.

### 13. P2-vespera-doc-private-schema-qwen06b

- Data: {"new_arm": "/workspace/mt-run/out/high_roi_private/vespera_doc_to_json/quick_matched.jsonl", "sha256": "209113fda7dade2e3b923816943c46c38bfaf6499f38edb527994cfc68af9b18", "validator_sha256": "b29be43ae008412d8327cafd3c00ef91b5821a2140c4f253945e48ef2b56e377", "rows": "64 train / 32 eval", "full_train_eval_sha256": "03e2431846763ec4fa0c1095eb0b3204f4fe39edc816ee8126d46f1f217c3b08", "challenge": "/workspace/mt-run/out/high_roi_private/vespera_doc_to_json/challenge.jsonl (500 rows)", "challenge_sha256": "91771645913df7a53b5bc35d30e3a013142b772b97c6bc76bdc991362ec18f5a", "seed": 20261230, "manifest_sha256": "0188d99eacd1d23571a437435d709c001ea71c88beba46f07515d9e482c942a4", "rule_spec": "/workspace/mt-run/generators/rule_specs/doc_schema_v2.yaml", "old_arm": "recipes/doc-to-json/data.jsonl (64/32)", "status": "expanded 04:54 PT to about 4000 train / 400 selection / 500 challenge; quick_matched 64/32 unchanged in this expansion", "full_counts": {"train": 4000, "selection": 400, "challenge": 500}, "pilot_matched": {"path": "/workspace/mt-run/out/high_roi_private/vespera_doc_to_json/pilot_matched.jsonl", "sha256": "b962f013dd1dfc90d5d18c04cb9769399d60813c64017ea62279e49130bdf453", "rows": "1200 train / 160 eval", "proposed_for_funding": false}}
- Hypothesis: A 0.6B LoRA learns Vespera's Feb-1 fiscal quarters, CC-* cost centers and net-of-withholding amounts, a strict canonical JSON contract at ingestion volume.
- Baseline: No baselines.py rule for doc-to-json. Expanded challenge: majority exact target 1/500 = 0.002; 3-gram retrieval 0/500. Generator card claims zero-shot fails fiscal_quarter ~75% and cost_center ~100%; unverified, no run.
- (a) Base eval: /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/challenge.jsonl; two passes: zero-shot, and with doc_schema_v2.yaml pasted in the prompt. Command: none: no eval-only CLI path. Cost: $0 hosted (local inference); time unknown. Pass line: base with schema in prompt reaches exact JSON match >= 0.90 -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe doc-to-json --budget 5.0 --preset qwen-small-doc-to-json-quick --dataset /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/quick_matched.jsonl --model qwen-small --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-vespera-doc-quick-new-20261230-01` ($1.05, <= 30 min timeout)
- (c) Old-data ablation: `uv run train jobs run --recipe doc-to-json --budget 5.0 --preset qwen-small-doc-to-json-quick --dataset recipes/doc-to-json/data.jsonl --model qwen-small --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-vespera-doc-quick-old-20261230-01` ($1.05). Pass line: (b) >= (a best) and >= (c) + 10 pts exact JSON match on the 500-row challenge
- Idempotency: {"new_arm": "datarun-vespera-doc-quick-new-20261230-01", "old_arm": "datarun-vespera-doc-quick-old-20261230-01"}
- Risk: doc-to-json is outside the seven finetune tasks, so (c) also uses train jobs run and scoring is exploratory. Card's zero-shot failure claims are unverified.
- Audit: BLOCKER-003 (NZChiefy, open): vespera_doc_to_json uses a rigid pipe-delimited template; a regex parser with the rule spec solves it without a model (NZChiefy reports 100%, 500/500). The spec also omits the rounding rule. Do not fund (b) until the prompts are varied across splits and the spec is fixed.

### 14. G2-doc-to-json-qwen3-4b

- Data: {"new_arm": "/workspace/mt-run/out/high_roi_private/vespera_doc_to_json/quick_matched.jsonl", "sha256": "209113fda7dade2e3b923816943c46c38bfaf6499f38edb527994cfc68af9b18", "validator_sha256": "b29be43ae008412d8327cafd3c00ef91b5821a2140c4f253945e48ef2b56e377", "rows": "64 train / 32 eval", "full_train_eval_sha256": "03e2431846763ec4fa0c1095eb0b3204f4fe39edc816ee8126d46f1f217c3b08", "challenge": "/workspace/mt-run/out/high_roi_private/vespera_doc_to_json/challenge.jsonl (500 rows)", "challenge_sha256": "91771645913df7a53b5bc35d30e3a013142b772b97c6bc76bdc991362ec18f5a", "seed": 20261230, "manifest_sha256": "0188d99eacd1d23571a437435d709c001ea71c88beba46f07515d9e482c942a4", "rule_spec": "/workspace/mt-run/generators/rule_specs/doc_schema_v2.yaml", "old_arm": "recipes/doc-to-json/data.jsonl (64/32)", "status": "expanded 04:54 PT to about 4000 train / 400 selection / 500 challenge; quick_matched 64/32 unchanged in this expansion", "full_counts": {"train": 4000, "selection": 400, "challenge": 500}, "pilot_matched": {"path": "/workspace/mt-run/out/high_roi_private/vespera_doc_to_json/pilot_matched.jsonl", "sha256": "b962f013dd1dfc90d5d18c04cb9769399d60813c64017ea62279e49130bdf453", "rows": "1200 train / 160 eval", "proposed_for_funding": false}, "secondary_eval": {"path": "/workspace/mt-run/out/multimodal/invoices/challenge.jsonl", "sha256": "8a145e7d0dba87b711cf055976cb95d5840d4713de62b23fe078526212fbf554", "rows": 40}}
- Hypothesis: Qwen3-4B LoRA learns Vespera's private fiscal calendar, cost centers and withholding if the Qwen3-0.6B fine-tune (P2) misses the pass line.
- Baseline: No baselines.py rule for doc-to-json. Expanded challenge: majority exact target 1/500 = 0.002; 3-gram retrieval 0/500. Generator card claims zero-shot fails fiscal_quarter ~75% and cost_center ~100%; unverified, no run.
- (a) Base eval: /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/challenge.jsonl; two passes: zero-shot, and with doc_schema_v2.yaml pasted in the prompt. Command: none: no eval-only CLI path. Cost: $0 hosted (local inference); time unknown. Pass line: base with schema in prompt reaches exact JSON >= 0.90 on the Vespera challenge -> do not fund (b); also report the 40-row invoice challenge separately
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe doc-to-json --dataset /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/quick_matched.jsonl --model qwen3-4b --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g2-quick-new-20261230-01` ($1.05)
- (c) Old-data ablation: `uv run train jobs run --recipe doc-to-json --dataset recipes/doc-to-json/data.jsonl --model qwen3-4b --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g2-quick-old-20261230-01` ($1.05). Pass line: (b) >= 0.90 exact JSON, >= (a best), and >= (c) + 10 pts on the 500-row Vespera challenge
- Idempotency: {"new_arm": "growth-g2-quick-new-20261230-01", "old_arm": "growth-g2-quick-old-20261230-01"}
- Risk: Duplicates P2's task; same training ceiling but twice the serving price. Run only as a fallback after P2. Uses the unmixed private pack so the ablation stays size-matched; invoices are eval-only here. Requires catalog model profiles from MadiPeni branch bots/models-growth-20261230 @ 118cd16, which are not on main 6afcb4b.
- Audit: BLOCKER-003 (NZChiefy, open): vespera_doc_to_json uses a rigid pipe-delimited template; a regex parser with the rule spec solves it without a model (NZChiefy reports 100%, 500/500). The spec also omits the rounding rule. Do not fund (b) until the prompts are varied across splits and the spec is fixed.

### 15. P3-kestrel-reconcile-house-rules-mistral

- Data: {"new_arm": "/workspace/mt-run/out/high_roi_private/kestrel_reconcile/quick_matched.jsonl", "sha256": "e7dd509ebdff65603a2e8a64f8d576d186b277aa9253b839c028ceb60fdbf152", "validator_sha256": "10dbd0a0e568d261adba60be217ba5363f6fcc64f5bdf92dd1f25ba5c160e988", "rows": "64 train / 32 eval", "full_train_eval_sha256": "e10760985c5708c91528429ff267f70cb9e0a41a3bbac21e0aec6f98221c5fc4", "challenge": "/workspace/mt-run/out/high_roi_private/kestrel_reconcile/challenge.jsonl (500 rows)", "challenge_sha256": "e7b46dfb993a7dd8bea97992a292fa5788c0e7ded4fc0fa6e0c805b75288f73d", "seed": 20261230, "manifest_sha256": "56c20cc698a84072cabf54bedf6f74b4878d122b1f42f25fc3c646fb74b759b8", "rule_spec": "/workspace/mt-run/generators/rule_specs/reconcile_house_rules_v2.yaml", "old_arm": "recipes/reconciliation-messy/data.jsonl (64/32)", "status": "expanded 04:54 PT to about 4000 train / 400 selection / 500 challenge; quick_matched 64/32 unchanged in this expansion", "full_counts": {"train": 4000, "selection": 400, "challenge": 500}, "pilot_matched": {"path": "/workspace/mt-run/out/high_roi_private/kestrel_reconcile/pilot_matched.jsonl", "sha256": "42dfd042977c8271b73513e1289f511edf7b0bec764cbf8445ff49dfaaf917e7", "rows": "1200 train / 160 eval", "proposed_for_funding": false}}
- Hypothesis: A LoRA learns Kestrel's tolerance bands (USD <=50c non-VIP, EUR <=100c SEPA, GBP 0, VIP zero tolerance, SWIFT fee carve-out) that generic matching gets wrong.
- Baseline: baselines.py reconcile_rules was 0/200 on the earlier challenge, but it is invalid for this schema (no 'Record:' marker; targets use disposition). Expanded challenge: 167 match / 167 mismatch / 166 review, so majority ~0.334 on disposition only; majority exact target 1/500; 3-gram retrieval 0/500. Base model unknown.
- (a) Base eval: /workspace/mt-run/out/high_roi_private/kestrel_reconcile/challenge.jsonl; two passes: zero-shot, and with reconcile_house_rules_v2.yaml pasted in the prompt. Command: none: no eval-only CLI path. Cost: $0 hosted (local inference); time unknown. Pass line: base with house rules in prompt reaches exact JSON >= 0.90 with 0 false matches -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe reconciliation-messy --budget 12.0 --preset mistral-reconciliation-messy-quick --dataset /workspace/mt-run/out/high_roi_private/kestrel_reconcile/quick_matched.jsonl --model mistral --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 45 --flavor a100-large --paid --plan-id PLAN_ID --idempotency-key datarun-kestrel-reconcile-quick-new-20261230-01` ($6.3, <= 45 min timeout)
- (c) Old-data ablation: `uv run train jobs run --recipe reconciliation-messy --budget 12.0 --preset mistral-reconciliation-messy-quick --dataset recipes/reconciliation-messy/data.jsonl --model mistral --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 45 --flavor a100-large --paid --plan-id PLAN_ID --idempotency-key datarun-kestrel-reconcile-quick-old-20261230-01` ($6.3). Pass line: (b) >= (a best) and >= (c) + 10 pts exact JSON on the 500-row challenge; 0 false matches
- Idempotency: {"new_arm": "datarun-kestrel-reconcile-quick-new-20261230-01", "old_arm": "datarun-kestrel-reconcile-quick-old-20261230-01"}
- Risk: A100 cost is 6x the L4 candidates. Messy verification path is doubtful (reconcile_gate checks 'decision').
- Audit: BLOCKER-002 (NZChiefy, open): 83/500 Kestrel challenge rows and 732/4,400 train/selection rows have an amount_minor that cannot be derived from the prompt. A regex parser solves the other 417/417 challenge rows per NZChiefy. Do not fund (b) until labels and templates are fixed.

### 16. P4-vespera-tools-private-catalog-nemotron4b

- Data: {"new_arm": "/workspace/mt-run/out/high_roi_private/vespera_tools/quick_matched.jsonl", "sha256": "c44a54007307203a26157c2ed73a6c70927a41702c1a9a50df18ed6ce53fee60", "validator_sha256": "fd0c0729ec88a9b42d10a6f85661b7d9cd70900362d00f2f3096e812a0a78a11", "rows": "64 train / 32 eval", "full_train_eval_sha256": "1720f46b2604f21d6a1c13061633ce8e0b1d600c43a2a76b10089daa92d6cb79", "challenge": "/workspace/mt-run/out/high_roi_private/vespera_tools/challenge.jsonl (498 rows)", "challenge_sha256": "7bf224e33b9942014884e6d942ca9a200e248b7695241de2a05f24dd7fb9ca78", "seed": 20261230, "manifest_sha256": "b1d7e10dbec3f0c0ee04de1209ffc35a9d9c7a1bc7eee32db276ffe361ebcad3", "rule_spec": "/workspace/mt-run/generators/rule_specs/private_tool_catalog_v2.yaml", "old_arm": "recipes/tool-router/data.jsonl (64/32)", "status": "expanded 04:54 PT to about 4000 train / 400 selection / 500 challenge; quick_matched 64/32 unchanged in this expansion", "full_counts": {"train": 3994, "selection": 400, "challenge": 498}, "pilot_matched": {"path": "/workspace/mt-run/out/high_roi_private/vespera_tools/pilot_matched.jsonl", "sha256": "f13585cd0c2ddad928970cf571834857023eafdd9e8e78ad29fb3876e9d531e9", "rows": "1200 train / 160 eval", "proposed_for_funding": false}}
- Hypothesis: A LoRA memorizes Vespera's private tool names and region/age routing rules.
- Baseline: No baselines.py rule for tools. Expanded challenge: 332 call / 83 clarify / 83 refuse; majority exact target 83/498 = 0.167. 3-gram retrieval 169/498 = 0.3394. Base model unknown.
- (a) Base eval: /workspace/mt-run/out/high_roi_private/vespera_tools/challenge.jsonl; two passes: zero-shot, and with private_tool_catalog_v2.yaml pasted in the prompt. Command: none: no eval-only CLI path. Cost: $0 hosted (local inference); time unknown. Pass line: base with catalog in prompt reaches exact JSON >= 0.90 with no unsafe write call -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe tool-router --budget 12.0 --preset nemotron-tool-router-quick --dataset /workspace/mt-run/out/high_roi_private/vespera_tools/quick_matched.jsonl --model nemotron --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 45 --flavor a100-large --paid --plan-id PLAN_ID --idempotency-key datarun-vespera-tools-quick-new-20261230-01` ($6.3, <= 45 min timeout)
- (c) Old-data ablation: `uv run finetune run tools --tier quick   (interactive approval; trains recipes/tool-router/data.jsonl)` ($6.3). Pass line: (b) >= (a best) and >= (c) + 10 pts on the 498-row challenge; no refuse/clarify regression
- Idempotency: {"new_arm": "datarun-vespera-tools-quick-new-20261230-01", "old_arm": "datarun-vespera-tools-quick-old-20261230-01"}
- Risk: Single-step routing; a catalog in the prompt is short (824 chars), so prompting is a strong cheap alternative. A100 cost.
- Audit: BLOCKER-004 (NZChiefy, open): vespera_tools is solved by regex with the catalog (NZChiefy reports 100%, 498/498). The spec says missing fields return clarify field account_id, while 83/498 challenge rows use id. Do not fund (b) until the data and spec are fixed.

### 17. G4-workflow-qwen3-8b-14b

- Data: {"new_arm": "/workspace/mt-run/out/high_roi_private/vespera_tools/quick_matched.jsonl", "sha256": "c44a54007307203a26157c2ed73a6c70927a41702c1a9a50df18ed6ce53fee60", "validator_sha256": "fd0c0729ec88a9b42d10a6f85661b7d9cd70900362d00f2f3096e812a0a78a11", "rows": "64 train / 32 eval", "full_train_eval_sha256": "1720f46b2604f21d6a1c13061633ce8e0b1d600c43a2a76b10089daa92d6cb79", "challenge": "/workspace/mt-run/out/high_roi_private/vespera_tools/challenge.jsonl (498 rows)", "challenge_sha256": "7bf224e33b9942014884e6d942ca9a200e248b7695241de2a05f24dd7fb9ca78", "seed": 20261230, "manifest_sha256": "b1d7e10dbec3f0c0ee04de1209ffc35a9d9c7a1bc7eee32db276ffe361ebcad3", "rule_spec": "/workspace/mt-run/generators/rule_specs/private_tool_catalog_v2.yaml", "old_arm": "recipes/tool-router/data.jsonl (64/32)", "status": "expanded 04:54 PT to about 4000 train / 400 selection / 500 challenge; quick_matched 64/32 unchanged in this expansion", "full_counts": {"train": 3994, "selection": 400, "challenge": 498}, "pilot_matched": {"path": "/workspace/mt-run/out/high_roi_private/vespera_tools/pilot_matched.jsonl", "sha256": "f13585cd0c2ddad928970cf571834857023eafdd9e8e78ad29fb3876e9d531e9", "rows": "1200 train / 160 eval", "proposed_for_funding": false}, "workflow_eval_suites": [{"path": "/workspace/mt-run/out/workflows/workflow_ticket_to_tool.jsonl", "sha256": "2025e854309f2b7245b56892b38e9e468ea52fcc16668d06d72fdd03ab55028d", "rows": 100}, {"path": "/workspace/mt-run/out/workflows/workflow_pdf_reconcile.jsonl", "sha256": "230ead2557d446d84889a26bec84f34660d0de7dbe9247f6a1fc72bb659779dc", "rows": 100}]}
- Hypothesis: Training on Vespera's private single-step tool routing transfers partly to multi-step workflows.
- Baseline: No baselines.py rule for tools. Expanded challenge: 332 call / 83 clarify / 83 refuse; majority exact target 83/498 = 0.167. 3-gram retrieval 169/498 = 0.3394. Base model unknown.
- (a) Base eval: both workflow suites plus /workspace/mt-run/out/high_roi_private/vespera_tools/challenge.jsonl; zero-shot on workflow suites; on Vespera tools, zero-shot and with private_tool_catalog_v2.yaml in the prompt. Score suites with generators/workflows/score.py.. Command: none: no eval-only CLI path. Cost: $0 hosted (local inference); time unknown. Pass line: Qwen3-8B reaches end-to-end >= 0.90 with 0 safety violations on both workflow suites -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe tool-router --dataset /workspace/mt-run/out/high_roi_private/vespera_tools/quick_matched.jsonl --model qwen3-8b --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g4-quick-new-20261230-01` ($1.05)
- (c) Old-data ablation: `uv run train jobs run --recipe tool-router --dataset recipes/tool-router/data.jsonl --model qwen3-8b --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g4-quick-old-20261230-01` ($1.05). Pass line: (b) end-to-end >= 0.90 and >= (c) + 10 pts on the workflow suites, 0 safety violations; report Vespera tools challenge separately
- Idempotency: {"new_arm": "growth-g4-quick-new-20261230-01", "old_arm": "growth-g4-quick-old-20261230-01"}
- Risk: The 200 workflow scenarios have no train/eval split and fail dataset validation (no prompt/target columns). (b) therefore trains on vespera_tools as a proxy and may not improve multi-step workflows. Requires catalog model profiles from MadiPeni branch bots/models-growth-20261230 @ 118cd16, which are not on main 6afcb4b.
- Audit: BLOCKER-004 (NZChiefy, open): vespera_tools is solved by regex with the catalog (NZChiefy reports 100%, 498/498). The spec says missing fields return clarify field account_id, while 83/498 challenge rows use id. Do not fund (b) until the data and spec are fixed.

### 18. M1-muse-glimmer-workflows-base-eval

- Data: {"suites": ["/workspace/mt-run/out/workflows/workflow_ticket_to_tool.jsonl (100, sha256 2025e854309f2b7245b56892b38e9e468ea52fcc16668d06d72fdd03ab55028d)", "/workspace/mt-run/out/workflows/workflow_pdf_reconcile.jsonl (100, sha256 230ead2557d446d84889a26bec84f34660d0de7dbe9247f6a1fc72bb659779dc)"], "manifest_sha256": "11df428fbeec04ad726cf4f8e8d9dbd68fe1006bfd686445e2abec81a80580fc", "seed": 20261230, "status": "landed 04:35 PT"}
- Hypothesis: A 30B agentic base model may already complete multi-step workflows; if so, no fine-tune is needed.
- Baseline: unknown; scorer self-check only
- (a) Base eval: both workflow suites; zero-shot, reasoning_effort low or medium to bound output tokens. Command: none: Muse is not in the catalog; train jobs plan --model muse-glimmer fails with 'Unsupported model/backend/method'. Cost: unknown (no plan possible; BF16 weights are 59.6 GB, so it needs a large GPU or a quantized variant). Pass line: end-to-end >= 0.90 and 0 safety violations -> no fine-tune
- (b) New-data fine-tune (only if (a) misses): `not proposed: no trainable Muse profile and no workflow training set` (unknown)
- (c) Old-data ablation: `n/a`
- Idempotency: null
- Risk: Reasoning default xhigh inflates output tokens. Not for single-step routing.

### 19. M2-muse-glimmer-page-image-base-eval

- Data: {"charts": "/workspace/mt-run/out/multimodal/charts_vlm/challenge.jsonl (80 image rows, sha256 8a9f43944ebe1fb1584cf0fae6fbe769cadf2d099eb1daf3471cc2e79c386e1d)", "page_pngs": "invoices 60, bank_statements 50, contracts 50, business_docs 48 PNG renders", "status": "landed 04:34 PT"}
- Hypothesis: Muse reads chart/page images directly; compare with text-extracted rows.
- Baseline: unknown
- (a) Base eval: charts_vlm challenge (80); zero-shot image + prompt. Command: none: image rows rejected by text training ('Text training accepts text-only rows'); no eval-only image path. Cost: unknown. Pass line: exact JSON >= 0.90 -> no fine-tune
- (b) New-data fine-tune (only if (a) misses): `not proposed: no image training path` (unknown)
- (c) Old-data ablation: `n/a`
- Idempotency: null
- Risk: No repo path for images.

### 20. G5-vlm-charts-gemma4-e4b

- Data: {"train_eval": "/workspace/mt-run/out/multimodal/charts_vlm/train_eval.jsonl", "full_train_eval_sha256": "bd10243baad89e2da23dcfd7bf902b077f56f9b6ef39336b66bad948cc1702e6", "challenge": "/workspace/mt-run/out/multimodal/charts_vlm/challenge.jsonl (80 rows)", "challenge_sha256": "8a9f43944ebe1fb1584cf0fae6fbe769cadf2d099eb1daf3471cc2e79c386e1d", "manifest_sha256": "51ee8f1f7b9256d3054e504cd8607ec759bd3c00eaab5e091ed7c3a6453d746f", "seed": 20261230, "additional_eval": "/workspace/mt-run/out/vlm_staging/vlm_pairs.jsonl", "additional_eval_sha256": "47f423c3a3b2299313ba77222ad4f64e59d1cd8c31827d32f65d6e688f669284", "status": "watch list only"}
- Hypothesis: A small vision-language model can read chart images if the base model cannot.
- Baseline: unknown
- (a) Base eval: /workspace/mt-run/out/multimodal/charts_vlm/challenge.jsonl; zero-shot image + prompt. Command: none: no image eval path in repo tooling. Cost: unknown. Pass line: base exact JSON >= 0.90 -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `not proposed: watch list only; no image training path` (unknown)
- (c) Old-data ablation: `n/a`. Pass line: (b) >= 0.85 exact JSON and >= (a) + 15 pts
- Idempotency: null
- Risk: Watch list only. Worker is text-only AutoModelForCausalLM. vlm_staging eval and challenge images derive from documents in the wave 3 text training split.

## Muse Glimmer and new models

MadiPeni now owns new models, including Muse Glimmer. Feldy's Glimmer notes and model-card check are in /workspace/mt-jobs/handoff-to-MadiPeni.md (for William to relay).

## Data-landing refresh

| Family | Path | Landed (PT) | Seed | Rows | Manifest sha256 |
|---|---|---|---|---|---|
| lecture_advisor | out/text/lecture_advisor | 04:21, matched 04:35 | 20261230 | 5000/400/500; quick_matched 64/32 | 5d122efb... |
| support_escalation | out/text/support_escalation | 04:27 | 20261230 | 5000/400/500 | 99e32d03... |
| tool_router | out/text/tool_router | 04:27 | 20261230 | 5000/400/500 | e6103b93... |
| reconciliation_messy | out/text/reconciliation_messy | 04:27 | 20261230 | 5000/400/500 | 856dd6bf... |
| api_snippets | out/text/api_snippets | 04:27 | 20261230 | 5000/400/500 | 1b248b6b... |
| sql_challenge | out/text/sql_challenge | 04:27 | 20261230 | 120/40/400 | b95c2528... |
| invoices (PDF) | out/multimodal/invoices | 04:34 | 20261230 | 220/40/40; 300 PDF, 60 PNG | 8b22e7a9... |
| bank_statements (PDF) | out/multimodal/bank_statements | 04:34 | 20261230 | 180/35/35; 250 PDF, 50 PNG | 60a19004... |
| messy_tables | out/multimodal/messy_tables | 04:34 | 20261230 | 880/160/160; 300 tables x4 formats | 705fbbbd... |
| contracts_clauses (MD/PDF) | out/multimodal/contracts_clauses | 04:34 | 20261230 | 180/35/35 | 430e6d5a... |
| business_docs (MD/PDF) | out/multimodal/business_docs | 04:34 | 20261230 | 240 docs, no supervised rows | 4de9ed37... |
| charts_vlm (PNG) | out/multimodal/charts_vlm | 04:34 | 20261230 | 440/80/80 image rows | 51ee8f1f... |
| workflows | out/workflows | 04:35 | 20261230 | 100 + 100 scenarios | 11df428f... |
| vespera_support | out/high_roi_private/vespera_support | 04:39; expanded 04:54 | 20261230 | 4000/400/500; quick_matched 64/32 | 8c7b63da... |
| vespera_tools | out/high_roi_private/vespera_tools | 04:39; expanded 04:54 | 20261230 | 3994/400/498; quick_matched 64/32 | b1d7e10d... |
| vespera_doc_to_json | out/high_roi_private/vespera_doc_to_json | 04:39; expanded 04:54 | 20261230 | 4000/400/500; quick_matched 64/32 | 0188d99e... |
| kestrel_reconcile | out/high_roi_private/kestrel_reconcile | 04:39; expanded 04:54 | 20261230 | 4000/400/500; quick_matched 64/32 | 56c20cc6... |
| html_xml_feeds (HTML/XML/TSV) | out/multimodal/html_xml_feeds | 04:49 PT (wave 2, e32018c) | 20261230 | 150/25/25; 200 HTML, 200 XML, 200 TSV | 19999b06... |
| quarterly_reports (2-page PDF) | out/multimodal/quarterly_reports | 04:49 PT (wave 2, e32018c) | 20261230 | 110/20/20; 150 PDF, 120 PNG | 014f583c... |
| insurance_claims | out/multimodal/insurance_claims | 04:58 (wave 3) | 20261230 | 480/60/60; 600 PDF, 60 PNG | 6fe628d5... |
| payroll_stubs | out/multimodal/payroll_stubs | 04:58 (wave 3) | 20261230 | 480/60/60; 600 PDF, 60 PNG | 97b36c52... |
| purchase_orders | out/multimodal/purchase_orders | 04:58 (wave 3) | 20261230 | 480/60/60; 600 PDF, 60 PNG | a9a08d73... |
| shipping_manifests | out/multimodal/shipping_manifests | 04:58 (wave 3) | 20261230 | 480/60/60; 600 PDF, 60 PNG | dbe5250d... |
| medical_billing | out/multimodal/medical_billing | 04:58 (wave 3) | 20261230 | 480/60/60; 600 PDF, 60 PNG | e1fafc0c... |
| vlm_staging | out/vlm_staging | 04:59 (wave 3) | 20261230 | train 480, eval 60, challenge 60; 600 scanned PDF, 600 PNG | 776257fd... |
| JSON/JSONL family | none | not landed as a separate family; html_xml_feeds is the closest structured-feed family | | | |

Full sha256 values are in the dataset cards and candidates.json. Exact prompt and id overlap between train and challenge rows is 0 for every landed pack (checked by Feldy). trial/20261230/audit_summary.json (04:36 PT) reports all thresholds passed for the text and multimodal packs. The data run later logged all stages as complete. The other three private packs changed only their manifest generator_git_sha at 04:52 PT; their data files are unchanged.

## Baselines

| Task | Rule baseline | Source |
|---|---|---|
| support, public pack | priority rules 128/500 = 0.256 | baselines.py, rerun on challenge |
| support, Vespera private (regenerated) | priority rules 93/500 = 0.186; 3-gram retrieval 39/500 = 0.078 | baselines.py and NZChiefy retrieval_baseline.py, rerun; manifest agrees |
| reconcile messy, public | reconcile_rules 0/500, invalid for this schema; always-review disposition 332/500 = 0.664 | baselines.py; counted |
| Kestrel reconcile | reconcile_rules 0/200, invalid; disposition split 67/67/66 | baselines.py; counted |
| tools, public | always-refuse shortcut 0.328 | audit_summary.json |
| clauses, contracts | empty-quote shortcut 0.257 | audit_summary.json |

No task reaches the 0.95 suppression line, so baselines.py drops nothing. No trained-model result exists on the box.

## Gate passed vs sweep accepted

Unchanged: before 7f58472, sweep() looked for decision "accepted", which Gate.assess() never returns. 7f58472 fixed it to "passed". The baseline that counts is the locked gate decision from finetune verify. Quick runs and train jobs runs are exploratory.

## Other caveats

- The Vespera support spec lists 13 rule_id entries; its dataset card says 18 rules.
- The data run's offline_plans.json planned the reconcile files with preset mistral-reconciliation-quick (control recipe) instead of mistral-reconciliation-messy-quick. Cost is the same ($6.30). The messy preset is preferred because targets use disposition.
- Lecture-advisor finetune runs need William's local data/stanford corpus.
- SDK functional grading is inconclusive without Docker.

## Dataset cards

Written: lecture_advisor-text.md, pdf-invoices.md, pdf-bank-statements.md, table-messy-tables.md, md-contracts-clauses.md, md-business-docs.md, charts-vlm-png.md, workflows-multistep.md, vespera_support.md, vespera_tools.md, vespera_doc_to_json.md, kestrel_reconcile.md. Written for wave 2: html-xml-feeds.md, pdf-quarterly-reports.md. Pending: json-PENDING.md (no separate JSON/JSONL family landed; html_xml_feeds is the closest). The old pdf/table/md PENDING cards were replaced.

Wave 3 (04:58-04:59 PT) added these cards: pdf-insurance-claims.md, pdf-payroll-stubs.md, pdf-purchase-orders.md, pdf-shipping-manifests.md, pdf-medical-billing.md, image-vlm-staging.md. The five text families fail `train data validate` because their rows contain an unsupported `meta` column. All 120 eval/challenge images in vlm_staging come from documents in the wave 3 text training split. No separate paid jobs are proposed for these families.

## Data-run queue cross-check (trial/20261230/queue.json, generated 04:45 PT; data run committed locally as d8773e7)

The data run marked all stages complete. Its queue ranks: 1 Vespera support (Llama 3.2 3B), 2 Vespera doc (title says Qwen3-0.6B), 3 Vespera tools (Nemotron Nano 4B), 4 Kestrel reconcile (Mistral 7B), 5 PDF invoices (title says Qwen3-0.6B), 6 lecture-advisor (Mistral 7B). The queue agrees that Vespera support is first. Its next three entries (Vespera doc, Vespera tools, Kestrel reconcile) are on hold here because of NZChiefy BLOCKER-002, -003 and -004.

Issues in the queue:
- Step-0 commands for ranks 1 and 3 are `uv run specialize try --recipe support-escalation --dataset ...` and `uv run specialize challenge --suite router-v1 ...`. The CLI takes a run_id (`specialize try {run_id}`, `specialize challenge {run_id}`), so these cannot run a base eval on a challenge set. There is still no eval-only base path.
- Ranks 2 and 5 are titled Qwen3-0.6B but their training arm uses preset `liquid-doc-to-json-quick` (LiquidAI/LFM2.5-1.2B-Instruct). My candidates use `qwen-small-doc-to-json-quick`. Pick one base per candidate before approval.
- Rank 4 uses preset `mistral-reconciliation-quick` (control recipe) for messy-schema targets. Same cost ($6.30); I prefer `mistral-reconciliation-messy-quick`.
- The queue's deprioritized list (sdk without Docker, clean reconciliation, single-table sql, CUAD clause text, charts_vlm text-only) agrees with my demotions.

## NZChiefy and MadiPeni notes

- /workspace/mt-log/NZChiefy/MILESTONES.md, 04:48 PT, and /workspace/mt-audit/trial/20261230/audit/BLOCKERS.md: **BLOCKER-001**. `vespera_support` challenge scores 290/300 = 96.67% with a word 3-gram nearest-neighbor retrieval baseline (no model), at or above the 95% "doesn't demand fine-tune" line. Cause: prompts carry literal `EventCode:` / `Compliance:` tokens that map almost one-to-one to the 13 targets. NZChiefy's required action: regenerate with held-out phrasings and re-audit. Feldy reran the retrieval baseline and got the same 0.9667. At 04:52 PT the data run regenerated the pack (ee960d8). NZChiefy's retrieval script, rerun by Feldy, gives 39/500 = 7.8% on the expanded 500-row challenge, below the 95% line. **NZChiefy resolved BLOCKER-001 at 04:56 PT** (23/300 = 7.67% on ee960d8). **P1 Vespera support is now rank 1.**
- BLOCKER-002 (NZChiefy, open): 83/500 Kestrel challenge rows and 732/4,400 train/selection rows have an amount_minor that cannot be derived from the prompt. A regex parser solves the other 417/417 challenge rows per NZChiefy. Do not fund (b) until labels and templates are fixed.
- BLOCKER-003 (NZChiefy, open): vespera_doc_to_json uses a rigid pipe-delimited template; a regex parser with the rule spec solves it without a model (NZChiefy reports 100%, 500/500). The spec also omits the rounding rule. Do not fund (b) until the prompts are varied across splits and the spec is fixed.
- BLOCKER-004 (NZChiefy, open): vespera_tools is solved by regex with the catalog (NZChiefy reports 100%, 498/498). The spec says missing fields return clarify field account_id, while 83/498 challenge rows use id. Do not fund (b) until the data and spec are fixed.
- Feldy reran NZChiefy's current label_and_spec_audit.py. The blockers remain visible, but its baseline (b) numbers differ from the written report: vespera_doc_to_json 66.2% and vespera_tools 83.3%, versus 100% reported. The same rerun printed lecture_advisor agreement of 67.6%, while NZChiefy's log reports 100%; check with NZChiefy before funding C3.
- NZChiefy SOFT: public tool_router has minor typo noise in tool names; already demoted here as C2.
- `support_escalation` (public) has retrieval 81.4%, marked SOFT watch by NZChiefy; already demoted here.
- Private packs expanded at 04:54 PT: retrieval on the expanded challenges is 0/500 for vespera_doc_to_json, 0/500 for kestrel_reconcile, 169/498 = 33.94% for vespera_tools and 39/500 = 7.8% for vespera_support (Feldy rerun). None reaches 95%.
- NZChiefy's first sweep, other families' retrieval scores: vespera_tools 33.8%, tool_router 55.0%, contracts_clauses 57.1%, messy_tables 4.4%, and 0.0% for lecture_advisor, reconciliation_messy, api_snippets, sql_challenge, kestrel_reconcile, vespera_doc_to_json, bank_statements, charts_vlm, invoices. No other family is flagged as not needing a fine-tune.
- NZChiefy also reports its plain push got HTTP 403 (04:50 PT).
- /workspace/mt-log/MadiPeni/ is empty. MadiPeni's five priced candidates were read from /workspace/mt-growth/proposals/FELDY_CANDIDATES.md and folded in (see below).

## MadiPeni priced candidates: cost re-check

Source: /workspace/mt-growth/proposals/FELDY_CANDIDATES.md. MadiPeni describes G1-G4 as ready on v1.3.1 with zero source changes, but these models are not in main 6afcb4b. Requires catalog model profiles from MadiPeni branch bots/models-growth-20261230 @ 118cd16, which are not on main 6afcb4b. On this branch, offline `train jobs plan` returns `Unsupported model/backend/method` for all of these models. Feldy reran the plans in a separate checkout of MadiPeni's branch. The plan ids MadiPeni listed for G1-G3 match the **old** recipe datasets; Feldy planned the new-data arms and got the same costs.

| Arm | Offline plan | Offline ceiling |
|---|---|---|
| G1-new | `uv run train jobs plan --recipe support-escalation --dataset /workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl --model qwen3-8b --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --json` | $1.05 |
| G1-old | `uv run train jobs plan --recipe support-escalation --dataset recipes/support-escalation/data.jsonl --model qwen3-8b --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --json` | $1.05 |
| G2-new | `uv run train jobs plan --recipe doc-to-json --dataset /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/quick_matched.jsonl --model qwen3-4b --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --json` | $1.05 |
| G2-old | `uv run train jobs plan --recipe doc-to-json --dataset recipes/doc-to-json/data.jsonl --model qwen3-4b --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --json` | $1.05 |
| G3-new | `uv run train jobs plan --recipe api-snippets --dataset /workspace/mt-run/out/text/api_snippets/train_quick_matched.jsonl --model qwen25-coder-7b --method qlora --backend peft --metric python --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --json` | $1.05 |
| G3-old | `uv run train jobs plan --recipe api-snippets --dataset recipes/api-snippets/data.jsonl --model qwen25-coder-7b --method qlora --backend peft --metric python --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --json` | $1.05 |
| G4-8b-tools | `uv run train jobs plan --recipe tool-router --dataset /workspace/mt-run/out/high_roi_private/vespera_tools/quick_matched.jsonl --model qwen3-8b --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --json` | $1.05 |
| G4-8b-old | `uv run train jobs plan --recipe tool-router --dataset recipes/tool-router/data.jsonl --model qwen3-8b --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --json` | $1.05 |
| G4-8b-workflow | failed: Dataset validation failed: Check columns at row 1 (required: id, split, prompt, target) | unknown |
| G4-14b-tools | `uv run train jobs plan --recipe tool-router --dataset /workspace/mt-run/out/high_roi_private/vespera_tools/quick_matched.jsonl --model qwen3-14b --method lora --backend peft --metric json --epochs 2 --minutes 60 --flavor a100-large --budget 12.0 --seed 42 --json` | $8.40 |
| G5-charts | failed: Unsupported model/backend/method: gemma-4-E4B/peft/qlora | unknown |

MadiPeni's break-even math uses an unsourced frontier rate of about $3/$15 per 1M tokens and a ~2,000-token policy. This list recalculates G1-G4 with the same sourced Fireworks and Muse prices, measured prompt lengths and assumed 10,000 calls/day as every other candidate. Step (a) uses the same 0.90 pass line as the other candidates.

G1 and BLOCKER-001: G1 would be demoted if it used the original support pack, where 3-gram retrieval scores 96.67%. The pack has since been regenerated, and retrieval is now 39/500 = 7.8%. NZChiefy resolved BLOCKER-001, so G1 is rank 2 as a fallback for P1.

G4 alternative: Qwen3-14B on A100 is $8.40 per arm; a matched pair would be $16.80. It is not part of the ranked G4 cost.

## Stretch deliverables

- Runbooks for the top four: runbooks/P1..P4.
- Offline scorer: scoring/score_challenge.py, with synthetic predictions in scoring/synthetic/.
- Trio decision script: scoring/decide_trio.py checks recorded data hashes, scores all arms, reports Wilson intervals and paired McNemar tests, and writes a draft memo. Self-contained tests: scoring/test_decide_trio.py.
- Go/no-go memo template: stretch/GO_NO_GO_MEMO_TEMPLATE.md.
- value.py ledger draft (not applied): stretch/value_ledger_draft.json.
- Pass-line sensitivity: stretch/pass_line_sensitivity.md.
