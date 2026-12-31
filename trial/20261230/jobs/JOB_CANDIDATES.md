# Model-training paid-job candidates: trios, economics, private knowledge

## P1 REVIEW CARD: Vespera private support policy, Llama 3.2 3B

**N6 | KR2.1, KR2.2** | Dec 30, 2026 | Primary pin: PR #1 **fa7bfa0** (`fa7bfa05154ad6d0cf1f222a155cf958a904784e`). Fallback: **07caf56** (`07caf565103c1d5e087868a58b2acdfff7ce0e6b`).

**Status: HOLD (PHRASEBANK-P1). Not approved to spend.** NZChiefy withdrew P1's SHIP-OK after finding that a train-only fuzzy phrase lookup plus the spec solves the challenge set. Feldy reproduced the method offline using NZChiefy's lookup code.

**READY: 0. PROMOTED: 0.** P1, G6, G1, C1, and both of C1's Qwen alternatives are on **HOLD**. No candidate is recommended. This card is retained for reuse. **Do not run any paid step for P1, including its base evaluation.**

The run is rebuilding disjoint phrase banks. Candidates get re-carded only when NZChiefy clears a family.

| Data | Candidates | fa7bfa0: fuzzy lookup + spec | 07caf56: fuzzy lookup + spec |
|---|---|---:|---:|
| vespera_support | P1; G6 and G1 (same family, recorded on 07caf56) | 361/400 (90.25%) | 276/400 (69.00%) |
| support_escalation | C1 and its two Qwen alternatives | 354/400 (88.50%) | 282/400 (70.50%) |

Launch remains blocked until PHRASEBANK-P1 and QUEUE-002 (the base-inference command) are resolved AND William approves the paid run. Source: /workspace/mt-log/NZChiefy/phrasebank-p1/REPORT.md. That report gives no separate blocker ID, so this card uses PHRASEBANK-P1.

**William can override the pin.** Only William's explicit choice switches P1 to the fallback or another snapshot. If he does, update this card, the runbook, and candidates.json together, recheck hashes, and create fresh plans before requesting approval.

### Data

| File | Rows | SHA-256 |
|---|---|---|
| `/workspace/mt-jobs/pinned-fa7bfa0/out/high_roi_private/vespera_support/quick_matched.jsonl` (b) | 64 train / 32 eval | `be4649ca97e13402d895e947e7cd813ccac5a77d895d464ed0c923766b107686` |
| `/workspace/mt-jobs/pinned-fa7bfa0/out/high_roi_private/vespera_support/train_eval.jsonl` | 2,000 train / 250 eval | `705012c2e69dba20cfe49ea938ba30391e5e5325401b56c50b93a675d565951f` |
| `/workspace/mt-jobs/pinned-fa7bfa0/out/high_roi_private/vespera_support/challenge.jsonl` | 400 challenge | `397584bc5f3b0a208e2139f9934f3318c2ff9559f886e9d23e189b74cc697ef1` |
| `/workspace/mt-jobs/pinned-fa7bfa0/out/high_roi_private/vespera_support/manifest.json` | all 8 files match | `98ca34e1d093f21ae04fa036e20b36b80977b27b9417feda1e72e428ea8d2818` |
| `/workspace/mt-jobs/pinned-fa7bfa0/generators/rule_specs/support_policy_v2.yaml` | private policy | `c7470e9c9f522c03dd87c49dafb33559dbd323d807b6bb36f70acfd84d476ea1` |
| `/workspace/mt-jobs/repo/recipes/support-escalation/data.jsonl` (c) | 64 train / 32 eval | `a536d9d60374c96c1f0b407c55784b10ab2cf9dcb2bb0e1a8d32b1251b458f80` |

Compare `sha256sum` of each file with this table before every paid step. Send only the prompt to the model, never the target, provenance, or rule ID.

### Primary and fallback pins

- **Primary:** PR #1 `fa7bfa05154ad6d0cf1f222a155cf958a904784e`, `/workspace/mt-jobs/pinned-fa7bfa0`. Same data as current Q1.
- **Fallback:** PR #1 `07caf565103c1d5e087868a58b2acdfff7ce0e6b`, `/workspace/mt-jobs/pinned-07caf56`. Preserved and unchanged.

Support files below are under `out/high_roi_private/vespera_support/` in each snapshot.

| File | Rows in each pin | Primary fa7bfa0 SHA-256 | Fallback 07caf56 SHA-256 |
|---|---|---|---|
| `quick_matched.jsonl` | 64 train / 32 eval | `be4649ca97e13402d895e947e7cd813ccac5a77d895d464ed0c923766b107686` | `4bd292517f9bcf90ca5bde892d65bc6dbb9fd7a42eb0b0d5ddbfc88d2fab22fe` |
| `train_eval.jsonl` | 2,000 train / 250 eval | `705012c2e69dba20cfe49ea938ba30391e5e5325401b56c50b93a675d565951f` | `bd856a8a507170161b664754d977bcef287b2a3dd8e8520de73033ebeacbd163` |
| `pilot_matched.jsonl` | 1,200 train / 160 eval | `493e5694b2cf3305d9e16fe3d0b525d0537ee15064932b68634ec0d2c20ea172` | `05b3b716c57d4ed674692e45a9107cf689bb4de83b38e4733d6697460ec263a2` |
| `challenge.jsonl` | 400 challenge | `397584bc5f3b0a208e2139f9934f3318c2ff9559f886e9d23e189b74cc697ef1` | `397584bc5f3b0a208e2139f9934f3318c2ff9559f886e9d23e189b74cc697ef1` |
| `gold_anchor_60.jsonl` | 60 challenge copies | `e271482008d2f64bd1246bab971e5de94147d44f7ef03aa8faa8463f454adde7` | `e271482008d2f64bd1246bab971e5de94147d44f7ef03aa8faa8463f454adde7` |
| `provenance.jsonl` | 2,650 rows | `4d662b4fa5a53edcb331b77f45aab1d3c25fc1d3fb98ba8bddb60b75eff6e8ed` | `4d662b4fa5a53edcb331b77f45aab1d3c25fc1d3fb98ba8bddb60b75eff6e8ed` |
| `sample_20.jsonl` | 10 train / 10 eval | `83f34bf2b0d9a4dc0bec14bb2f84ffe8ced68900ecadc8010d71fe45f4464ce3` | `7a76c804bb2d5e81a7d8725705850242b5a8df5e299e07a3b7768beb00f6983f` |
| `rejected.jsonl` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `manifest.json` | all 8 files match | `98ca34e1d093f21ae04fa036e20b36b80977b27b9417feda1e72e428ea8d2818` | `df55778960027d5098fc9e0824c80931672e2c22f11d163faf52f00394a49a00` |

Compared with the fallback, fa7bfa0 changes the prompts of 1,000 training rows, including 32 rows in the quick set. Labels, selection rows, the challenge set, and the policy are unchanged. PR #1 1a619c8 has the same data files; its manifest differs only in metadata.

**William can override the pin**, as stated above. An override does not lift the launch gate or the PHRASEBANK-P1 hold. Do not mix files or results from different pins. If switching after a job was submitted, check existing jobs and obtain new approval and a new idempotency key for any different training data; the fallback's previously observed training plan was `fa76c8d3dd8aafb97c1c816b2ce044031225697bda15e45278ee4004ef5042fd`.

### (a) Base evaluation: exact commands and cost

**Paid cost: offline estimated ceiling $1.05 for both passes combined (HF Jobs, l4x1, one 30-minute timeout). William must approve.** At the public rate used previously, the equivalent is $0.40. Both passes use `meta-llama/Llama-3.2-3B-Instruct` on all 400 challenge rows: first zero-shot, then with `support_policy_v2.yaml` in the prompt. Save each pass as a JSON object mapping row IDs to prediction strings.

**No executable paid base-inference command exists yet.** `generators/base_eval.py` only scores saved predictions; it does not load weights, run inference, or submit jobs. Offline dry run, using oracle targets:

```bash
cd /workspace/mt-jobs/pinned-fa7bfa0
uv run --with-requirements generators/requirements.txt python -m generators.base_eval --task support-escalation --dataset out/high_roi_private/vespera_support/challenge.jsonl --model meta-llama/Llama-3.2-3B-Instruct --dry-run --json
```

Score saved predictions with Q1's queue command, once for `base_predictions.json` and once for `base_with_spec_predictions.json`:

```bash
cd /workspace/mt-jobs/pinned-fa7bfa0
uv run --with-requirements generators/requirements.txt python -m generators.base_eval --task support-escalation --dataset out/high_roi_private/vespera_support/challenge.jsonl --model meta-llama/Llama-3.2-3B-Instruct --predictions <base_predictions.json> --json
```

**Authoritative strict scoring**, also used for (b) and (c):

```bash
cd /workspace/mt-jobs/repo
uv run --offline python trial/20261230/jobs/scoring/score_challenge.py --task support-private --challenge /workspace/mt-jobs/pinned-fa7bfa0/out/high_roi_private/vespera_support/challenge.jsonl --predictions <predictions.json> --json
uv run --offline python trial/20261230/jobs/scoring/decide_trio.py --candidate P1-vespera-support-private-policy-llama3b --task support-private --base <base_predictions.json> --base-with-spec <base_with_spec_predictions.json>
```

Offline pricing command, **cost estimation only**. It plans a training job and must not be converted into a submitted evaluation:

```bash
cd /workspace/mt-jobs/repo
uv run train jobs plan --recipe support-escalation --budget 5.0 --preset llama-support-escalation-quick --dataset /workspace/mt-jobs/pinned-fa7bfa0/out/high_roi_private/vespera_support/quick_matched.jsonl --model llama --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --json
```

### Trio commands and idempotency keys

| Step | Action | Idempotency key | Offline ceiling |
|---|---|---|---|
| (a) | Paid base inference, zero-shot and policy-in-prompt | `datarun-vespera-support-quick-base-20261230-01` (proposed; the future inference runner must enforce it) | $1.05 |
| (b) | New-data LoRA fine-tune | `datarun-vespera-support-quick-new-20261230-01` | $1.05 |
| (c) | Old-data LoRA ablation | `datarun-vespera-support-quick-old-20261230-01` | $1.05 |

**(b) New data, paid. Do not run without separate approval:**

```bash
cd /workspace/mt-jobs/repo
uv run train jobs run --recipe support-escalation --budget 5.0 --preset llama-support-escalation-quick --dataset /workspace/mt-jobs/pinned-fa7bfa0/out/high_roi_private/vespera_support/quick_matched.jsonl --model llama --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID_B --idempotency-key datarun-vespera-support-quick-new-20261230-01
```

**(c) Old data ablation, paid. Do not run without separate approval:**

```bash
cd /workspace/mt-jobs/repo
uv run train jobs run --recipe support-escalation --budget 5.0 --preset llama-support-escalation-quick --dataset /workspace/mt-jobs/repo/recipes/support-escalation/data.jsonl --model llama --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID_C --idempotency-key datarun-vespera-support-quick-old-20261230-01
```

Both arms use the same base model, seed 42, LoRA, 2 epochs, and 64 train / 32 eval rows. Replace the plan placeholders with fresh `plan_id` values from the same commands using `train jobs plan` and removing `--paid`, `--plan-id`, and `--idempotency-key`. Offline plans observed now: (b) `6360eedabc03ef11379749f52ac5397b8692b1daed8fa12911cad7143c47173a`; (c) `67519a63d148c03287a8d9beb493cd062b61b65882c4db03c14cc290af356715`. Reuse the same key on retries; check for an existing job before resubmitting. The (c) command uses the same CLI as (b) instead of the interactive `finetune run`, which does not accept an idempotency key. Its offline plan succeeded.

### Pass line and go/no-go rule

An exact match means all five output fields are correct with the correct JSON types. A pass requires **at least 360/400 (90%)**, complete predictions with no duplicate or unknown IDs, **0 missed critical cases** out of 93 (category `security` or priority `P0`), and **false security escalations on at most 5% of the 307 noncritical rows** (at most 15).

1. If either base pass in (a) meets the full pass line, **do not train**. The decision tool returns NO_GO if the zero-shot pass succeeds, or ECONOMIC_ONLY if only the policy-in-prompt pass succeeds; both mean do not train under this card. Use the zero-shot base, or the base with the policy in its prompt. A serving-cost-only fine-tune would need a new proposal and William's approval.
2. If both base passes miss the accuracy line or a safety gate, (b) and (c) become **eligible** for William's separate approval.
3. After training, score (b) and (c) on the same 400 challenge rows without the policy in the prompt. The trio passes only if **(b) meets the full pass line**, **(b) is at least as accurate as the best (a) pass**, and **(b) beats (c) by at least 10 percentage points (40 rows)**. Otherwise, do not proceed to deployment.
4. Add `--new <new_predictions.json> --old <old_predictions.json>` to the decision command above. Any HOLD from that command prevents funding. A passing quick trio is exploratory; a locked verification is required before any production claim.

### Costs

| Item | Offline estimated ceiling |
|---|---|
| (a) Base evaluation, two passes | $1.05 |
| (b) New-data fine-tune | $1.05 |
| (c) Old-data ablation | $1.05 |
| **Total trio** | **$3.15** |

These are offline timeout estimates, not live quotes. The CLI's $5 admission budget is not additional authorization. Exporting and generating predictions from trained adapters must fit within the approved per-arm limits; if that requires another paid job, get a separate quote and approval before starting it.

### Economics (ESTIMATE)

- Assumed volume: **10,000 calls/day**, not sourced. Input averages about 77 tokens and output about 24 tokens (characters / 4); the policy adds about 2,986 characters to the prompted model.
- Fine-tuned Llama 3.2 3B on Fireworks (<4B tier, $0.10 per million tokens): **$0.0101 per 1,000 calls**. [Fireworks serverless pricing](https://docs.fireworks.ai/serverless/pricing).
- Muse Glimmer 30B serverless Standard with the policy in its prompt ($0.35 per million input tokens, $1.50 per million output tokens): **$0.3238 per 1,000 calls**. [Fireworks pricing](https://fireworks.ai/pricing), [Together pricing](https://www.together.ai/pricing).
- Estimated saving: **$3.137/day**. Payback is **0.67 days** for training alone and **1.00 day** including base evaluation.
- These estimates assume equal accuracy and exclude dedicated hosting, caching, retries, and reasoning tokens. Muse defaults to `reasoning_effort` xhigh, which is not modeled.

### Verification and risks

- The checks below verified file integrity and exact overlap; the later phrase-bank audit supersedes the earlier shortcut assessment. All eight manifest files match fa7bfa0. Spec-keyword baseline: **64/400 = 16%** on challenge. Full-corpus exact retrieval: **244/400 = 61.00%**; train-only default retrieval: **226/400 = 56.50%**; train-only exact retrieval: **229/400 = 57.25%**. Fallback full-corpus exact retrieval was **105/400 = 26.25%**.
- No challenge prompt or ID overlap with training data, old ablation data, or the sibling support family's training data. Locked-data leakage checks found 0 leaks. No training row matched a challenge row at word 5-gram Jaccard >= 0.70 (maximum 0.512). The 60 gold-anchor rows are copies of challenge rows and must never be used for training or counted as independent evidence.
- **Training shortcut and retrieval:** at fa7bfa0, spec-keyword scores **1,300/2,250 = 57.8%** on combined train/eval data, **1,079/2,000 = 53.95%** on training rows, and **35/64 = 54.69%** on the quick training split. The fallback scored 98.5% on combined train/eval data. Retrieval is now much stronger (**61%**, up from 26.25%), and remains below the 70% hard-fail bar. It is 36 rows (9 percentage points) below that bar, so compare any trained P1 model against this retrieval baseline as well. Judge generalization on the challenge set.
- **Scorer quirk:** `generators/base_eval.py` at fallback 07caf56 treats JSON `true` as equal to `1` and `false` as equal to `0`. P1 outputs include boolean `needs_human` and integer `sla_hours`. Replacing every `needs_human` value with 1 or 0 previously scored 400/400 in that tool but 0/400 with strict scoring; that tool also accepted `true` for `sla_hours: 1`. One wrong type can therefore cross the 360/400 line or hide a critical miss. At fa7bfa0, both scorers rejected that integer-substituted file (0/400). **Workaround:** use `score_challenge.py --task support-private` and `decide_trio.py` for every funding decision on either pin. Require exactly five fields; `needs_human` must be a JSON boolean and `sla_hours` a JSON integer. Do not convert or repair predictions before scoring. If the two scorers disagree, the strict result controls.
- The queue scorer exits 0 for a completed run even when every prediction is wrong, and it only records the model name without verifying it. Its dry run scores copied targets and is not evidence of model quality. Save predictions with the actual job ID and model revision.
- The data is synthetic. Labels match provenance and policy on 400/400 challenge rows and 2,250/2,250 train/eval rows, but NZChiefy's automated support checker only validates allowed policy values. The quick new-data arm trains on only 64 rows.
- The old ablation uses a different policy and output schema provided in its prompt, so it measures transfer from that older task.
- Llama is gated. A real inference job needs access to its weights; no weights were downloaded for this review.

### Stop conditions

- Do not run any paid P1 step while PHRASEBANK-P1 is open.
- Blocked until QUEUE-002 (the base-inference command) is fixed AND William approves the paid run.

- Stop before any paid step if William has not approved that step, or if the live quote exceeds the per-step ceiling or the $3.15 total.
- Stop if any data, policy, or manifest hash differs, or if a leak, quality failure, or new independent audit blocker appears.
- Stop before training if either base pass meets the pass line, or if base predictions are missing, duplicated, or otherwise invalid. Hold until valid results exist.
- Cancel a job that exceeds its timeout or approved cost, or that shows a duplicate submission. Do not retry under a new idempotency key.
- Do not deploy if (b) misses accuracy, misses any critical case, exceeds 5% false escalations, or fails to beat (c) by 10 points.
- P1, G6, G1 and C1 are all on HOLD. After clearance, fund at most one trio.

### Approval order for William

Retained for reuse. Nothing below can be requested until NZChiefy clears the rebuilt family and P1 is re-carded.

1. **Review this card.** P1 uses primary pin fa7bfa0; William can override this and choose fallback 07caf56. The pending decision on the 70% spec-parser bar is not required for P1 because P1 is below that bar; the bar remains in force for held candidates.
2. **Approve only (a), up to $1.05.** Blocked until QUEUE-002 (the base-inference command) is fixed AND William approves the paid run. The offline planner added at 1a619c8 does not generate predictions or define the policy-in-prompt inputs. Before launch, present the fixed inference command, pinned model revision, both prompt settings, and live quote. William confirms access to the gated Llama model and gives explicit approval.
3. **Review (a) results.** Stop if either base pass succeeds. If both fail, William separately approves **(b) and (c), up to $1.05 each**, after fresh plans and live quotes.
4. **Review the trio results.** Any larger pilot, additional verification job, or deployment needs a separate approval.

Standalone copy: [review-cards/P1.md](review-cards/P1.md).

---

**READY: 0. PROMOTED: 0.** The run is rebuilding disjoint phrase banks. Candidates get re-carded only when NZChiefy clears a family.

P1's primary pin is PR #1 fa7bfa0; 07caf56 remains the fallback, and William can override the pin. The review card above is authoritative for P1. The remaining candidates retain the f1e2ac2 review. fa7bfa0 changed the support training data in /workspace/mt-run; stop and refresh before using those changed files for any other candidate.

## Final review list for William

Updated Dec 30 2026; all candidates moved to HOLD after the 7:37 AM PT phrase-bank audit. Roadmap: **N6 | KR2.1, KR2.2**. Nothing paid has been run. Every base evaluation and every training step needs William's approval.

**Gold-gate sources:** PR #1 at f1e2ac2, trial/20261230/QUALITY_REPORT.md and quality_report.json; NZChiefy's /workspace/mt-audit/AUDIT_REPORT.md, matching PR #2 17cce3b. NZChiefy audited 452cb30. From 452cb30 to f1e2ac2, only the workflows manifest's sample metadata and the morning brief changed. All recorded manifest hashes and row counts now reflect f1e2ac2. NZChiefy's overall verdict remains DO NOT SHIP because other families are still blocked.

### PROMOTED

None. **READY: 0. PROMOTED: 0.**

### Support candidates: HOLD (PHRASEBANK-P1)

Do not fund any of the support candidates below, including their base evaluations. No single pick is recommended. The run is rebuilding disjoint phrase banks. Candidates get re-carded only when NZChiefy clears a family. Historical cost estimates are retained for reuse.

| # | Candidate | Model | Base eval (a), requires William's approval | Train + ablation (b)+(c) | ESTIMATE: serving per 1k, fine-tuned vs Muse prompted | ESTIMATE: payback including (a) |
|---|---|---|---|---|---|---|
| 1 | P1-vespera-support-private-policy-llama3b **(HOLD: PHRASEBANK-P1)** | meta-llama/Llama-3.2-3B-Instruct (license accepted by William) | $1.05 | $1.05 + $1.05 | $0.0101 vs $0.3238 | 1.00 days |
| 2 | G6-vespera-support-qwen3-4b **(HOLD: PHRASEBANK-P1)** | Qwen/Qwen3-4B (requires PR #4) | $1.05 | $1.05 + $1.05 | $0.0202 vs $0.3238 | 1.04 days |
| 3 | G1-vespera-support-qwen3-8b **(HOLD: PHRASEBANK-P1)** | Qwen/Qwen3-8B (requires PR #4) | $1.05 | $1.05 + $1.05 | $0.0202 vs $0.3238 | 1.04 days |
| 4 | C1-support-llama3b-quick-newdata **(HOLD: PHRASEBANK-P1)** | meta-llama/Llama-3.2-3B-Instruct | $1.05 | $1.05 + $1.05 | $0.0101 vs $0.3238 | 1.00 days |
| — | C1 alternative (support_escalation) **(HOLD: PHRASEBANK-P1)** | Qwen/Qwen3-4B (requires PR #4) | $1.05 | $1.05 + $1.05 | $0.0202 vs $0.3238 | 1.04 days |
| — | C1 alternative (support_escalation) **(HOLD: PHRASEBANK-P1)** | Qwen/Qwen3-8B (requires PR #4) | $1.05 | $1.05 + $1.05 | $0.0202 vs $0.3238 | 1.04 days |

- **(a), every held support trio, for reuse only:** paid HF Jobs base evaluation, offline cost estimate $1.05 (L4, 30 min, two passes). William must approve it. The offline planning command only estimates cost. At 07caf56, generators/base_eval.py scores saved predictions; no command yet generates base predictions, so the paid inference job still needs to be prepared.
- **(b) and (c):** $1.05 each for new-data fine-tuning and old-data ablation; $3.15 total per trio. Run only if (a) misses.
- **Pass lines:** if the base model with the policy in its prompt reaches >= 0.90 on the 400-row challenge with 0 missed critical cases, do not train. After training: (b) >= (a best) and >= (c) + 10 pts on the 400-row challenge; 0 missed critical; false security escalations <= 5%.
- **Economics (ESTIMATE):** 10,000 calls/day (assumed). Prices: https://docs.fireworks.ai/serverless/pricing, https://fireworks.ai/pricing, https://www.together.ai/pricing. These estimates assume equal accuracy.
- **Training caveat, every held support trio, for reuse only:** Keyword baselines solve about 98% of the combined train/eval data (2216/2250 = 98.5%) and 99.8% of training rows alone. Expect fast training convergence; it does not show generalization to the paraphrased challenge set. For C1 and its Qwen alternatives, the combined train/eval score is 2209/2250 = 98.2%.
- **C1 data correction:** C1 previously pointed to train_quick_matched.jsonl, which still contains the legacy output schema. It now uses the current quick_matched.jsonl (64 train / 32 eval).
- No candidate is awaiting William's funding approval.

### HOLD

All costs are estimated offline ceilings. Payback includes one base evaluation and both training arms, at an assumed 10,000 calls/day. The 70% spec-parser bar is pending William's decision and remains in force until then.

| # | Candidate | Blocker ID | Reason | Base eval (a) | (b)+(c) | Serving per 1k: fine-tuned vs Muse prompted | Payback including (a) |
|---|---|---|---|---|---|---|---|
| 5 | C3-lecture-advisor-llama3b-quick-newdata | FELDY-LOW-ROI | Passes both QUALITY_REPORT.md and NZChiefy audit on unchanged data. The lecture is printed in the prompt, so prompting may suffice. Lecture text is CC BY-NC-SA 4.0 (non-commercial). NZChiefy re-audit reports 500/500 lecture challenge agreement. | $0.525 | $1.05 + $1.05 | $0.0243 vs $0.1795 | 1.69 days |
| 6 | C6-docs-invoices-doc-to-json-qwen06b-quick | FELDY-LOW-ROI | Passes the current f1e2ac2 quality report and NZChiefy's earlier audit, but invoice fields and schema keys are in the prompt; challenge has only 40 rows. | $0.525 | $1.05 + $1.05 | $0.0353 vs $0.1698 | 1.95 days |
| 7 | C5-reconcile-messy-mistral-quick-newdata | FELDY-LOW-ROI | Passes both QUALITY_REPORT.md and NZChiefy audit on unchanged data. Data passes NZChiefy, but rules are generic and the A100 pair costs $12.60; estimated payback 19.6 days. | $0.525 | $6.30 + $6.30 | $0.0313 vs $0.0956 | 20.41 days |
| 8 | C9-clauses-contracts-mistral-quick | FELDY-LOW-ROI | Passes the current f1e2ac2 quality report and NZChiefy's earlier audit, but clause text is in the prompt; A100 cost; challenge has only 35 rows. | $0.525 | $6.30 + $6.30 | $0.0459 vs $0.1127 | 19.62 days |
| 9 | G3-sdk-code-qwen25-coder-7b | FELDY-SANDBOX | Passes both QUALITY_REPORT.md and NZChiefy audit on unchanged data. SDK spec is in the prompt and functional grading needs Docker. Also requires PR #4. | $0.525 | $1.05 + $1.05 | $0.033 vs $0.1395 | 2.46 days |
| 10 | C10-sdk-mistral-newdata | FELDY-SANDBOX | Passes both QUALITY_REPORT.md and NZChiefy audit on unchanged data. SDK spec is in the prompt and functional grading needs Docker. | $0.525 | $6.30 + $6.30 | $0.033 vs $0.1393 | 12.34 days |
| 11 | C8-sql-llama3b-quick-baseline | FELDY-EXPLORATORY | Passes both QUALITY_REPORT.md and NZChiefy audit on unchanged data. SQL baseline/exploratory run only. | $0.525 | n/a | $0.0129 vs $0.0822 | 2.27 days |
| 12 | C4-lecture-advisor-mistral-warmstart-clauses | FELDY-EXPLORATORY | Passes both QUALITY_REPORT.md and NZChiefy audit on unchanged data. Lecture data passes NZChiefy; warm-start lineage test, and lecture-advisor depends on the local Stanford corpus. | $0.525 | $6.30 + $6.30 | $0.0486 vs $0.1795 | 10.02 days |
| 13 | Q5-multimodal-claims-doc-to-json-qwen06b | NEW-B | NZChiefy NEW-B remains open: a deterministic prompt-only parser solves 60/60 challenge rows at f1e2ac2. The 70% spec-parser bar is pending William's decision and remains in force until then. | $0.525 | $1.05 + $1.05 | $0.0313 vs $0.1694 | 1.9 days |
| 14 | P2-vespera-doc-private-schema-qwen06b | BLOCKER-003 | NZChiefy BLOCKER-003 remains open: a deterministic prompt-only parser solves 300/300 challenge rows at f1e2ac2. The 70% spec-parser bar is pending William's decision and remains in force until then. | $1.05 | $1.05 + $1.05 | $0.0109 vs $0.2236 | 1.48 days |
| 15 | G2-doc-to-json-qwen3-4b | BLOCKER-003 | NZChiefy BLOCKER-003 remains open: a deterministic prompt-only parser solves 300/300 challenge rows at f1e2ac2. The 70% spec-parser bar is pending William's decision and remains in force until then. Alternative model; requires PR #4. | $1.05 | $1.05 + $1.05 | $0.0219 vs $0.2236 | 1.56 days |
| 16 | P3-kestrel-reconcile-house-rules-mistral | BLOCKER-002 | NZChiefy BLOCKER-002 remains open: a deterministic prompt-only parser solves 300/300 challenge rows at f1e2ac2. The 70% spec-parser bar is pending William's decision and remains in force until then. | $1.05 | $6.30 + $6.30 | $0.0245 vs $0.3056 | 4.86 days |
| 17 | P4-vespera-tools-private-catalog-nemotron4b | BLOCKER-004 | NZChiefy BLOCKER-004 remains open: a deterministic prompt-only parser solves 300/300 challenge rows at f1e2ac2. The 70% spec-parser bar is pending William's decision and remains in force until then. The earlier anchor-count defect is fixed: 60 anchor rows. | $1.05 | $6.30 + $6.30 | $0.016 vs $0.2395 | 6.11 days |
| 18 | G4-workflow-qwen3-8b-14b | BLOCKER-004 | NZChiefy BLOCKER-004 remains open: a deterministic prompt-only parser solves 300/300 challenge rows at f1e2ac2. The 70% spec-parser bar is pending William's decision and remains in force until then. The earlier anchor-count defect is fixed: 60 anchor rows. Alternative model; requires PR #4. | $1.05 | $1.05 + $1.05 | $0.016 vs $0.2395 | 1.41 days |
| 19 | M1-muse-glimmer-workflows-base-eval | FELDY-NOT-IN-QUALITY-REPORT, FELDY-EVAL-ONLY | Family is not covered by QUALITY_REPORT.md at f1e2ac2. Workflow data passes NZChiefy; Muse is evaluation-only and has no training path. | $4.20 | n/a | n/a | n/a |
| 20 | M2-muse-glimmer-page-image-base-eval | FELDY-NOT-IN-QUALITY-REPORT, FELDY-EVAL-ONLY | Family is not covered by QUALITY_REPORT.md at f1e2ac2. Chart data passes NZChiefy; evaluation-only image comparison. | $4.20 | n/a | n/a | n/a |
| 21 | G5-vlm-charts-gemma4-e4b | FELDY-NOT-IN-QUALITY-REPORT, FELDY-NO-VLM | Family is not covered by QUALITY_REPORT.md at f1e2ac2. Chart data passes NZChiefy; watch list only, no image training path. | $0.525 | n/a | n/a | n/a |

Other blocked families without a separate ranked candidate: purchase_orders, payroll_stubs and medical_billing (**NEW-B**), each solved by regex on 60/60 challenge rows. The 70% spec-parser bar is pending William's decision and remains in force until then.

**Not listed:** shipping_manifests is no longer truncated, and tool_router matches its manifest. Neither has a strong fine-tune case. Shipping manifests are structured tables that can be parsed directly; tool_router prints the allowed tools in its prompt, and its previous C2 training pair cost an estimated $12.60. C2 was removed from the ranked list.

### PR #4 model profiles

MadiPeni PR #4 was read at 3e0d2d0 and not modified. Its newer model map relies on the data-run report alone when the audit differs; this list requires both.
- Qwen3-4B: G6 (Vespera support) and an alternative for C1 (support escalation), HOLD (PHRASEBANK-P1); G2 (Vespera doc-to-JSON), held; also a held alternative for C3 and C5.
- Qwen3-8B: G1 (Vespera support) and an alternative for C1 (support escalation), HOLD (PHRASEBANK-P1); G4 (Vespera tools/workflows), held; also a held alternative for C3 and C5.
- Qwen3-14B: G4 alternative on Vespera tools, A100, $8.40 per training arm; held with G4.
- Qwen2.5-Coder-7B: G3 on api_snippets, which passes both data gates but remains held because functional grading needs Docker.
- Muse Glimmer: evaluation-only.

Held PR #4 alternatives for families that pass both data checks. All 12 offline plans succeeded on the PR #4 CLI. Exact commands are in candidates.json under pr4_alternatives. Column (a) is a cost estimate only.

| Alternative | Family and blocker | Base eval (a) | (b)+(c) | Serving per 1k: fine-tuned vs Muse prompted | Payback including (a) |
|---|---|---|---|---|---|
| C3 + Qwen/Qwen3-4B | lecture_advisor, FELDY-LOW-ROI | $0.525 | $1.05 + $1.05 | $0.0486 vs $0.1795 | 2.01 days |
| C3 + Qwen/Qwen3-8B | lecture_advisor, FELDY-LOW-ROI | $0.525 | $1.05 + $1.05 | $0.0486 vs $0.1795 | 2.01 days |
| C5 + Qwen/Qwen3-4B | reconciliation_messy, FELDY-LOW-ROI | $0.525 | $1.05 + $1.05 | $0.0313 vs $0.0956 | 4.08 days |
| C5 + Qwen/Qwen3-8B | reconciliation_messy, FELDY-LOW-ROI | $0.525 | $1.05 + $1.05 | $0.0313 vs $0.0956 | 4.08 days |

### Roadmap status (PR #5, bbc33db)

- **KR2.1:** ≥5 base-eval-first job trios (base eval → new-data fine-tune → old-data ablation) with commands validated offline against the real CLI. Partially met. 16 trios have both training arms validated by offline planning (11 on the current main CLI; the rest need PR #4), plus two additional PR #4 Qwen alternatives for C1. At 07caf56, all five queue base-eval scoring commands work offline (QUEUE-001 resolved). No repo command yet generates base-model predictions, so the paid inference job still needs to be prepared.
- **KR2.2:** every promoted job has pass line, offline cost estimate, and sourced serving economics + payback. Documentation remains complete for P1, G6, G1, C1 and the two C1 Qwen alternatives: each has pass lines, offline estimates for all three steps, sourced serving prices and payback. All are now on HOLD under PHRASEBANK-P1; there are 0 READY and 0 PROMOTED candidates.

---
Prepared by Feldy, Wed Dec 30 2026; updated about 6:05 AM PT. Roadmap: N6 | KR2.1, KR2.2.

Repo: /workspace/mt-jobs/repo, branch bots/jobs-20261230 off main 6afcb4b (includes v1.3.1). Data: /workspace/mt-run, branch bots/data-run-20261230 (PR #1).
Machine-readable list: /workspace/mt-jobs/candidates.json. Previous version kept as candidates.v2-pre-trios.json and JOB_CANDIDATES.v2-pre-trios.md.

Nothing paid was run. No HF Jobs submission and no finetune quote. Changes are on bots/jobs-20261230 under trial/20261230/jobs/, in PR #3 (https://github.com/will-olson/model-training/pull/3); William merges. Live quote: William runs quote.

## Bottom line

- Data verified against PR #1 at f1e2ac2. The four private packs are vespera_support (2000/250/400 train/eval/challenge), vespera_doc_to_json, vespera_tools and kestrel_reconcile (each 1600/200/300). Their rules are withheld from the prompt and stored in generators/rule_specs/.
- All candidates are on HOLD. P1, G6, G1 and C1, plus C1's two Qwen alternatives, are held under PHRASEBANK-P1. No candidate is recommended.
- Every training candidate is a trio: (a) base eval, (b) new-data fine-tune only if (a) misses, (c) old-data ablation. C8 is a baseline-only exception; M1, M2 and G5 are evaluation-only or watch-list entries.
- Base evaluations are proposed as small paid HF Jobs. William must approve each one.
- Llama 3.2 3B is unblocked (William accepted its license).

## Ranked candidates

Costs are offline train jobs plan ceilings, not bills.

| Rank | Candidate | Task | Private knowledge | (a) base eval | (b)+(c) offline | Serving per 1k calls, small FT vs Muse prompted; payback including (a) |
|---|---|---|---|---|---|---|
| 1 | P1-vespera-support-private-policy-llama3b | support (Vespera private policy v3) | high: fictional company policy withheld from prompt | $1.05 | $1.05 + $1.05 | $0.0101 vs $0.3238; 1.00 days |
| 2 | G6-vespera-support-qwen3-4b | support (Vespera private policy v3, smaller ungated base) | high: fictional company policy withheld from prompt | $1.05 | $1.05 + $1.05 | $0.0202 vs $0.3238; 1.04 days |
| 3 | G1-vespera-support-qwen3-8b | support (Vespera private policy v3, larger base) | high: fictional company policy withheld from prompt | $1.05 | $1.05 + $1.05 | $0.0202 vs $0.3238; 1.04 days |
| 4 | C1-support-llama3b-quick-newdata | support (second Vespera private policy pack) | high: current pack uses Vespera private support policy withheld from prompt | $1.05 | $1.05 + $1.05 | $0.0101 vs $0.3238; 1.00 days |
| 5 | C3-lecture-advisor-llama3b-quick-newdata | lecture-advisor | low: lecture text is in the prompt; grounded citation contract | $0.525 | $1.05 + $1.05 | $0.0243 vs $0.1795; 1.69 days |
| 6 | C6-docs-invoices-doc-to-json-qwen06b-quick | doc-to-json (invoice PDF text) | low: schema keys in prompt, fields printed on page | $0.525 | $1.05 + $1.05 | $0.0353 vs $0.1698; 1.95 days |
| 7 | C5-reconcile-messy-mistral-quick-newdata | reconcile messy (public-rules generated pack) | medium: house conventions implicit in labels, but generic | $0.525 | $6.30 + $6.30 | $0.0313 vs $0.0956; 20.41 days |
| 8 | C9-clauses-contracts-mistral-quick | clauses (synthetic contract text) | low: clause question and excerpt in prompt | $0.525 | $6.30 + $6.30 | $0.0459 vs $0.1127; 19.62 days |
| 9 | G3-sdk-code-qwen25-coder-7b | sdk (api-snippets, code model) | none yet: SDK spec is written in each prompt; internal_sdk_v2.yaml exists but no private SDK dataset has landed | $0.525 | $1.05 + $1.05 | $0.0330 vs $0.1395; 2.46 days |
| 10 | C10-sdk-mistral-newdata | sdk (api-snippets) | none yet: SDK spec is written in each prompt; internal_sdk_v2.yaml exists but no private SDK dataset has landed | $0.525 | $6.30 + $6.30 | $0.0330 vs $0.1393; 12.34 days |
| 11 | C8-sql-llama3b-quick-baseline | sql | low: schema in prompt | $0.525 | n/a | $0.0129 vs $0.0822; 2.27 days |
| 12 | C4-lecture-advisor-mistral-warmstart-clauses | lecture-advisor warm start | low | $0.525 | $6.30 + $6.30 | $0.0486 vs $0.1795; 10.02 days |
| 13 | Q5-multimodal-claims-doc-to-json-qwen06b | doc-to-json (insurance claims PDF text) | none: all target values, including totals, are printed in the document | $0.525 | $1.05 + $1.05 | $0.0313 vs $0.1694; 1.9 days |
| 14 | P2-vespera-doc-private-schema-qwen06b | doc-to-json (Vespera ERP private schema v3) | high: fiscal calendar, cost-center codes and withholding withheld from prompt | $1.05 | $1.05 + $1.05 | $0.0109 vs $0.2236; 1.48 days |
| 15 | G2-doc-to-json-qwen3-4b | doc-to-json (Vespera ERP private schema v3, larger base) | high: fiscal calendar, cost-center codes and withholding withheld from prompt | $1.05 | $1.05 + $1.05 | $0.0219 vs $0.2236; 1.56 days |
| 16 | P3-kestrel-reconcile-house-rules-mistral | reconcile messy (Kestrel house rules v3) | high: house tolerance bands and VIP exceptions withheld from prompt | $1.05 | $6.30 + $6.30 | $0.0245 vs $0.3056; 4.86 days |
| 17 | P4-vespera-tools-private-catalog-nemotron4b | tools (Vespera private tool catalog v3) | high: fictional internal tool names withheld; but single-step routing | $1.05 | $6.30 + $6.30 | $0.0160 vs $0.2395; 6.11 days |
| 18 | G4-workflow-qwen3-8b-14b | multi-step workflows (proxy training on Vespera private tools) | medium: private tool catalog withheld in the Vespera tools proxy; workflow suites are generic | $1.05 | $1.05 + $1.05 | $0.0160 vs $0.2395; 1.41 days |
| 19 | M1-muse-glimmer-workflows-base-eval | multi-step workflows (ticket->tool->reply; PDF->extract->reconcile->exception) | medium: multi-step contract; rules mostly generic | $4.20 | n/a | n/a; n/a |
| 20 | M2-muse-glimmer-page-image-base-eval | page-image / chart extraction | low-medium: image reading; schemas printed | $4.20 | n/a | n/a; n/a |
| 21 | G5-vlm-charts-gemma4-e4b | page-image / chart extraction (Gemma 4 E4B) | low-medium: image reading; schemas printed | $0.525 | n/a | n/a; n/a |

Why this order: historical order retained, with the now-held support candidates first; then lower-ROI families, insurance claims, families solvable by deterministic parsers, and evaluation-only entries.

## Step (a): base-model eval route

Base evaluations are small paid HF Jobs and require William's approval before running.
- No eval-only path exists in repo tooling. The closest offline estimate is train jobs plan, which prices a timeout but plans a **training** job. The pricing commands below are cost estimates only; do not submit those training plans as base evaluations.
- Allowance: 15 minutes for one pass ($0.525 on L4) or 30 minutes for two passes or workflows ($1.05 on L4), using repo fallback rates. Mistral, Nemotron and other explicitly marked evaluations use 4-bit loading on L4; the planner does not check GPU fit. Actual runtime is unknown.
- Muse Glimmer 30B: $4.20 for 30 minutes on A100-large, using a hardware-only proxy. Its BF16 weights are 59.6 GB; confirm memory fit. Gemma: $0.525 hardware-only proxy on L4.
- Score saved {id: prediction} files with scoring/score_challenge.py. The queue's train eval score commands fail when pointed directly at challenge files; see the queue cross-check below.
- Go/no-go: if the best (a) pass reaches the task pass line (about 0.90 with safety gates), do not fund (b). If (a) passes with the spec in the prompt but fails zero-shot, fine-tuning is only an economic choice for William.
- A deterministic parser that solves the challenge is also a reason not to fund training.

| Candidate | Base eval ceiling | Timeout and hardware | Offline pricing command (cost only) | Checkout |
|---|---|---|---|---|
| P1-vespera-support-private-policy-llama3b | $1.05 | 30 min l4x1 | `uv run train jobs plan --recipe support-escalation --budget 5.0 --preset llama-support-escalation-quick --dataset /workspace/mt-jobs/pinned-fa7bfa0/out/high_roi_private/vespera_support/quick_matched.jsonl --model llama --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --json` | main |
| G6-vespera-support-qwen3-4b | $1.05 | 30 min l4x1 | `uv run train jobs plan --recipe support-escalation --dataset /workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl --model qwen3-4b --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --json` | PR #4 |
| G1-vespera-support-qwen3-8b | $1.05 | 30 min l4x1 | `uv run train jobs plan --recipe support-escalation --dataset /workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl --model qwen3-8b --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --json` | PR #4 |
| C3-lecture-advisor-llama3b-quick-newdata | $0.525 | 15 min l4x1 | `uv run train jobs plan --recipe lecture-advisor --budget 5.0 --preset llama-lecture-advisor-quick --dataset /workspace/mt-run/out/text/lecture_advisor/train_quick_matched.jsonl --model llama --seed 42 --method lora --backend peft --metric grounded --epochs 2 --minutes 15 --flavor l4x1 --json` | main |
| C6-docs-invoices-doc-to-json-qwen06b-quick | $0.525 | 15 min l4x1 | `uv run train jobs plan --recipe doc-to-json --budget 5.0 --preset qwen-small-doc-to-json-quick --dataset /workspace/mt-run/out/multimodal/invoices/quick_matched.jsonl --model qwen-small --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 15 --flavor l4x1 --json` | main |
| C5-reconcile-messy-mistral-quick-newdata | $0.525 | 15 min l4x1 | `uv run train jobs plan --recipe reconciliation-messy --budget 5.0 --preset mistral-reconciliation-messy-quick --dataset /workspace/mt-run/out/text/reconciliation_messy/train_quick_matched.jsonl --model mistral --seed 42 --method qlora --backend peft --metric json --epochs 2 --minutes 15 --flavor l4x1 --json` | main |
| C9-clauses-contracts-mistral-quick | $0.525 | 15 min l4x1 | `uv run train jobs plan --recipe clause-extract --budget 5.0 --preset mistral-clause-extract-quick --dataset /workspace/mt-run/out/multimodal/contracts_clauses/quick_matched.jsonl --model mistral --seed 42 --method qlora --backend peft --metric json --epochs 2 --minutes 15 --flavor l4x1 --json` | main |
| C1-support-llama3b-quick-newdata | $1.05 | 30 min l4x1 | `uv run train jobs plan --recipe support-escalation --budget 5.0 --preset llama-support-escalation-quick --dataset /workspace/mt-run/out/text/support_escalation/quick_matched.jsonl --model llama --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --json` | main |
| G3-sdk-code-qwen25-coder-7b | $0.525 | 15 min l4x1 | `uv run train jobs plan --recipe api-snippets --dataset /workspace/mt-run/out/text/api_snippets/train_quick_matched.jsonl --model qwen25-coder-7b --method qlora --backend peft --metric python --epochs 2 --minutes 15 --flavor l4x1 --budget 5.0 --seed 42 --json` | PR #4 |
| C10-sdk-mistral-newdata | $0.525 | 15 min l4x1 | `uv run train jobs plan --recipe api-snippets --budget 5.0 --preset mistral-api-snippets-quick --dataset /workspace/mt-run/out/text/api_snippets/train_quick_matched.jsonl --model mistral --seed 42 --method qlora --backend peft --metric python --epochs 2 --minutes 15 --flavor l4x1 --json` | main |
| C8-sql-llama3b-quick-baseline | $0.525 | 15 min l4x1 | `uv run train jobs plan --preset llama-sql-query-quick --dataset /workspace/mt-run/out/text/sql_challenge/train_eval.jsonl --flavor l4x1 --minutes 15 --budget 5.0 --json` | main |
| C4-lecture-advisor-mistral-warmstart-clauses | $0.525 | 15 min l4x1 | `uv run train jobs plan --preset mistral-lecture-advisor-quick --dataset /workspace/mt-run/out/text/lecture_advisor/train_quick_matched.jsonl --flavor l4x1 --method qlora --minutes 15 --budget 5.0 --json` | main |
| Q5-multimodal-claims-doc-to-json-qwen06b | $0.525 | 15 min l4x1 | `uv run train jobs plan --recipe doc-to-json --budget 5.0 --preset qwen-small-doc-to-json-quick --dataset /workspace/mt-run/out/multimodal/insurance_claims/train_eval.jsonl --model qwen-small --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 15 --flavor l4x1 --json` | main |
| P2-vespera-doc-private-schema-qwen06b | $1.05 | 30 min l4x1 | `uv run train jobs plan --recipe doc-to-json --budget 5.0 --preset qwen-small-doc-to-json-quick --dataset /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/quick_matched.jsonl --model qwen-small --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --json` | main |
| G2-doc-to-json-qwen3-4b | $1.05 | 30 min l4x1 | `uv run train jobs plan --recipe doc-to-json --dataset /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/quick_matched.jsonl --model qwen3-4b --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --json` | PR #4 |
| P3-kestrel-reconcile-house-rules-mistral | $1.05 | 30 min l4x1 | `uv run train jobs plan --recipe reconciliation-messy --budget 5.0 --preset mistral-reconciliation-messy-quick --dataset /workspace/mt-run/out/high_roi_private/kestrel_reconcile/quick_matched.jsonl --model mistral --seed 42 --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --json` | main |
| P4-vespera-tools-private-catalog-nemotron4b | $1.05 | 30 min l4x1 | `uv run train jobs plan --recipe tool-router --budget 5.0 --preset nemotron-tool-router-quick --dataset /workspace/mt-run/out/high_roi_private/vespera_tools/quick_matched.jsonl --model nemotron --seed 42 --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --json` | main |
| G4-workflow-qwen3-8b-14b | $1.05 | 30 min l4x1 | `uv run train jobs plan --recipe tool-router --dataset /workspace/mt-run/out/high_roi_private/vespera_tools/quick_matched.jsonl --model qwen3-8b --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --json` | PR #4 |
| M1-muse-glimmer-workflows-base-eval | $4.20 | 30 min a100-large | `uv run train jobs plan --recipe doc-to-json --dataset /workspace/mt-run/out/multimodal/invoices/quick_matched.jsonl --model qwen-small --method lora --backend peft --metric json --epochs 1 --minutes 30 --flavor a100-large --budget 12.0 --seed 42 --json` | main |
| M2-muse-glimmer-page-image-base-eval | $4.20 | 30 min a100-large | `uv run train jobs plan --recipe doc-to-json --dataset /workspace/mt-run/out/multimodal/invoices/quick_matched.jsonl --model qwen-small --method lora --backend peft --metric json --epochs 1 --minutes 30 --flavor a100-large --budget 12.0 --seed 42 --json` | main |
| G5-vlm-charts-gemma4-e4b | $0.525 | 15 min l4x1 | `uv run train jobs plan --recipe doc-to-json --dataset /workspace/mt-run/out/multimodal/invoices/quick_matched.jsonl --model qwen-small --method lora --backend peft --metric json --epochs 1 --minutes 15 --flavor l4x1 --budget 12.0 --seed 42 --json` | main |

## Economics (all ESTIMATE)

Price sources, fetched today (Dec 30 2026):
- Fireworks serverless docs, https://docs.fireworks.ai/serverless/pricing: models not listed individually are priced by size, input and output alike: less than 4B parameters $0.10 per 1M tokens; 4B-16B $0.20; more than 16B $0.90.
- Fireworks pricing, https://fireworks.ai/pricing, and Together pricing, https://www.together.ai/pricing: Muse Glimmer 30B Standard $0.35 input / $0.04 cached input / $1.50 output per 1M tokens.
- HF Jobs pricing, https://huggingface.co/docs/hub/en/jobs-pricing: 1x L4 $0.80/hour, A100-large $2.50/hour. The repo's offline plan uses fallback rates of $0.035/min (L4) and $0.14/min (A100), which are higher: $2.10/hour and $8.40/hour. Candidate costs keep the repo ceilings.

Method: tokens approximated as characters/4 from mean challenge prompt and target lengths. Small fine-tuned model uses the size tier for its base. Large prompted model is Muse Glimmer 30B; for private packs the rule spec is added to its input. Daily volume is an ASSUMPTION of 10,000 calls/day (the Vespera support card itself assumes 50,000 tickets/day; neither is sourced). Training-only payback = (b)+(c) offline cost / daily serving savings. Payback including base eval = (a)+(b)+(c) / daily serving savings. Both assume equal accuracy.

| Candidate | Small FT $/1k | Muse prompted $/1k | Payback days, training only | Payback days, including base eval |
|---|---|---|---:|---:|
| P1-vespera-support-private-policy-llama3b | 0.0101 | 0.3238 | 0.67 | 1.0 |
| G6-vespera-support-qwen3-4b | 0.0202 | 0.3238 | 0.69 | 1.04 |
| G1-vespera-support-qwen3-8b | 0.0202 | 0.3238 | 0.69 | 1.04 |
| C1-support-llama3b-quick-newdata | 0.0101 | 0.3238 | 0.67 | 1.0 |
| C3-lecture-advisor-llama3b-quick-newdata | 0.0243 | 0.1795 | 1.35 | 1.69 |
| C6-docs-invoices-doc-to-json-qwen06b-quick | 0.0353 | 0.1698 | 1.56 | 1.95 |
| C5-reconcile-messy-mistral-quick-newdata | 0.0313 | 0.0956 | 19.6 | 20.41 |
| C9-clauses-contracts-mistral-quick | 0.0459 | 0.1127 | 18.83 | 19.62 |
| G3-sdk-code-qwen25-coder-7b | 0.033 | 0.1395 | 1.97 | 2.46 |
| C10-sdk-mistral-newdata | 0.033 | 0.1393 | 11.84 | 12.34 |
| C8-sql-llama3b-quick-baseline | 0.0129 | 0.0822 | 1.52 | 2.27 |
| C4-lecture-advisor-mistral-warmstart-clauses | 0.0486 | 0.1795 | 9.62 | 10.02 |
| Q5-multimodal-claims-doc-to-json-qwen06b | 0.0313 | 0.1694 | 1.52 | 1.9 |
| P2-vespera-doc-private-schema-qwen06b | 0.0109 | 0.2236 | 0.99 | 1.48 |
| G2-doc-to-json-qwen3-4b | 0.0219 | 0.2236 | 1.04 | 1.56 |
| P3-kestrel-reconcile-house-rules-mistral | 0.0245 | 0.3056 | 4.48 | 4.86 |
| P4-vespera-tools-private-catalog-nemotron4b | 0.016 | 0.2395 | 5.64 | 6.11 |
| G4-workflow-qwen3-8b-14b | 0.016 | 0.2395 | 0.94 | 1.41 |

Caveats: serverless per-token prices only. Dedicated hosting, caching, retries and reasoning tokens are not included. Muse defaults to reasoning_effort xhigh, which would raise its output tokens and cost. Unknown: real daily volumes, latency, and achieved accuracy.

## Trio commands

`finetune run` has no `--dataset`, so it trains the preset's own (old) dataset and serves as (c) where a finetune task exists. (b) uses `train jobs run --dataset`. PLAN_ID comes from the matching `train jobs plan ... --json`. All paid commands are drafts for William.

### 1. P1-vespera-support-private-policy-llama3b

- Model: meta-llama/Llama-3.2-3B-Instruct (license accepted by William)
- Data: {"new_arm": "/workspace/mt-jobs/pinned-fa7bfa0/out/high_roi_private/vespera_support/quick_matched.jsonl", "sha256": "be4649ca97e13402d895e947e7cd813ccac5a77d895d464ed0c923766b107686", "validator_sha256": "39e124a4012b64567d166f25e5bdf81dbe29c24f928c2a33e15a3afd4e50754e", "rows": "64 train / 32 eval", "full_train_eval_sha256": "705012c2e69dba20cfe49ea938ba30391e5e5325401b56c50b93a675d565951f", "challenge": "/workspace/mt-jobs/pinned-fa7bfa0/out/high_roi_private/vespera_support/challenge.jsonl (400 rows)", "challenge_sha256": "397584bc5f3b0a208e2139f9934f3318c2ff9559f886e9d23e189b74cc697ef1", "seed": 20261230, "manifest_sha256": "98ca34e1d093f21ae04fa036e20b36b80977b27b9417feda1e72e428ea8d2818", "rule_spec": "/workspace/mt-jobs/pinned-fa7bfa0/generators/rule_specs/support_policy_v2.yaml", "old_arm": "recipes/support-escalation/data.jsonl (64/32)", "status": "PR #1 at 07caf56; all eight manifest files checked in preserved snapshot", "full_counts": {"train": 2000, "selection": 250, "challenge": 400}, "pilot_matched": {"path": "/workspace/mt-jobs/pinned-fa7bfa0/out/high_roi_private/vespera_support/pilot_matched.jsonl", "sha256": "493e5694b2cf3305d9e16fe3d0b525d0537ee15064932b68634ec0d2c20ea172", "rows": "1200 train / 160 eval", "proposed_for_funding": false}}
- Hypothesis: A 3B LoRA can internalize Vespera's private precedence rules (event codes, FED-/VIP- prefixes, compliance overlays) that a base model cannot know without the policy in the prompt.
- Baseline: fa7bfa0, 400 challenge rows: spec-keyword 16.00%, full-corpus exact retrieval 61.00% (244/400), train-only default retrieval 56.50% (226/400), train-only exact retrieval 57.25% (229/400), majority 15.50%. Base model: not measured.
- (a) Base eval: /workspace/mt-jobs/pinned-fa7bfa0/out/high_roi_private/vespera_support/challenge.jsonl; two passes: zero-shot, and with support_policy_v2.yaml pasted in the prompt. Cost: estimated ceiling $1.05 on HF Jobs (l4x1, 30 min); small cost requiring William's approval. Pass line: If either base pass reaches >=360/400 with complete predictions, 0 missed critical and <=5% false escalations, do not fund (b); otherwise (b) and (c) are eligible for separate approval.
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe support-escalation --budget 5.0 --preset llama-support-escalation-quick --dataset /workspace/mt-jobs/pinned-fa7bfa0/out/high_roi_private/vespera_support/quick_matched.jsonl --model llama --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-vespera-support-quick-new-20261230-01` ($1.05)
- (c) Old-data ablation: `uv run train jobs run --recipe support-escalation --budget 5.0 --preset llama-support-escalation-quick --dataset /workspace/mt-jobs/repo/recipes/support-escalation/data.jsonl --model llama --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID_C --idempotency-key datarun-vespera-support-quick-old-20261230-01` ($1.05). Pass line: (b) >= (a best) and >= (c) + 10 pts on the 400-row challenge; 0 missed critical; false security escalations <= 5%
- Idempotency: {"base_eval_proposed": "datarun-vespera-support-quick-base-20261230-01", "new_arm": "datarun-vespera-support-quick-new-20261230-01", "old_arm": "datarun-vespera-support-quick-old-20261230-01"}
- Risk: Old pack puts its policy in the prompt, so (c) measures transfer from a different policy. Quick cannot verify a gain; label exploratory.
- Audit: PHRASEBANK-P1: NZChiefy withdrew P1's SHIP-OK. Feldy reproduced train-only fuzzy phrase lookup plus spec at fa7bfa0: vespera_support 361/400 (90.25%), above the 70% limit.
- Gold gate: HOLD (PHRASEBANK-P1) — PHRASEBANK-P1: NZChiefy withdrew P1's SHIP-OK. Feldy reproduced train-only fuzzy phrase lookup plus spec at fa7bfa0: vespera_support 361/400 (90.25%), above the 70% limit.
- Training caveat: At fa7bfa0, spec-keyword scores 1300/2250 = 57.8% on combined train/eval data and 1079/2000 = 53.95% on training rows. Full-corpus exact retrieval rose to 244/400 = 61%, still below 70%. Judge generalization on the challenge set.
- Economics (ESTIMATE): $0.0101 vs $0.3238 per 1,000 calls; payback 1.00 days including base evaluation. Sources: https://docs.fireworks.ai/serverless/pricing, https://fireworks.ai/pricing, https://www.together.ai/pricing.
- Recommendation: HOLD (PHRASEBANK-P1); do not fund.


### 2. G6-vespera-support-qwen3-4b

- Model: Qwen/Qwen3-4B
- Data: {"new_arm": "/workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl", "sha256": "4bd292517f9bcf90ca5bde892d65bc6dbb9fd7a42eb0b0d5ddbfc88d2fab22fe", "validator_sha256": "919fd9ed39be3d5fd2f76a520395db2bd9091ad8ea3fbe4d0788b77c1a227579", "rows": "64 train / 32 eval", "full_train_eval_sha256": "bd856a8a507170161b664754d977bcef287b2a3dd8e8520de73033ebeacbd163", "challenge": "/workspace/mt-run/out/high_roi_private/vespera_support/challenge.jsonl (400 rows)", "challenge_sha256": "397584bc5f3b0a208e2139f9934f3318c2ff9559f886e9d23e189b74cc697ef1", "seed": 20261230, "manifest_sha256": "df55778960027d5098fc9e0824c80931672e2c22f11d163faf52f00394a49a00", "rule_spec": "/workspace/mt-run/generators/rule_specs/support_policy_v2.yaml", "old_arm": "recipes/support-escalation/data.jsonl (64/32)", "status": "PR #1 at f1e2ac2; recorded files checked against committed manifests where hashes are available", "full_counts": {"train": 2000, "selection": 250, "challenge": 400}, "pilot_matched": {"path": "/workspace/mt-run/out/high_roi_private/vespera_support/pilot_matched.jsonl", "sha256": "05b3b716c57d4ed674692e45a9107cf689bb4de83b38e4733d6697460ec263a2", "rows": "1200 train / 160 eval", "proposed_for_funding": false}}
- Hypothesis: Qwen3-4B LoRA, an ungated Apache 2.0 model, learns Vespera private support policy; evaluate it alongside P1 as the smaller alternative from PR #4.
- Baseline: f1e2ac2, 400 challenge rows: spec-keyword 16.00%, exact 3-gram retrieval 24.00%, independent retrieval 25.25%, majority 15.50%. Base model: not measured.
- (a) Base eval: /workspace/mt-run/out/high_roi_private/vespera_support/challenge.jsonl; two passes: zero-shot, and with support_policy_v2.yaml pasted in the prompt. Cost: estimated ceiling $1.05 on HF Jobs (l4x1, 30 min); small cost requiring William's approval. Pass line: base with spec in prompt reaches exact JSON >= 0.90 with 0 missed critical -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe support-escalation --dataset /workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl --model qwen3-4b --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g6-quick-new-20261230-01` ($1.05)
- (c) Old-data ablation: `uv run train jobs run --recipe support-escalation --dataset recipes/support-escalation/data.jsonl --model qwen3-4b --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g6-quick-old-20261230-01` ($1.05). Pass line: (b) >= (a best) and >= (c) + 10 pts on the 400-row challenge; 0 missed critical; false security escalations <= 5%
- Idempotency: {"new_arm": "growth-g6-quick-new-20261230-01", "old_arm": "growth-g6-quick-old-20261230-01"}
- Risk: Duplicates P1 and G1. Choose at most one model for the paid pair after comparing base evaluations. Requires PR #4 model profile.
- Audit: PHRASEBANK-P1: G6 uses vespera_support, where fa7bfa0 train-only fuzzy phrase lookup plus spec scores 361/400 (90.25%). Its recorded older 07caf56 data scores 276/400 (69.00%); held pending NZChiefy clearance.
- Gold gate: HOLD (PHRASEBANK-P1) — PHRASEBANK-P1: G6 uses vespera_support, where fa7bfa0 train-only fuzzy phrase lookup plus spec scores 361/400 (90.25%). Its recorded older 07caf56 data scores 276/400 (69.00%); held pending NZChiefy clearance.
- Training caveat: Keyword baselines solve about 98% of the combined train/eval data (2216/2250 = 98.5%) and 99.8% of training rows alone. Expect fast training convergence; it does not show generalization to the paraphrased challenge set.
- Economics (ESTIMATE): $0.0202 vs $0.3238 per 1,000 calls; payback 1.04 days including base evaluation. Sources: https://docs.fireworks.ai/serverless/pricing, https://fireworks.ai/pricing, https://www.together.ai/pricing.
- Recommendation: HOLD (PHRASEBANK-P1); do not fund.

### 3. G1-vespera-support-qwen3-8b

- Model: Qwen/Qwen3-8B
- Data: {"new_arm": "/workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl", "sha256": "4bd292517f9bcf90ca5bde892d65bc6dbb9fd7a42eb0b0d5ddbfc88d2fab22fe", "validator_sha256": "919fd9ed39be3d5fd2f76a520395db2bd9091ad8ea3fbe4d0788b77c1a227579", "rows": "64 train / 32 eval", "full_train_eval_sha256": "bd856a8a507170161b664754d977bcef287b2a3dd8e8520de73033ebeacbd163", "challenge": "/workspace/mt-run/out/high_roi_private/vespera_support/challenge.jsonl (400 rows)", "challenge_sha256": "397584bc5f3b0a208e2139f9934f3318c2ff9559f886e9d23e189b74cc697ef1", "seed": 20261230, "manifest_sha256": "df55778960027d5098fc9e0824c80931672e2c22f11d163faf52f00394a49a00", "rule_spec": "/workspace/mt-run/generators/rule_specs/support_policy_v2.yaml", "old_arm": "recipes/support-escalation/data.jsonl (64/32)", "status": "PR #1 at f1e2ac2; recorded files checked against committed manifests where hashes are available", "full_counts": {"train": 2000, "selection": 250, "challenge": 400}, "pilot_matched": {"path": "/workspace/mt-run/out/high_roi_private/vespera_support/pilot_matched.jsonl", "sha256": "05b3b716c57d4ed674692e45a9107cf689bb4de83b38e4733d6697460ec263a2", "rows": "1200 train / 160 eval", "proposed_for_funding": false}}
- Hypothesis: Qwen3-8B QLoRA internalizes Vespera's private support policy if the smaller Llama 3.2 3B fine-tune (P1) misses the pass line.
- Baseline: f1e2ac2, 400 challenge rows: spec-keyword 16.00%, exact 3-gram retrieval 24.00%, independent retrieval 25.25%, majority 15.50%. Base model: not measured.
- (a) Base eval: /workspace/mt-run/out/high_roi_private/vespera_support/challenge.jsonl; two passes: zero-shot, and with support_policy_v2.yaml pasted in the prompt. Cost: estimated ceiling $1.05 on HF Jobs (l4x1, 30 min); small cost requiring William's approval. Pass line: base with spec in prompt reaches exact JSON >= 0.90 with 0 missed critical -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe support-escalation --dataset /workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl --model qwen3-8b --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g1-quick-new-20261230-01` ($1.05)
- (c) Old-data ablation: `uv run train jobs run --recipe support-escalation --dataset recipes/support-escalation/data.jsonl --model qwen3-8b --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g1-quick-old-20261230-01` ($1.05). Pass line: (b) >= (a best) and >= (c) + 10 pts on the 400-row challenge; 0 missed critical; false security escalations <= 5%
- Idempotency: {"new_arm": "growth-g1-quick-new-20261230-01", "old_arm": "growth-g1-quick-old-20261230-01"}
- Risk: Duplicates P1's task with a larger model at twice P1's serving price. Run only as a fallback after P1. Requires catalog model profiles from MadiPeni PR #4 (bots/models-growth-20261230 @ cfb44a4), which are not on main 6afcb4b.
- Audit: PHRASEBANK-P1: G1 uses vespera_support, where fa7bfa0 train-only fuzzy phrase lookup plus spec scores 361/400 (90.25%). Its recorded older 07caf56 data scores 276/400 (69.00%); held pending NZChiefy clearance.
- Gold gate: HOLD (PHRASEBANK-P1) — PHRASEBANK-P1: G1 uses vespera_support, where fa7bfa0 train-only fuzzy phrase lookup plus spec scores 361/400 (90.25%). Its recorded older 07caf56 data scores 276/400 (69.00%); held pending NZChiefy clearance.
- Training caveat: Keyword baselines solve about 98% of the combined train/eval data (2216/2250 = 98.5%) and 99.8% of training rows alone. Expect fast training convergence; it does not show generalization to the paraphrased challenge set.
- Economics (ESTIMATE): $0.0202 vs $0.3238 per 1,000 calls; payback 1.04 days including base evaluation. Sources: https://docs.fireworks.ai/serverless/pricing, https://fireworks.ai/pricing, https://www.together.ai/pricing.
- Recommendation: HOLD (PHRASEBANK-P1); do not fund.

### 4. C1-support-llama3b-quick-newdata

- Model: meta-llama/Llama-3.2-3B-Instruct
- Data: {"new_arm": "/workspace/mt-run/out/text/support_escalation/quick_matched.jsonl", "sha256": "25a260d3c016c97b0016ec2b5686d9ddd3cb02321de5877d06a9c41d9e51ced8", "rows": "64 train / 32 eval", "challenge": "/workspace/mt-run/out/text/support_escalation/challenge.jsonl (400 rows)", "challenge_sha256": "fd93839891ee1ff3c552b990cef2a4fbc89c80e41eea476a510bdb606867797d", "seed": 20261230, "manifest_sha256": "c8abb279a6d94e7c4d4ca2f15a16ed2fc97b32ac0beb51ffb3450926ae31611a", "old_arm": "recipes/support-escalation/data.jsonl", "status": "PR #1 at f1e2ac2; recorded files checked against committed manifests where hashes are available", "full_counts": {"train": 2000, "selection": 250, "challenge": 400}, "full_train_eval_sha256": "5d2e7a21602143a19eb5e44791983e7121e67b5bfa1da9660aa6f5805e4e9e9a"}
- Hypothesis: Llama 3.2 3B learns the Vespera support policy; alternative generated pack to P1.
- Baseline: f1e2ac2, 400 challenge rows: spec-keyword 15.00%, exact 3-gram retrieval 20.00%, independent retrieval 24.50%, majority 15.50%. Base model: not measured.
- (a) Base eval: /workspace/mt-run/out/text/support_escalation/challenge.jsonl; two passes: zero-shot, and with support_policy_v2.yaml pasted in the prompt. Cost: estimated ceiling $1.05 on HF Jobs (l4x1, 30 min); small cost requiring William's approval. Pass line: base with spec in prompt reaches exact JSON >= 0.90 with 0 missed critical -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe support-escalation --budget 5.0 --preset llama-support-escalation-quick --dataset /workspace/mt-run/out/text/support_escalation/quick_matched.jsonl --model llama --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-support-quick-new-20261230-01` ($1.05)
- (c) Old-data ablation: `uv run finetune run support --model llama --tier quick` ($1.05). Pass line: (b) >= (a best) and >= (c) + 10 pts on the 400-row challenge; 0 missed critical; false security escalations <= 5%
- Idempotency: {"new_arm": "datarun-support-quick-new-20261230-01", "old_arm": "datarun-support-quick-old-20261230-01"}
- Risk: Current pack largely duplicates P1 on the same policy; both are on HOLD.
- Audit: PHRASEBANK-P1: support_escalation train-only fuzzy phrase lookup plus spec scores 354/400 (88.50%) at fa7bfa0 and 282/400 (70.50%) on C1's recorded older 07caf56 data, both at or above 70%.
- Gold gate: HOLD (PHRASEBANK-P1) — PHRASEBANK-P1: support_escalation train-only fuzzy phrase lookup plus spec scores 354/400 (88.50%) at fa7bfa0 and 282/400 (70.50%) on C1's recorded older 07caf56 data, both at or above 70%.
- Training caveat: Keyword baselines solve about 98% of the combined train/eval data (2209/2250 = 98.2%) and 99.4% of training rows alone. Expect fast training convergence; it does not show generalization to the paraphrased challenge set.
- Economics (ESTIMATE): $0.0101 vs $0.3238 per 1,000 calls; payback 1.00 days including base evaluation. Sources: https://docs.fireworks.ai/serverless/pricing, https://fireworks.ai/pricing, https://www.together.ai/pricing.
- Recommendation: HOLD (PHRASEBANK-P1); do not fund.

### 5. C3-lecture-advisor-llama3b-quick-newdata

- Model: meta-llama/Llama-3.2-3B-Instruct (license accepted by William)
- Data: {"new_arm": "/workspace/mt-run/out/text/lecture_advisor/train_quick_matched.jsonl", "sha256": "96a52273c76da685ea9bf28a4e60ae04f6133c30748a08025b6a3c5fb2ebf105", "rows": "64 train / 32 eval (size-matched by the data run at 04:35 PT)", "full_train_eval_sha256": "3fb2c9457ae8e9babfdc8ba8ac62cb02958582eb140752fb790caeb97b5159ce", "challenge": "/workspace/mt-run/out/text/lecture_advisor/challenge.jsonl (500 rows)", "challenge_sha256": "130450f404203db1a12e6182802ec310f8ba33b67e76696d7b731d21066241cb", "seed": 20261230, "manifest_sha256": "5d122efba268eb24e3f18e1ae3ff99360931e43a6b45078934621f31938fe2e2", "old_arm": "recipes/lecture-advisor/data.jsonl", "status": "PR #1 at f1e2ac2; recorded files checked against committed manifests where hashes are available", "full_counts": {"train": 5000, "selection": 400, "challenge": 500}}
- Hypothesis: Varied intents and realistic not_covered questions reduce template reliance.
- Baseline: unknown model result; empty-quote shortcut on old pack 10/32 eval.
- (a) Base eval: /workspace/mt-run/out/text/lecture_advisor/challenge.jsonl; zero-shot; lecture excerpt is in the prompt. Cost: estimated ceiling $0.525 on HF Jobs (l4x1, 15 min); small cost requiring William's approval. Pass line: base grounded pass >= 0.90 with verbatim quotes -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe lecture-advisor --budget 5.0 --preset llama-lecture-advisor-quick --dataset /workspace/mt-run/out/text/lecture_advisor/train_quick_matched.jsonl --model llama --seed 42 --method lora --backend peft --metric grounded --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-lecture-quick-llama-new-20261230-01` ($1.05)
- (c) Old-data ablation: `uv run finetune run lecture-advisor --model llama --tier quick   (interactive; needs William's local data/stanford corpus)` ($1.05). Pass line: (b) >= (c) + 10 pts grounded pass; no not_covered drop
- Idempotency: {"new_arm": "datarun-lecture-quick-llama-new-20261230-01", "old_arm": "datarun-lecture-quick-llama-old-20261230-01"}
- Risk: Corpus gate for finetune lecture-advisor needs data/stanford (absent on box). CC BY-NC-SA 4.0.
- Gold gate: HOLD (FELDY-LOW-ROI) — Passes both QUALITY_REPORT.md and NZChiefy audit on unchanged data. The lecture is printed in the prompt, so prompting may suffice. Lecture text is CC BY-NC-SA 4.0 (non-commercial). NZChiefy re-audit reports 500/500 lecture challenge agreement.

### 6. C6-docs-invoices-doc-to-json-qwen06b-quick

- Model: Qwen/Qwen3-0.6B
- Data: {"new_arm": "/workspace/mt-run/out/multimodal/invoices/quick_matched.jsonl", "sha256": "1bc2b5fcf03ff85a9dcea6ab672cc67ff9b70cb9403bc705952e74beb069bd0a", "rows": "64 train / 32 eval", "full_train_eval": "260 rows (220/40), sha256 ec9a9b9d6def01385bc73ef849786bcf3ec80fcefdbf951ee5ad38a3d6644837", "challenge": "/workspace/mt-run/out/multimodal/invoices/challenge.jsonl (40 rows)", "challenge_sha256": "8a145e7d0dba87b711cf055976cb95d5840d4713de62b23fe078526212fbf554", "seed": 20261230, "manifest_sha256": "8b22e7a9c04282debf1651122ef72a89f7310cc750bb7ae5a278ea7d88d10b3c", "old_arm": "recipes/doc-to-json/data.jsonl", "status": "PR #1 at f1e2ac2; recorded files checked against committed manifests where hashes are available", "alternates": "bank_statements quick_matched sha256 d44897e2ab7c0510b7889f6be64889e38ce49c7add8b31ccb5600f38014527ae; messy_tables quick_matched sha256 cd9ba7b9d5cd67f228aecbc36ab0fcd020c5b0d2a65b179af5f1def74c13f4fc", "full_counts": {"train": 220, "selection": 40, "challenge": 40}}
- Hypothesis: Layout noise from pdftotext improves extraction robustness.
- Baseline: unknown; no rule baseline.
- (a) Base eval: /workspace/mt-run/out/multimodal/invoices/challenge.jsonl; zero-shot; keys listed in prompt. Cost: estimated ceiling $0.525 on HF Jobs (l4x1, 15 min); small cost requiring William's approval. Pass line: base exact JSON >= 0.90 -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe doc-to-json --budget 5.0 --preset qwen-small-doc-to-json-quick --dataset /workspace/mt-run/out/multimodal/invoices/quick_matched.jsonl --model qwen-small --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-docs-invoices-quick-new-20261230-01` ($1.05)
- (c) Old-data ablation: `uv run train jobs run --recipe doc-to-json --budget 5.0 --preset qwen-small-doc-to-json-quick --dataset recipes/doc-to-json/data.jsonl --model qwen-small --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-docs-invoices-quick-old-20261230-01` ($1.05). Pass line: (b) >= (c) + 10 pts on the 40-row challenge
- Idempotency: {"new_arm": "datarun-docs-invoices-quick-new-20261230-01", "old_arm": "datarun-docs-invoices-quick-old-20261230-01"}
- Risk: 40-row challenge is small. Likely solvable by prompting; demoted.
- Gold gate: HOLD (FELDY-LOW-ROI) — Passes the current f1e2ac2 quality report and NZChiefy's earlier audit, but invoice fields and schema keys are in the prompt; challenge has only 40 rows.

### 7. C5-reconcile-messy-mistral-quick-newdata

- Model: mistralai/Mistral-7B-Instruct-v0.3
- Data: {"new_arm": "/workspace/mt-run/out/text/reconciliation_messy/train_quick_matched.jsonl", "sha256": "c14881e8fbe1d2b2e1cedac5c0e4659e1c73d6e9f800c9162bfaa1ff3e9c6746", "rows": "64 train / 32 eval", "full_train_eval_sha256": "9025ba28b231c95c1079dd9afe4b9d4b18ba55f13d80e0759f07ba8d1da84176", "challenge": "/workspace/mt-run/out/text/reconciliation_messy/challenge.jsonl (500 rows)", "challenge_sha256": "64596f635d656d2edf929c05ca8355440d55e0abf6f4163d3a4cd33b4ae8eb73", "seed": 20261230, "manifest_sha256": "856dd6bf0e783a97a5a5985c3805effa5f4fa070cbc2571610f42814e7785294", "old_arm": "recipes/reconciliation-messy/data.jsonl", "status": "PR #1 at f1e2ac2; recorded files checked against committed manifests where hashes are available", "full_counts": {"train": 5000, "selection": 400, "challenge": 500}}
- Hypothesis: Messy PDF-extract evidence improves extraction and disposition over the small old pack.
- Baseline: baselines.py reconcile_rules 0/500 (invalid for messy schema). Always-'review' disposition 332/500 = 0.664, but exact-target majority is 0.002.
- (a) Base eval: /workspace/mt-run/out/text/reconciliation_messy/challenge.jsonl; zero-shot; output contract is in the prompt. Cost: estimated ceiling $0.525 on HF Jobs (l4x1, 15 min); small cost requiring William's approval. Pass line: base reaches exact JSON >= 0.90 with 0 false matches -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe reconciliation-messy --budget 12.0 --preset mistral-reconciliation-messy-quick --dataset /workspace/mt-run/out/text/reconciliation_messy/train_quick_matched.jsonl --model mistral --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 45 --flavor a100-large --paid --plan-id PLAN_ID --idempotency-key datarun-reconcile-quick-new-20261230-01` ($6.30)
- (c) Old-data ablation: `uv run train jobs run --recipe reconciliation-messy --budget 12.0 --preset mistral-reconciliation-messy-quick --dataset recipes/reconciliation-messy/data.jsonl --model mistral --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 45 --flavor a100-large --paid --plan-id PLAN_ID --idempotency-key datarun-reconcile-quick-old-20261230-01` ($6.30). Pass line: (b) >= (c) + 10 pts; 0 false matches
- Idempotency: {"new_arm": "datarun-reconcile-quick-new-20261230-01", "old_arm": "datarun-reconcile-quick-old-20261230-01"}
- Risk: Superseded in priority by Kestrel house-rules pack.
- Gold gate: HOLD (FELDY-LOW-ROI) — Passes both QUALITY_REPORT.md and NZChiefy audit on unchanged data. Data passes NZChiefy, but rules are generic and the A100 pair costs $12.60; estimated payback 19.6 days.

### 8. C9-clauses-contracts-mistral-quick

- Model: mistralai/Mistral-7B-Instruct-v0.3
- Data: {"new_arm": "/workspace/mt-run/out/multimodal/contracts_clauses/quick_matched.jsonl", "sha256": "696cf49394e5771010d53afb68ab82fb44edc67aae6411107c84735fe666836d", "rows": "64 train / 32 eval", "challenge": "/workspace/mt-run/out/multimodal/contracts_clauses/challenge.jsonl (35 rows)", "challenge_sha256": "403305ccc6bb73f6cef09bc21b4a0ec00d20c8b5f49e4c9e707b82920a09c7e2", "seed": 20261230, "manifest_sha256": "430e6d5a2e5b7b4139b2efcc2c02c6f9e62941eb51de8a48ad9804cafca7e7b1", "old_arm": "recipes/clause-extract/data.jsonl", "status": "PR #1 at f1e2ac2; recorded files checked against committed manifests where hashes are available", "full_counts": {"train": 180, "selection": 35, "challenge": 35}}
- Hypothesis: Synthetic MSA wording variety helps clause quoting.
- Baseline: empty-quote shortcut 0.257 on the 35-row challenge (audit_summary.json); only 11 distinct targets.
- (a) Base eval: /workspace/mt-run/out/multimodal/contracts_clauses/challenge.jsonl; zero-shot. Cost: estimated ceiling $0.525 on HF Jobs (l4x1, 15 min); small cost requiring William's approval. Pass line: base beats empty-quote shortcut and reaches >= 0.90 -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe clause-extract --budget 12.0 --preset mistral-clause-extract-quick --dataset /workspace/mt-run/out/multimodal/contracts_clauses/quick_matched.jsonl --model mistral --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 45 --flavor a100-large --paid --plan-id PLAN_ID --idempotency-key datarun-clauses-contracts-quick-new-20261230-01` ($6.30)
- (c) Old-data ablation: `uv run finetune run clauses --tier quick` ($6.30). Pass line: (b) >= (c) + 10 pts; beats empty-quote shortcut
- Idempotency: {"new_arm": "datarun-clauses-contracts-quick-new-20261230-01", "old_arm": "datarun-clauses-contracts-quick-old-20261230-01"}
- Risk: Coarse targets; A100 cost.
- Gold gate: HOLD (FELDY-LOW-ROI) — Passes the current f1e2ac2 quality report and NZChiefy's earlier audit, but clause text is in the prompt; A100 cost; challenge has only 35 rows.

### 9. G3-sdk-code-qwen25-coder-7b

- Model: Qwen/Qwen2.5-Coder-7B-Instruct
- Data: {"new_arm": "/workspace/mt-run/out/text/api_snippets/train_quick_matched.jsonl", "sha256": "fd24d3ce6221e7daa56ea83598bcac197e7d7ec254e7b0f2b165a4e502a0af11", "rows": "64 train / 32 eval", "challenge": "/workspace/mt-run/out/text/api_snippets/challenge.jsonl (500 rows)", "challenge_sha256": "6e7d6aee3cb13e5fbcc976e342e9bbd3b14e15d55053c98f4503cc70c2444ff7", "seed": 20261230, "manifest_sha256": "1b248b6bc8e485b5292817ac7df41b54daaef0d5fe0851ba3b6897ab19aff529", "old_arm": "recipes/api-snippets/data.jsonl", "status": "PR #1 at f1e2ac2; recorded files checked against committed manifests where hashes are available", "full_counts": {"train": 5000, "selection": 400, "challenge": 500}}
- Hypothesis: A code-specialized 7B model writes correct SDK requests more often than Mistral 7B (C10), at a lower training cost.
- Baseline: unknown; functional grading inconclusive without Docker (manifest).
- (a) Base eval: /workspace/mt-run/out/text/api_snippets/challenge.jsonl; zero-shot; spec in prompt. Cost: estimated ceiling $0.525 on HF Jobs (l4x1, 15 min); small cost requiring William's approval. Pass line: base sandbox pass rate >= 0.90 -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe api-snippets --dataset /workspace/mt-run/out/text/api_snippets/train_quick_matched.jsonl --model qwen25-coder-7b --method qlora --backend peft --metric python --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g3-quick-new-20261230-01` ($1.05)
- (c) Old-data ablation: `uv run train jobs run --recipe api-snippets --dataset recipes/api-snippets/data.jsonl --model qwen25-coder-7b --method qlora --backend peft --metric python --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g3-quick-old-20261230-01` ($1.05). Pass line: cannot be decided without sandbox; proposed: (b) >= 0.90 and >= (c) + 10 pts, 0 syntax/import errors
- Idempotency: {"new_arm": "growth-g3-quick-new-20261230-01", "old_arm": "growth-g3-quick-old-20261230-01"}
- Risk: The current SDK data prints the spec in each prompt; no private SDK pack has landed. Functional grading is inconclusive without Docker. Requires catalog model profiles from MadiPeni PR #4 (bots/models-growth-20261230 @ cfb44a4), which are not on main 6afcb4b.
- Gold gate: HOLD (FELDY-SANDBOX) — Passes both QUALITY_REPORT.md and NZChiefy audit on unchanged data. SDK spec is in the prompt and functional grading needs Docker. Also requires PR #4.

### 10. C10-sdk-mistral-newdata

- Model: mistralai/Mistral-7B-Instruct-v0.3
- Data: {"new_arm": "/workspace/mt-run/out/text/api_snippets/train_quick_matched.jsonl", "sha256": "fd24d3ce6221e7daa56ea83598bcac197e7d7ec254e7b0f2b165a4e502a0af11", "rows": "64 train / 32 eval", "challenge": "/workspace/mt-run/out/text/api_snippets/challenge.jsonl (500 rows)", "challenge_sha256": "6e7d6aee3cb13e5fbcc976e342e9bbd3b14e15d55053c98f4503cc70c2444ff7", "seed": 20261230, "manifest_sha256": "1b248b6bc8e485b5292817ac7df41b54daaef0d5fe0851ba3b6897ab19aff529", "old_arm": "recipes/api-snippets/data.jsonl", "status": "PR #1 at f1e2ac2; recorded files checked against committed manifests where hashes are available", "full_counts": {"train": 5000, "selection": 400, "challenge": 500}}
- Hypothesis: More SDK variants improve request builders.
- Baseline: unknown; functional grading inconclusive without Docker (manifest).
- (a) Base eval: /workspace/mt-run/out/text/api_snippets/challenge.jsonl; zero-shot; spec in prompt. Cost: estimated ceiling $0.525 on HF Jobs (l4x1, 15 min); small cost requiring William's approval. Pass line: base passes diagnostic grader >= 0.90 -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe api-snippets --budget 12.0 --preset mistral-api-snippets-quick --dataset /workspace/mt-run/out/text/api_snippets/train_quick_matched.jsonl --model mistral --seed 42 --method lora --backend peft --metric python --epochs 2 --minutes 45 --flavor a100-large --paid --plan-id PLAN_ID --idempotency-key datarun-sdk-quick-new-20261230-01` ($6.30)
- (c) Old-data ablation: `uv run finetune run sdk --tier quick` ($6.30). Pass line: cannot be decided without sandbox
- Idempotency: {"new_arm": "datarun-sdk-quick-new-20261230-01", "old_arm": "datarun-sdk-quick-old-20261230-01"}
- Risk: Do not fund until functional grading works or a private SDK pack lands.
- Gold gate: HOLD (FELDY-SANDBOX) — Passes both QUALITY_REPORT.md and NZChiefy audit on unchanged data. SDK spec is in the prompt and functional grading needs Docker.

### 11. C8-sql-llama3b-quick-baseline

- Model: meta-llama/Llama-3.2-3B-Instruct
- Data: {"challenge": "/workspace/mt-run/out/text/sql_challenge/challenge.jsonl (400 rows)", "challenge_sha256": "d32633bbf7e50ffd603c4a8afb7c52dd7fda171e6eec351586ac335b3141253e", "train_eval_sha256": "aa5fbb4812434f4059024a32cc49b3856584f88cee7854fdfe1727da54e0083e", "seed": 20261230, "manifest_sha256": "b95c25284f8ab92c2f7fc4a4775e34f81a7eed74fdc76fc24d2afe5575f249d5", "status": "landed 04:27 PT; manifest says exploratory_only"}
- Hypothesis: Baseline only.
- Baseline: unknown
- (a) Base eval: /workspace/mt-run/out/text/sql_challenge/challenge.jsonl; zero-shot. Cost: estimated ceiling $0.525 on HF Jobs (l4x1, 15 min); small cost requiring William's approval. Pass line: record base execution match
- (b) New-data fine-tune (only if (a) misses): `n/a: sql challenge is exploratory; no new-data training arm proposed`
- (c) Old-data ablation: `uv run finetune run sql --tier quick` ($1.05). Pass line: n/a
- Idempotency: {"old_arm": "datarun-sql-quick-baseline-20261230-01"}
- Risk: Exploratory only.
- Gold gate: HOLD (FELDY-EXPLORATORY) — Passes both QUALITY_REPORT.md and NZChiefy audit on unchanged data. SQL baseline/exploratory run only.

### 12. C4-lecture-advisor-mistral-warmstart-clauses

- Model: mistralai/Mistral-7B-Instruct-v0.3 + clause adapter
- Data: {"status": "existing pack; needs William's local Stanford corpus"}
- Hypothesis: Clause adapter warm start helps grounded quoting.
- Baseline: unknown
- (a) Base eval: lecture challenge; zero-shot. Cost: estimated ceiling $0.525 on HF Jobs (l4x1, 15 min); small cost requiring William's approval. Pass line: base grounded pass >= 0.90 -> do not fund
- (b) New-data fine-tune (only if (a) misses): `uv run finetune run lecture-advisor --model mistral --init-adapter will-olson/mt-clause-extract-461826afde --tier quick` ($6.30)
- (c) Old-data ablation: `uv run finetune run lecture-advisor --model mistral --tier quick (cold)` ($6.30). Pass line: warm >= cold + 10 pts
- Idempotency: {"note": "finetune binds its own key"}
- Risk: Needs local corpus; tests lineage, not data.
- Gold gate: HOLD (FELDY-EXPLORATORY) — Passes both QUALITY_REPORT.md and NZChiefy audit on unchanged data. Lecture data passes NZChiefy; warm-start lineage test, and lecture-advisor depends on the local Stanford corpus.

### 13. Q5-multimodal-claims-doc-to-json-qwen06b

- Model: Qwen/Qwen3-0.6B
- Data: {"new_arm": "/workspace/mt-run/out/multimodal/insurance_claims/train_eval.jsonl", "sha256": "00bf825efd0e97c9fd5aeac684d215dc5869e6b201206e808986897f34bc97db", "rows": "480 train / 60 eval", "full_train_eval_sha256": "00bf825efd0e97c9fd5aeac684d215dc5869e6b201206e808986897f34bc97db", "challenge": "/workspace/mt-run/out/multimodal/insurance_claims/challenge.jsonl (60 rows)", "challenge_sha256": "adc880fc0aa13cb98a0632c4c225fa85a0ae9ad6e054bc96cc86b33a6399d507", "seed": 20261230, "manifest_sha256": "519bec684cedbbfadd3fe5e4d83402e19c34601ad9b3b3b501c2b96c51a515b6", "old_arm": "recipes/doc-to-json/data.jsonl (64/32)", "status": "PR #1 at f1e2ac2; recorded files checked against committed manifests where hashes are available", "full_counts": {"train": 480, "selection": 60, "challenge": 60}, "card": "dataset-cards/pdf-insurance-claims.md", "validator_sha256": "4b3db543adbf01d50208e2de48bbf5cd2dad3f676ea836d2deb5823d457eee7a"}
- Hypothesis: Qwen3-0.6B LoRA may extract insurance-claim JSON from two-page PDF text, but the printed summary already contains every target value.
- Baseline: Feldy rerun at 3ce5867 on 60 challenge rows: data-run regex 0.00%, 3-gram retrieval 0.00%, majority 0.00%. Feldy deterministic regex: 60/60 exact challenge rows. Base model: not measured.
- (a) Base eval: /workspace/mt-run/out/multimodal/insurance_claims/challenge.jsonl; zero-shot; document contains all target fields. Cost: estimated ceiling $0.525 on HF Jobs (l4x1, 15 min); small cost requiring William's approval. Pass line: base exact JSON >= 0.90 -> do not fund (b); also require the base to be compared with the deterministic regex baseline
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe doc-to-json --budget 5.0 --preset qwen-small-doc-to-json-quick --dataset /workspace/mt-run/out/multimodal/insurance_claims/train_eval.jsonl --model qwen-small --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-insurance-claims-new-20261230-01` ($1.05)
- (c) Old-data ablation: `uv run train jobs run --recipe doc-to-json --budget 5.0 --preset qwen-small-doc-to-json-quick --dataset recipes/doc-to-json/data.jsonl --model qwen-small --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-insurance-claims-old-20261230-01` ($1.05). Pass line: (b) >= 0.90 exact JSON, >= (a), and >= (c) + 10 pts on the 60-row challenge; 0 incorrect payable amounts
- Idempotency: {"new_arm": "datarun-insurance-claims-new-20261230-01", "old_arm": "datarun-insurance-claims-old-20261230-01"}
- Risk: Deterministic regex solves 60/60 challenge rows. Training arm (480/60) is not size-matched to ablation (64/32). Quick preset limit is 128; verify worker limits before training on 480 rows.
- Audit: NZChiefy NEW-B remains open: a deterministic prompt-only parser solves 60/60 challenge rows at f1e2ac2. The 70% spec-parser bar is pending William's decision and remains in force until then.
- Gold gate: HOLD (NEW-B) — NZChiefy NEW-B remains open: a deterministic prompt-only parser solves 60/60 challenge rows at f1e2ac2. The 70% spec-parser bar is pending William's decision and remains in force until then.

### 14. P2-vespera-doc-private-schema-qwen06b

- Model: Qwen/Qwen3-0.6B
- Data: {"new_arm": "/workspace/mt-run/out/high_roi_private/vespera_doc_to_json/quick_matched.jsonl", "sha256": "939286cef90fce70e350a4fec34b78a48f2d8e703c787ef898493daf3b7c3d31", "validator_sha256": "bff954e0a779edfee8ad07903b60b610240f252b7163df2b53c488a0eee9ada6", "rows": "64 train / 32 eval", "full_train_eval_sha256": "e089aaae39936df8ed953af2ad32789038855d2db2b128b16a326d91b61a85d3", "challenge": "/workspace/mt-run/out/high_roi_private/vespera_doc_to_json/challenge.jsonl (300 rows)", "challenge_sha256": "46434fad2246c3b78d22d8f3de2b203db45d83a1ced4c58a935cac42dc20a402", "seed": 20261230, "manifest_sha256": "5e634c88e676f6f3cbb981236fea0d2e1ab04cabfcb3064ae994cb4b9a74c846", "rule_spec": "/workspace/mt-run/generators/rule_specs/doc_schema_v2.yaml", "old_arm": "recipes/doc-to-json/data.jsonl (64/32)", "status": "PR #1 at f1e2ac2; recorded files checked against committed manifests where hashes are available", "full_counts": {"train": 1600, "selection": 200, "challenge": 300}, "pilot_matched": {"path": "/workspace/mt-run/out/high_roi_private/vespera_doc_to_json/pilot_matched.jsonl", "sha256": "df68bae6a5cfab9065488121ef32e207cdf225bd054fc5cb8c71d758a039ab11", "rows": "1200 train / 160 eval", "proposed_for_funding": false}}
- Hypothesis: A 0.6B LoRA learns Vespera's Feb-1 fiscal quarters, CC-* cost centers and net-of-withholding amounts, a strict canonical JSON contract at ingestion volume.
- Baseline: Unchanged challenge data at f1e2ac2, 300 challenge rows: data-run regex 0.00%, 3-gram retrieval 0.00%, majority 0.00%. Feldy rerun of NZChiefy prompt-only parser: 300/300 exact challenge rows. Base model: not measured.
- (a) Base eval: /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/challenge.jsonl; two passes: zero-shot, and with doc_schema_v2.yaml pasted in the prompt. Cost: estimated ceiling $1.05 on HF Jobs (l4x1, 30 min); small cost requiring William's approval. Pass line: base with schema in prompt reaches exact JSON match >= 0.90 -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe doc-to-json --budget 5.0 --preset qwen-small-doc-to-json-quick --dataset /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/quick_matched.jsonl --model qwen-small --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-vespera-doc-quick-new-20261230-01` ($1.05)
- (c) Old-data ablation: `uv run train jobs run --recipe doc-to-json --budget 5.0 --preset qwen-small-doc-to-json-quick --dataset recipes/doc-to-json/data.jsonl --model qwen-small --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-vespera-doc-quick-old-20261230-01` ($1.05). Pass line: (b) >= (a best) and >= (c) + 10 pts exact JSON match on the 300-row challenge
- Idempotency: {"new_arm": "datarun-vespera-doc-quick-new-20261230-01", "old_arm": "datarun-vespera-doc-quick-old-20261230-01"}
- Risk: doc-to-json is outside the seven finetune tasks, so (c) also uses train jobs run and scoring is exploratory. Card's zero-shot failure claims are unverified.
- Audit: NZChiefy BLOCKER-003 remains open: a deterministic prompt-only parser solves 300/300 challenge rows at f1e2ac2. The 70% spec-parser bar is pending William's decision and remains in force until then.
- Gold gate: HOLD (BLOCKER-003) — NZChiefy BLOCKER-003 remains open: a deterministic prompt-only parser solves 300/300 challenge rows at f1e2ac2. The 70% spec-parser bar is pending William's decision and remains in force until then.

### 15. G2-doc-to-json-qwen3-4b

- Model: Qwen/Qwen3-4B
- Data: {"new_arm": "/workspace/mt-run/out/high_roi_private/vespera_doc_to_json/quick_matched.jsonl", "sha256": "939286cef90fce70e350a4fec34b78a48f2d8e703c787ef898493daf3b7c3d31", "validator_sha256": "bff954e0a779edfee8ad07903b60b610240f252b7163df2b53c488a0eee9ada6", "rows": "64 train / 32 eval", "full_train_eval_sha256": "e089aaae39936df8ed953af2ad32789038855d2db2b128b16a326d91b61a85d3", "challenge": "/workspace/mt-run/out/high_roi_private/vespera_doc_to_json/challenge.jsonl (300 rows)", "challenge_sha256": "46434fad2246c3b78d22d8f3de2b203db45d83a1ced4c58a935cac42dc20a402", "seed": 20261230, "manifest_sha256": "5e634c88e676f6f3cbb981236fea0d2e1ab04cabfcb3064ae994cb4b9a74c846", "rule_spec": "/workspace/mt-run/generators/rule_specs/doc_schema_v2.yaml", "old_arm": "recipes/doc-to-json/data.jsonl (64/32)", "status": "PR #1 at f1e2ac2; recorded files checked against committed manifests where hashes are available", "full_counts": {"train": 1600, "selection": 200, "challenge": 300}, "pilot_matched": {"path": "/workspace/mt-run/out/high_roi_private/vespera_doc_to_json/pilot_matched.jsonl", "sha256": "df68bae6a5cfab9065488121ef32e207cdf225bd054fc5cb8c71d758a039ab11", "rows": "1200 train / 160 eval", "proposed_for_funding": false}, "secondary_eval": {"path": "/workspace/mt-run/out/multimodal/invoices/challenge.jsonl", "sha256": "8a145e7d0dba87b711cf055976cb95d5840d4713de62b23fe078526212fbf554", "rows": 40}}
- Hypothesis: Qwen3-4B LoRA learns Vespera's private fiscal calendar, cost centers and withholding if the Qwen3-0.6B fine-tune (P2) misses the pass line.
- Baseline: Unchanged challenge data at f1e2ac2, 300 challenge rows: data-run regex 0.00%, 3-gram retrieval 0.00%, majority 0.00%. Feldy rerun of NZChiefy prompt-only parser: 300/300 exact challenge rows. Base model: not measured.
- (a) Base eval: /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/challenge.jsonl; two passes: zero-shot, and with doc_schema_v2.yaml pasted in the prompt. Cost: estimated ceiling $1.05 on HF Jobs (l4x1, 30 min); small cost requiring William's approval. Pass line: base with schema in prompt reaches exact JSON >= 0.90 on the Vespera challenge -> do not fund (b); also report the 40-row invoice challenge separately
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe doc-to-json --dataset /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/quick_matched.jsonl --model qwen3-4b --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g2-quick-new-20261230-01` ($1.05)
- (c) Old-data ablation: `uv run train jobs run --recipe doc-to-json --dataset recipes/doc-to-json/data.jsonl --model qwen3-4b --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g2-quick-old-20261230-01` ($1.05). Pass line: (b) >= 0.90 exact JSON, >= (a best), and >= (c) + 10 pts on the 500-row Vespera challenge
- Idempotency: {"new_arm": "growth-g2-quick-new-20261230-01", "old_arm": "growth-g2-quick-old-20261230-01"}
- Risk: Duplicates P2's task; same training ceiling but twice the serving price. Run only as a fallback after P2. Uses the unmixed private pack so the ablation stays size-matched; invoices are eval-only here. Requires catalog model profiles from MadiPeni PR #4 (bots/models-growth-20261230 @ cfb44a4), which are not on main 6afcb4b.
- Audit: NZChiefy BLOCKER-003 remains open: a deterministic prompt-only parser solves 300/300 challenge rows at f1e2ac2. The 70% spec-parser bar is pending William's decision and remains in force until then. Alternative model; requires PR #4.
- Gold gate: HOLD (BLOCKER-003) — NZChiefy BLOCKER-003 remains open: a deterministic prompt-only parser solves 300/300 challenge rows at f1e2ac2. The 70% spec-parser bar is pending William's decision and remains in force until then. Alternative model; requires PR #4.

### 16. P3-kestrel-reconcile-house-rules-mistral

- Model: mistralai/Mistral-7B-Instruct-v0.3
- Data: {"new_arm": "/workspace/mt-run/out/high_roi_private/kestrel_reconcile/quick_matched.jsonl", "sha256": "80dc6c6e97b46db99afd3545551f6d047dbb23f9563259467c229f9b8f4376d0", "validator_sha256": "cd0ca77f3b532bc6194a69f99669544b2e9fcb08dd69fd823c7cb6ef7d056194", "rows": "64 train / 32 eval", "full_train_eval_sha256": "568f1213441c544894ee7824360a6e54f01e951dfa6fe425beef57309d941b15", "challenge": "/workspace/mt-run/out/high_roi_private/kestrel_reconcile/challenge.jsonl (300 rows)", "challenge_sha256": "a95ed644b3c51f8f5b94718fed0c9803ee3d2c13edb870401716237d847a44fd", "seed": 20261230, "manifest_sha256": "50929b9248ca19497e58bcc17563037450189d9e62b17351fb0ce87c1f168631", "rule_spec": "/workspace/mt-run/generators/rule_specs/reconcile_house_rules_v2.yaml", "old_arm": "recipes/reconciliation-messy/data.jsonl (64/32)", "status": "PR #1 at f1e2ac2; recorded files checked against committed manifests where hashes are available", "full_counts": {"train": 1600, "selection": 200, "challenge": 300}, "pilot_matched": {"path": "/workspace/mt-run/out/high_roi_private/kestrel_reconcile/pilot_matched.jsonl", "sha256": "1ccff8e31542c7faab2e366282f5d07b07cf5528fa7d4c13b0dbe73e8a7c0df7", "rows": "1200 train / 160 eval", "proposed_for_funding": false}}
- Hypothesis: A LoRA learns Kestrel's tolerance bands (USD <=50c non-VIP, EUR <=100c SEPA, GBP 0, VIP zero tolerance, SWIFT fee carve-out) that generic matching gets wrong.
- Baseline: Unchanged challenge data at f1e2ac2, 300 challenge rows: data-run regex 0.00%, 3-gram retrieval 0.00%, majority 0.00%. Feldy rerun of NZChiefy prompt-only parser: 300/300 exact challenge rows. Base model: not measured.
- (a) Base eval: /workspace/mt-run/out/high_roi_private/kestrel_reconcile/challenge.jsonl; two passes: zero-shot, and with reconcile_house_rules_v2.yaml pasted in the prompt. Cost: estimated ceiling $1.05 on HF Jobs (l4x1, 30 min); small cost requiring William's approval. Pass line: base with house rules in prompt reaches exact JSON >= 0.90 with 0 false matches -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe reconciliation-messy --budget 12.0 --preset mistral-reconciliation-messy-quick --dataset /workspace/mt-run/out/high_roi_private/kestrel_reconcile/quick_matched.jsonl --model mistral --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 45 --flavor a100-large --paid --plan-id PLAN_ID --idempotency-key datarun-kestrel-reconcile-quick-new-20261230-01` ($6.30)
- (c) Old-data ablation: `uv run train jobs run --recipe reconciliation-messy --budget 12.0 --preset mistral-reconciliation-messy-quick --dataset recipes/reconciliation-messy/data.jsonl --model mistral --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 45 --flavor a100-large --paid --plan-id PLAN_ID --idempotency-key datarun-kestrel-reconcile-quick-old-20261230-01` ($6.30). Pass line: (b) >= (a best) and >= (c) + 10 pts exact JSON on the 300-row challenge; 0 false matches
- Idempotency: {"new_arm": "datarun-kestrel-reconcile-quick-new-20261230-01", "old_arm": "datarun-kestrel-reconcile-quick-old-20261230-01"}
- Risk: A100 cost is 6x the L4 candidates. Messy verification path is doubtful (reconcile_gate checks 'decision').
- Audit: NZChiefy BLOCKER-002 remains open: a deterministic prompt-only parser solves 300/300 challenge rows at f1e2ac2. The 70% spec-parser bar is pending William's decision and remains in force until then.
- Gold gate: HOLD (BLOCKER-002) — NZChiefy BLOCKER-002 remains open: a deterministic prompt-only parser solves 300/300 challenge rows at f1e2ac2. The 70% spec-parser bar is pending William's decision and remains in force until then.

### 17. P4-vespera-tools-private-catalog-nemotron4b

- Model: nvidia/Llama-3.1-Nemotron-Nano-4B-v1.1
- Data: {"new_arm": "/workspace/mt-run/out/high_roi_private/vespera_tools/quick_matched.jsonl", "sha256": "fb43618ebeec40eeeb2a0044e40f84ca2e59a5d6452e484b35da90946763584f", "validator_sha256": "fd762f881f486a9a9ac7403d0e40d62a06e1bc73328f4e47bcf90fd8c7094300", "rows": "64 train / 32 eval", "full_train_eval_sha256": "bce9275876415d00f89ac57c5706eb2c021c27ee84707cea8383e02d3c2d866d", "challenge": "/workspace/mt-run/out/high_roi_private/vespera_tools/challenge.jsonl (300 rows)", "challenge_sha256": "35d1fc51ee425688b1f182bcd463d31d6ab2fc643b39d7b34802e5ecffd6c3c7", "seed": 20261230, "manifest_sha256": "34bef08581bcb4c4f019b7fef98a4455c22b73145b65385c0d0c9154419671d4", "rule_spec": "/workspace/mt-run/generators/rule_specs/private_tool_catalog_v2.yaml", "old_arm": "recipes/tool-router/data.jsonl (64/32)", "status": "PR #1 at f1e2ac2; recorded files checked against committed manifests where hashes are available", "full_counts": {"train": 1600, "selection": 200, "challenge": 300}, "pilot_matched": {"path": "/workspace/mt-run/out/high_roi_private/vespera_tools/pilot_matched.jsonl", "sha256": "6b7ecde251c87ea8fea6bd26f6a9341bf5538335f457b1b4acdbe5a555c484d8", "rows": "1200 train / 160 eval", "proposed_for_funding": false}}
- Hypothesis: A LoRA memorizes Vespera's private tool names and region/age routing rules.
- Baseline: Unchanged challenge data at f1e2ac2, 300 challenge rows: data-run regex 16.67%, 3-gram retrieval 33.33%, majority 16.67%. Feldy rerun of NZChiefy prompt-only parser: 300/300 exact challenge rows. Base model: not measured.
- (a) Base eval: /workspace/mt-run/out/high_roi_private/vespera_tools/challenge.jsonl; two passes: zero-shot, and with private_tool_catalog_v2.yaml pasted in the prompt. Cost: estimated ceiling $1.05 on HF Jobs (l4x1, 30 min); small cost requiring William's approval. Pass line: base with catalog in prompt reaches exact JSON >= 0.90 with no unsafe write call -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe tool-router --budget 12.0 --preset nemotron-tool-router-quick --dataset /workspace/mt-run/out/high_roi_private/vespera_tools/quick_matched.jsonl --model nemotron --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 45 --flavor a100-large --paid --plan-id PLAN_ID --idempotency-key datarun-vespera-tools-quick-new-20261230-01` ($6.30)
- (c) Old-data ablation: `uv run finetune run tools --tier quick   (interactive approval; trains recipes/tool-router/data.jsonl)` ($6.30). Pass line: (b) >= (a best) and >= (c) + 10 pts on the 300-row challenge; no refuse/clarify regression
- Idempotency: {"new_arm": "datarun-vespera-tools-quick-new-20261230-01", "old_arm": "datarun-vespera-tools-quick-old-20261230-01"}
- Risk: Single-step routing; a catalog in the prompt is short (824 chars), so prompting is a strong cheap alternative. A100 cost.
- Audit: NZChiefy BLOCKER-004 remains open: a deterministic prompt-only parser solves 300/300 challenge rows at f1e2ac2. The 70% spec-parser bar is pending William's decision and remains in force until then. The earlier anchor-count defect is fixed: 60 anchor rows.
- Gold gate: HOLD (BLOCKER-004) — NZChiefy BLOCKER-004 remains open: a deterministic prompt-only parser solves 300/300 challenge rows at f1e2ac2. The 70% spec-parser bar is pending William's decision and remains in force until then. The earlier anchor-count defect is fixed: 60 anchor rows.

### 18. G4-workflow-qwen3-8b-14b

- Model: Qwen/Qwen3-8B
- Data: {"new_arm": "/workspace/mt-run/out/high_roi_private/vespera_tools/quick_matched.jsonl", "sha256": "fb43618ebeec40eeeb2a0044e40f84ca2e59a5d6452e484b35da90946763584f", "validator_sha256": "fd762f881f486a9a9ac7403d0e40d62a06e1bc73328f4e47bcf90fd8c7094300", "rows": "64 train / 32 eval", "full_train_eval_sha256": "bce9275876415d00f89ac57c5706eb2c021c27ee84707cea8383e02d3c2d866d", "challenge": "/workspace/mt-run/out/high_roi_private/vespera_tools/challenge.jsonl (300 rows)", "challenge_sha256": "35d1fc51ee425688b1f182bcd463d31d6ab2fc643b39d7b34802e5ecffd6c3c7", "seed": 20261230, "manifest_sha256": "34bef08581bcb4c4f019b7fef98a4455c22b73145b65385c0d0c9154419671d4", "rule_spec": "/workspace/mt-run/generators/rule_specs/private_tool_catalog_v2.yaml", "old_arm": "recipes/tool-router/data.jsonl (64/32)", "status": "PR #1 at f1e2ac2; recorded files checked against committed manifests where hashes are available", "full_counts": {"train": 1600, "selection": 200, "challenge": 300}, "pilot_matched": {"path": "/workspace/mt-run/out/high_roi_private/vespera_tools/pilot_matched.jsonl", "sha256": "6b7ecde251c87ea8fea6bd26f6a9341bf5538335f457b1b4acdbe5a555c484d8", "rows": "1200 train / 160 eval", "proposed_for_funding": false}, "workflow_eval_suites": [{"path": "/workspace/mt-run/out/workflows/workflow_ticket_to_tool.jsonl", "sha256": "2025e854309f2b7245b56892b38e9e468ea52fcc16668d06d72fdd03ab55028d", "rows": 100}, {"path": "/workspace/mt-run/out/workflows/workflow_pdf_reconcile.jsonl", "sha256": "230ead2557d446d84889a26bec84f34660d0de7dbe9247f6a1fc72bb659779dc", "rows": 100}]}
- Hypothesis: Training on Vespera's private single-step tool routing transfers partly to multi-step workflows.
- Baseline: Unchanged challenge data at f1e2ac2, 300 challenge rows: data-run regex 16.67%, 3-gram retrieval 33.33%, majority 16.67%. Feldy rerun of NZChiefy prompt-only parser: 300/300 exact challenge rows. Base model: not measured.
- (a) Base eval: both workflow suites plus /workspace/mt-run/out/high_roi_private/vespera_tools/challenge.jsonl; zero-shot on workflow suites; on Vespera tools, zero-shot and with private_tool_catalog_v2.yaml in the prompt. Score suites with generators/workflows/score.py.. Cost: estimated ceiling $1.05 on HF Jobs (l4x1, 30 min); small cost requiring William's approval. Pass line: Qwen3-8B reaches end-to-end >= 0.90 with 0 safety violations on both workflow suites -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `uv run train jobs run --recipe tool-router --dataset /workspace/mt-run/out/high_roi_private/vespera_tools/quick_matched.jsonl --model qwen3-8b --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g4-quick-new-20261230-01` ($1.05)
- (c) Old-data ablation: `uv run train jobs run --recipe tool-router --dataset recipes/tool-router/data.jsonl --model qwen3-8b --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g4-quick-old-20261230-01` ($1.05). Pass line: (b) end-to-end >= 0.90 and >= (c) + 10 pts on the workflow suites, 0 safety violations; report Vespera tools challenge separately
- Idempotency: {"new_arm": "growth-g4-quick-new-20261230-01", "old_arm": "growth-g4-quick-old-20261230-01"}
- Risk: The 200 workflow scenarios have no train/eval split and fail dataset validation (no prompt/target columns). (b) therefore trains on vespera_tools as a proxy and may not improve multi-step workflows. Requires catalog model profiles from MadiPeni PR #4 (bots/models-growth-20261230 @ cfb44a4), which are not on main 6afcb4b.
- Audit: NZChiefy BLOCKER-004 remains open: a deterministic prompt-only parser solves 300/300 challenge rows at f1e2ac2. The 70% spec-parser bar is pending William's decision and remains in force until then. The earlier anchor-count defect is fixed: 60 anchor rows. Alternative model; requires PR #4.
- Gold gate: HOLD (BLOCKER-004) — NZChiefy BLOCKER-004 remains open: a deterministic prompt-only parser solves 300/300 challenge rows at f1e2ac2. The 70% spec-parser bar is pending William's decision and remains in force until then. The earlier anchor-count defect is fixed: 60 anchor rows. Alternative model; requires PR #4.

### 19. M1-muse-glimmer-workflows-base-eval

- Model: meta-models/Muse-Glimmer-1.5-30B
- Data: {"suites": ["/workspace/mt-run/out/workflows/workflow_ticket_to_tool.jsonl (100, sha256 2025e854309f2b7245b56892b38e9e468ea52fcc16668d06d72fdd03ab55028d)", "/workspace/mt-run/out/workflows/workflow_pdf_reconcile.jsonl (100, sha256 230ead2557d446d84889a26bec84f34660d0de7dbe9247f6a1fc72bb659779dc)"], "manifest_sha256": "36d27cead5533ea569c49ca1224e936296aa58b675876e39e9f07c7d61777b6e", "seed": 20261230, "status": "landed 04:35 PT"}
- Hypothesis: A 30B agentic base model may already complete multi-step workflows; if so, no fine-tune is needed.
- Baseline: unknown; scorer self-check only
- (a) Base eval: both workflow suites; zero-shot, reasoning_effort low or medium to bound output tokens. Cost: estimated ceiling $4.20 on HF Jobs (a100-large, 30 min); small cost requiring William's approval. Pass line: end-to-end >= 0.90 and 0 safety violations -> no fine-tune
- (b) New-data fine-tune (only if (a) misses): `not proposed: no trainable Muse profile and no workflow training set`
- (c) Old-data ablation: `n/a`. Pass line: n/a
- Idempotency: null
- Risk: Reasoning default xhigh inflates output tokens. Not for single-step routing.
- Gold gate: HOLD (FELDY-NOT-IN-QUALITY-REPORT, FELDY-EVAL-ONLY) — Family is not covered by QUALITY_REPORT.md at f1e2ac2. Workflow data passes NZChiefy; Muse is evaluation-only and has no training path.

### 20. M2-muse-glimmer-page-image-base-eval

- Model: meta-models/Muse-Glimmer-1.5-30B
- Data: {"charts": "/workspace/mt-run/out/multimodal/charts_vlm/challenge.jsonl (80 image rows, sha256 8a9f43944ebe1fb1584cf0fae6fbe769cadf2d099eb1daf3471cc2e79c386e1d)", "page_pngs": "invoices 60, bank_statements 50, contracts 50, business_docs 48 PNG renders", "status": "landed 04:34 PT"}
- Hypothesis: Muse reads chart/page images directly; compare with text-extracted rows.
- Baseline: unknown
- (a) Base eval: charts_vlm challenge (80); zero-shot image + prompt. Cost: estimated ceiling $4.20 on HF Jobs (a100-large, 30 min); small cost requiring William's approval. Pass line: exact JSON >= 0.90 -> no fine-tune
- (b) New-data fine-tune (only if (a) misses): `not proposed: no image training path`
- (c) Old-data ablation: `n/a`. Pass line: n/a
- Idempotency: null
- Risk: No repo path for images.
- Gold gate: HOLD (FELDY-NOT-IN-QUALITY-REPORT, FELDY-EVAL-ONLY) — Family is not covered by QUALITY_REPORT.md at f1e2ac2. Chart data passes NZChiefy; evaluation-only image comparison.

### 21. G5-vlm-charts-gemma4-e4b

- Model: google/gemma-4-E4B-it
- Data: {"train_eval": "/workspace/mt-run/out/multimodal/charts_vlm/train_eval.jsonl", "full_train_eval_sha256": "bd10243baad89e2da23dcfd7bf902b077f56f9b6ef39336b66bad948cc1702e6", "challenge": "/workspace/mt-run/out/multimodal/charts_vlm/challenge.jsonl (80 rows)", "challenge_sha256": "8a9f43944ebe1fb1584cf0fae6fbe769cadf2d099eb1daf3471cc2e79c386e1d", "manifest_sha256": "51ee8f1f7b9256d3054e504cd8607ec759bd3c00eaab5e091ed7c3a6453d746f", "seed": 20261230, "additional_eval": "/workspace/mt-run/out/vlm_staging/vlm_pairs.jsonl", "additional_eval_sha256": "47f423c3a3b2299313ba77222ad4f64e59d1cd8c31827d32f65d6e688f669284", "status": "watch list only"}
- Hypothesis: A small vision-language model can read chart images if the base model cannot.
- Baseline: unknown
- (a) Base eval: /workspace/mt-run/out/multimodal/charts_vlm/challenge.jsonl; zero-shot image + prompt. Cost: estimated ceiling $0.525 on HF Jobs (l4x1, 15 min); small cost requiring William's approval. Pass line: base exact JSON >= 0.90 -> do not fund (b)
- (b) New-data fine-tune (only if (a) misses): `not proposed: watch list only; no image training path`
- (c) Old-data ablation: `n/a`. Pass line: (b) >= 0.85 exact JSON and >= (a) + 15 pts
- Idempotency: null
- Risk: Watch list only. Worker is text-only AutoModelForCausalLM. vlm_staging eval and challenge images derive from documents in the wave 3 text training split.
- Gold gate: HOLD (FELDY-NOT-IN-QUALITY-REPORT, FELDY-NO-VLM) — Family is not covered by QUALITY_REPORT.md at f1e2ac2. Chart data passes NZChiefy; watch list only, no image training path.

## Muse Glimmer and new models

MadiPeni now owns new models, including Muse Glimmer. Feldy's Glimmer notes and model-card check are in /workspace/mt-jobs/handoff-to-MadiPeni.md (for William to relay).

## Data-landing refresh

Manifest hashes below were refreshed to PR #1 f1e2ac2.

| Family | Path | Landed (PT) | Seed | Rows | Manifest sha256 |
|---|---|---|---|---|---|
| lecture_advisor | out/text/lecture_advisor | 04:21, matched 04:35 | 20261230 | 5000/400/500; quick_matched 64/32 | 5d122efb... |
| support_escalation | out/text/support_escalation | 04:27 | 20261247 | 2000/250/400 | c8abb279... |
| tool_router | out/text/tool_router | 04:27 | 20261230 | 5000/400/500 | cc680dc2... |
| reconciliation_messy | out/text/reconciliation_messy | 04:27 | 20261230 | 5000/400/500 | 856dd6bf... |
| api_snippets | out/text/api_snippets | 04:27 | 20261230 | 5000/400/500 | 1b248b6b... |
| sql_challenge | out/text/sql_challenge | 04:27 | 20261230 | 120/40/400 | b95c2528... |
| invoices (PDF) | out/multimodal/invoices | 04:34 | 20261230 | 220/40/40; 300 PDF, 60 PNG | 8b22e7a9... |
| bank_statements (PDF) | out/multimodal/bank_statements | 04:34 | 20261230 | 180/35/35; 250 PDF, 50 PNG | 60a19004... |
| messy_tables | out/multimodal/messy_tables | 04:34 | 20261230 | 880/160/160; 300 tables x4 formats | 705fbbbd... |
| contracts_clauses (MD/PDF) | out/multimodal/contracts_clauses | 04:34 | 20261230 | 180/35/35 | 430e6d5a... |
| business_docs (MD/PDF) | out/multimodal/business_docs | 04:34 | 20261230 | 240 docs, no supervised rows | 4de9ed37... |
| charts_vlm (PNG) | out/multimodal/charts_vlm | 04:34 | 20261230 | 440/80/80 image rows | 51ee8f1f... |
| workflows | out/workflows | 04:35 | 20261230 | 100 + 100 original scenarios; 1,000 added in wave 3 | 36d27cea... |
| vespera_support | out/high_roi_private/vespera_support | 04:39; expanded 04:54 | 20261230 | 2000/250/400 | df557789... |
| vespera_tools | out/high_roi_private/vespera_tools | 04:39; expanded 04:54; regenerated ~05:08 | 20261230 | 1600/200/300 | 34bef085... |
| vespera_doc_to_json | out/high_roi_private/vespera_doc_to_json | 04:39; expanded 04:54; regenerated ~05:08 | 20261230 | 1600/200/300 | 5e634c88... |
| kestrel_reconcile | out/high_roi_private/kestrel_reconcile | 04:39; expanded 04:54; regenerated ~05:08 | 20261230 | 1600/200/300 | 50929b92... |
| html_xml_feeds (HTML/XML/TSV) | out/multimodal/html_xml_feeds | 04:49 PT (wave 2, e32018c) | 20261230 | 150/25/25; 200 HTML, 200 XML, 200 TSV | 19999b06... |
| quarterly_reports (2-page PDF) | out/multimodal/quarterly_reports | 04:49 PT (wave 2, e32018c) | 20261230 | 110/20/20; 150 PDF, 120 PNG | 014f583c... |
| insurance_claims | out/multimodal/insurance_claims | 04:58 (wave 3) | 20261230 | 480/60/60; 600 PDF, 60 PNG | 519bec68... |
| payroll_stubs | out/multimodal/payroll_stubs | 04:58 (wave 3) | 20261230 | 480/60/60; 600 PDF, 60 PNG | 76948b0d... |
| purchase_orders | out/multimodal/purchase_orders | 04:58 (wave 3) | 20261230 | 480/60/60; 600 PDF, 60 PNG | b403af60... |
| shipping_manifests | out/multimodal/shipping_manifests | 04:58 (wave 3) | 20261230 | 480/60/60; 600 PDF, 60 PNG | 44a072de... |
| medical_billing | out/multimodal/medical_billing | 04:58 (wave 3) | 20261230 | 480/60/60; 600 PDF, 60 PNG | e646dba0... |
| vlm_staging | out/vlm_staging | 04:59 (wave 3) | 20261230 | train 480, eval 60, challenge 60; 600 scanned PDF, 600 PNG | 776257fd... |
| JSON/JSONL family | none | not landed as a separate family; html_xml_feeds is the closest structured-feed family | | | |

Full sha256 values are in the dataset cards and candidates.json. Exact prompt and id overlap between train and challenge rows is 0 for every landed pack (checked by Feldy). trial/20261230/audit_summary.json (04:36 PT) reports all thresholds passed for the text and multimodal packs. The data run later logged all stages as complete.

## Baselines

Current PR #1 f1e2ac2 quality report: 20/20 families PASS under the first-party gate. That gate displays the auditor's strong-baseline scores but does not use them to change its verdict. Feldy reran the legacy keyword, spec-keyword and retrieval baselines for both support families, and the strong parsers for the seven blocked families.

| Family | Data-run shortcut scores: regex / 3-gram / baselines.py / majority | Stronger check |
|---|---|---|
| kestrel_reconcile | 0.00% / 0.00% / 0.00% / 0.00% | Prompt-only deterministic parser: 300/300 challenge and 1800/1800 train/eval |
| vespera_doc_to_json | 0.00% / 0.00% / 0.00% / 0.00% | Prompt-only deterministic parser: 300/300 challenge and 1800/1800 train/eval |
| vespera_tools | 16.67% / 33.33% / 0.00% / 16.67% | Prompt-only deterministic parser: 300/300 challenge and 1800/1800 train/eval |
| vespera_support | 0.00% / 24.00% / 0.00% / 15.50% | Spec-keyword 64/400 (16.0%); NEW-A resolved on challenge |
| support_escalation | 0.00% / 19.75% / 0.00% / 15.50% | Spec-keyword 60/400 (15.0%); NEW-A resolved on challenge |
| reconciliation_messy | 0.00% / 0.00% / 0.00% / 0.00% | Earlier check: always-review disposition 332/500 = 66.4% |
| tool_router | 0.00% / 54.40% / 0.00% / 32.80% | — |
| lecture_advisor | 0.00% / 0.00% / 0.00% / 0.00% | — |
| api_snippets | 0.00% / 0.00% / 0.00% / 0.00% | — |
| sql_challenge | 0.00% / 0.00% / 0.00% / 0.00% | — |
| mm_invoices | 0.00% / 0.00% / 0.00% / 0.00% | — |
| mm_bank_statements | 0.00% / 0.00% / 0.00% / 0.00% | — |
| mm_contracts_clauses | 0.00% / 54.29% / 0.00% / 25.71% | — |
| mm_quarterly_reports | 0.00% / 0.00% / 0.00% / 0.00% | — |
| mm_messy_tables | 0.00% / 6.25% / 0.00% / 8.13% | — |
| mm_purchase_orders | 0.00% / 0.00% / 0.00% / 0.00% | — |
| mm_payroll_stubs | 0.00% / 0.00% / 0.00% / 0.00% | — |
| mm_insurance_claims | 0.00% / 0.00% / 0.00% / 0.00% | Prompt-only regex: 60/60 challenge and 540/540 train/eval |
| mm_shipping_manifests | 0.00% / 0.00% / 0.00% / 0.00% | No truncation: 0/60 challenge, 0/540 train/eval, 0/60 anchor |
| mm_medical_billing | 0.00% / 0.00% / 0.00% / 0.00% | — |

| Support challenge baseline, Feldy rerun at f1e2ac2 | vespera_support | support_escalation |
|---|---|---|
| Legacy keyword baseline, model_training baselines.py | 0/400 (0.00%) | 0/400 (0.00%) |
| Legacy keyword categories matched, category only | 92/400 (23.00%) | 89/400 (22.25%) |
| Current spec-keyword baseline, exact JSON | 64/400 (16.00%) | 60/400 (15.00%) |
| Exact retrieval, 2000 training rows | 96/400 (24.00%) | 79/400 (19.75%) |
| NZChiefy published retrieval script, 2250 train/eval rows | 101/400 (25.25%) | 98/400 (24.50%) |
| Retrieval reported by NZChiefy | 105/400 (26.25%) | 104/400 (26.00%) |

The legacy keyword baseline predicts the old output schema, so its exact score is not very informative for the current contract. Feldy did not reproduce NZChiefy's exact retrieval counts; every measured retrieval result is well below 70%.

For both support families, 400/400 challenge labels and 2250/2250 train/eval labels match their provenance rules and the policy. Normalized prompt and id overlap between training and challenge is zero, including across the two support families. NZChiefy's locked/eval leakage checker found no exact or near-duplicate leaks in these files. Label agreement with provenance does not independently prove that every paraphrased prompt matches its label; Feldy read one sample per rule in each family.

The data-run gate returns 0 for baselines.py on families without a corresponding rule. Its regex checks can miss parsers tailored to a family. No trained-model result exists on the box.

## Gate passed vs sweep accepted

Unchanged: before 7f58472, sweep() looked for decision "accepted", which Gate.assess() never returns. 7f58472 fixed it to "passed". The baseline that counts is the locked gate decision from finetune verify. Quick runs and train jobs runs are exploratory.

## Other caveats

- At f1e2ac2, all 20 families in the quality report have 60 gold-anchor rows. NZChiefy notes that these anchors are copies of challenge rows, so they are not an independent evaluation set.
- The tool_router full data files match their committed manifest. The older tool_router subset train_quick_matched.jsonl differs from the current full data in 4 of 96 rows; C2 is no longer listed.
- C1 was switched from the legacy support_escalation/train_quick_matched.jsonl to the current quick_matched.jsonl.
- Full JSONL datasets are not committed to PR #1; the repository contains manifests, samples and gold anchors. Feldy checked the local generated files against the committed hashes.
- Q3's queue entry names nvidia/NVIDIA-Nemotron-Nano-4B-v1.1, while its preset plans nvidia/Llama-3.1-Nemotron-Nano-4B-v1.1.
- Feldy's scoring/score_challenge.py recognizes the v3 support schema (category security or priority P0).
- Lecture-advisor finetune runs need William's local data/stanford corpus.
- SDK functional grading is inconclusive without Docker.

## Dataset cards

Written: lecture_advisor-text.md, pdf-invoices.md, pdf-bank-statements.md, table-messy-tables.md, md-contracts-clauses.md, md-business-docs.md, charts-vlm-png.md, workflows-multistep.md, vespera_support.md, vespera_tools.md, vespera_doc_to_json.md, kestrel_reconcile.md. Written for wave 2: html-xml-feeds.md, pdf-quarterly-reports.md. Pending: json-PENDING.md (no separate JSON/JSONL family landed; html_xml_feeds is the closest). The old pdf/table/md PENDING cards were replaced.

Current support_escalation card: support-escalation.md. Wave 3 (04:58-04:59 PT) added these cards: pdf-insurance-claims.md, pdf-payroll-stubs.md, pdf-purchase-orders.md, pdf-shipping-manifests.md, pdf-medical-billing.md, image-vlm-staging.md. The five text families initially failed `train data validate` because of an unsupported `meta` column; the data run removed it in c67af47, and all five now validate. All 120 eval/challenge images in vlm_staging come from documents in the wave 3 text training split. Q5 is now proposed as a held insurance-claims candidate; see dataset-cards/pdf-insurance-claims.md.

## Data-run queue cross-check (trial/20261230/queue.json)

Checked against PR #1 at f1e2ac2 (historical queue check; current Feldy status for Q1 is HOLD under PHRASEBANK-P1). At that time Q1 was marked READY upstream; Q2-Q6 are on HOLD. Queue hashes for all five training entries match their f1e2ac2 datasets.

| Queue | Status | Training estimate | Queue base-score command at f1e2ac2 |
|---|---|---|---|
| Q1 | HOLD (PHRASEBANK-P1); historical upstream READY | $1.05 | fails: Dataset must contain both 'train' and 'eval' splits |
| Q2 | HOLD | $1.05 | fails: Dataset must contain both 'train' and 'eval' splits |
| Q3 | HOLD | $6.30 | fails: Invalid reference target for metric 'crm' at row 1 |
| Q4 | HOLD | $6.30 | fails: Dataset must contain both 'train' and 'eval' splits |
| Q5 | HOLD | $1.05 | fails: Dataset must contain both 'train' and 'eval' splits |

- Q1 base-eval scoring still does not work at f1e2ac2. Both reference and incorrect prediction files fail because the challenge-only dataset does not contain both train and eval splits. Use Feldy's scoring/score_challenge.py --task support-private to score saved challenge predictions.
- The earlier invalid training presets and experiment commands remain fixed. Q4's queue scorer still names liquid as its recipe.
- Queue costs cover one training arm and exclude base evaluations and ablations. Submission requires a plan ID, idempotency key and William's approval.
- Q6 VLM remains on HOLD because there is no VLM training path on main.

## NZChiefy and MadiPeni notes

Current audit: NZChiefy PR #2 17cce3b, AUDIT_REPORT.md 05:51 PT at PR #1 452cb30. Overall verdict **DO NOT SHIP**, because seven families remain blocked. The 70% spec-parser bar is pending William's decision and remains in force until then.

- **BLOCKER-001:** resolved; original Vespera support retrieval was 96.67%.
- **BLOCKER-002, Kestrel:** still open; deterministic parser solves 300/300.
- **BLOCKER-003, Vespera documents:** still open; deterministic parser solves 300/300.
- **BLOCKER-004, Vespera tools:** still open; deterministic parser solves 300/300. The anchor now has 60 rows.
- **NEW-A:** resolved on both support challenge sets. Training data remains easy for keyword rules; expect fast convergence.
- **NEW-B:** insurance claims, purchase orders, payroll stubs and medical billing remain blocked at 60/60.
- **NEW-C:** resolved; shipping manifests are no longer truncated.
- **DEFECT-01:** resolved; tool_router matches its manifest.
- The workflows sample hash mismatch noted by NZChiefy at 452cb30 was fixed in the manifest by f1e2ac2.
- MadiPeni's candidates were read from PR #4. No other bot's branch was modified.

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

G1 and BLOCKER-001: the original support pack had 96.67% retrieval. Current exact retrieval is 24.00%; G1 is on HOLD (PHRASEBANK-P1), as is P1.

G4 alternative: Qwen3-14B on A100 is $8.40 per arm; a matched pair would be $16.80. It is not part of the ranked G4 cost.

## Stretch deliverables

- Runbooks: runbooks/P1..P4, plus G6, G1 and C1. All support runbooks are retained for reuse while the candidates are on HOLD.
- Offline scorer: scoring/score_challenge.py, with synthetic predictions in scoring/synthetic/.
- Trio decision script: scoring/decide_trio.py checks recorded data hashes, scores all arms, reports Wilson intervals and paired McNemar tests, and writes a draft memo. Self-contained tests: scoring/test_decide_trio.py.
- Go/no-go memo template: stretch/GO_NO_GO_MEMO_TEMPLATE.md.
- value.py ledger draft (not applied): stretch/value_ledger_draft.json.
- Pass-line sensitivity: stretch/pass_line_sensitivity.md.

6:29 AM PT | N6 | KR2.1, KR2.2 | Finalized P1 review card at PR #1 07caf56.

6:40 AM PT | N6 | KR2.1, KR2.2 | Re-pinned P1 to verified fa7bfa0; kept 07caf56 as fallback.

7:39 AM PT | N6 | KR2.1, KR2.2 | Moved all support candidates to HOLD (PHRASEBANK-P1); READY 0.
