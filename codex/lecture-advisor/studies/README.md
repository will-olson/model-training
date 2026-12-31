# Lecture Advisor research plan

[Terminal runbook](commands.md) · [Prior field results](../README.md) · [Validation record](validation.md) · [Branch integration](../../artifacts/grok-roadmap/README.md)

**Decision to make first** — Can a small model explain a new technical question, correct a plausible misconception and decline a request for an unsupported detail, using evidence a reviewer can locate? A successful answer should let a graduate student make a correct next move. The near-term product is a private, source-grounded tutor with traceable limitations. A professor-level claim would need independent subject experts, realistic assessments, and a comparison with expert answers under the same constraints. The software provides no Stanford endorsement or evidence of faculty equivalence.

## What the three runs actually establish

The change at [937ef59](https://github.com/will-olson/model-training/commit/937ef59c93b54f424906d5c92cbac6fbf4ea24fd) documented the third delivery. It changed two Markdown files. The repository records three successful private adapter deliveries. Their scores are specific to different tasks.

| Run | Evidence | What can fool us |
| --- | --- | --- |
| NVIDIA Orchestrator 8B, tool routing | 0 → 32 correct out of 32 | Four repeated patterns. Tool execution never tested. |
| Mistral 7B, clause extraction | 0 → 28/32 | Empty answers get 27/32. The tuned model found only 1 of 5 present clauses. |
| Qwen3 1.7B, lecture advisor | 0 → 26/32, six joint misses, 535 seconds, L4, $0.399990 timeout quote | All 64 training rows were CS106A. The diagnostic covered four lectures with 27 CS106A and five CS106B rows. The grader can fail correct ideas for formatting. Historical flags do not identify the cause. |

There is an additional shortcut across the full pack. All 390 training, 75 selection and 150 locked abstention targets use the same sentence about a superconducting qubit. The strict grader rewards that sentence. False-premise prompts also have a conspicuous repeated negation. A larger run on this pack can test optimization and controlled transfer. It cannot settle the teaching question. Study probes deliberately use nearby missing facts such as an unspecified discount factor. The original evaluation remains frozen for reproducibility.

## What is available in this change

FineTune v1.3.1 keeps a single paid launcher, with `study` for experimental design and `--mix` and `--seed` on `quote` and `run`. No public source downloads on menu entry. The overnight work contributes the emphasis on cheap baselines, contamination checks, contract drift, exposure tracking, costs and held-back profiles. See the [audit](../../artifacts/grok-roadmap/README.md) for the limits of each prototype.

| Source | Experimental use | Access and evidence boundary |
| --- | --- | --- |
| [UltraChat](https://huggingface.co/datasets/openbmb/UltraChat) | First behavioral treatment. The student asks a follow-up after an assistant response. | First two exchanges from the training shard. MIT metadata. Check generated content quality and applicable terms. |
| [OpenHermes 2.5](https://huggingface.co/datasets/teknium/OpenHermes-2.5) | Technical explanation or structured output if those remain weak | One exact upstream label per treatment. Mixed provenance. A label alone provides no permission. |
| [Alpaca](https://huggingface.co/datasets/tatsu-lab/alpaca) | Low-complexity single-turn instruction control | Input joined to instruction. Synthetic answers need checking. CC BY-NC 4.0. |
| [Infinity-Instruct](https://huggingface.co/datasets/BAAI/Infinity-Instruct) | Conditional scaling test after a smaller treatment wins | Gated Gen shard. CC BY-SA 4.0 metadata. Inspect labels and terms first. Unrecognized roles or missing upstream labels are excluded. No live gated validation here. |

All lecture experiments use CC BY-NC-SA 4.0 source material. Restrict these experiments to authorized private noncommercial research. Review each upstream, model and combination for permitted use, attribution and share-alike compatibility. Keep a rights record, including any required notices, before use or redistribution. A private repository does not confer rights. No rights or quality approval is supplied with these integrations.

## Call graph and stored artifacts

```text
finetune study matrix / preflight
  → study/design.pilot → cli/finetune/corpus.check → pinned Stanford import + frozen cards
  → study/tokenizer.measure → pinned tokenizer in isolated uv → native chat token counts
finetune study inspect / stage / review
  → study/sources → bounded train-only samples → source labels, roles, overlap and length checks
  → local packet → per-example review and rights reference → approval hash
finetune quote / run lecture-advisor --tier pilot [--mix SOURCE] [--seed N]
  → cli/finetune/launch → TrainingService.plan_job → study/design.prepare_mix when requested
  → shared validator → sealed plan and evaluation contract → local model readiness
  → paid approval → fresh quote and contract check → TrainingService.submit_job
  → private Hub dataset and model → bundled PEFT worker → paired selection report
finetune study compare → checked exports + investment ledger → selection diagnostics
finetune study probe → replay worker → blinded student follow-ups on selection passages
finetune verify → prompted base selection → local exposure reservation → locked paired inference
finetune lecture-review-pack / lecture-review-score → human review with coverage
```

```text
src/model_training/
  study/{sources,design,tokenizer,compare,probes}.py
  cli/finetune/{app,study,launch,verify,value}.py
  service/training_service.py
  eval/{validator,task_graders}.py
  backends/workers/{prompts,peft_worker}.py
  stanford/{cards,gate,review_packet,scorecard}.py
tests/finetune/test_study.py
runs/                                                  ignored, local
  lecture-study/<model>/<source>/{candidates,approval}.json
  lecture-study/archive/<approval-sha256>.json
  finetune-plans/<plan-id>.json
  <run>/receipt.json
  <run>/adapter/{adapter_config.json,adapter_model.safetensors,report.json}
  <run>/finetune/{selection,verification,investment}.json
  <run>/finetune/probes/<random-id>/{packet,key,evidence,annotations}.json
  <run>/finetune/review-packets/<random-id>/{packet,key}.json
```

Each source has a pinned repository revision, file, train split and transformation version. Staging reads at most 5,000 records from the first pinned shard, with a 12 MiB prefix for text sources. Parquet downloads a full shard. Filtered candidates carry source offsets and canonical record hashes. This is a bounded convenience sample with English teaching keywords, subject to order and topic bias. Duplicate checks use normalized complete turns and shared eight-word spans against other candidates, lecture prompts, targets, excerpts and follow-up questions. Secret, email, URL and special-token checks are partial. They do not detect all personal information, prompt injection, semantic overlap or pretraining contamination.

Rehearsal is opt-in and limited to a fresh-base PEFT LoRA lecture Pilot. The normal validator rejects history fields. Only explicitly enabled auxiliary training rows use `history`, a JSON string containing ordered role/content pairs, plus the final user `prompt` and assistant `target`. PEFT renders the native chat template and masks every token except that final answer and EOS. It checks the actual mixed and public token totals before training. This estimates the value of a final response conditioned on previous turns. Full conversation rollouts and loss on every assistant turn remain future experiments.

A deterministic substitution replaces one training row per selected public example, at most once per card, choosing the closest cumulative token match. The same number of optimizer steps, at most 2% drift in both total and supervised tokens per epoch, and at most 10% public share of each are design constraints. This tests replacing some domain supervision, so log which variants were displaced. It cannot isolate the effect of more training time. Fresh quotes rebuild the mix. Data, source version, review packet and approval hashes, model revision, seed, token totals and evaluation fingerprints travel in the plan or its settings. The provider checks data, worker, revision and price again. Rehearsal never enters selection or locked cases. Local integrity hashes detect accidental drift, not forged reviewer identities.

## Milestones and funding decisions

### 0 · Establish the failure modes now

Replay the six Qwen misses where possible. Historical flags do not preserve the response text. Use `study probe` with CS229 first, then all nine courses. Nine selection passages have three new prompts each, with an identical opening exchange for base and adapter. Review the private A/B outputs before opening the key. Classify JSON failure, unsupported claim, bad quotation, wrong citation, missed correction, unnecessary refusal and missing explanation separately. Record the prompt hash, model revision and examples of each failure in a private baseline memo. If repeated qubit refusals dominate, fix the teaching set before funding broad dialogue training.

### 1 · Repair the supervision and build a protected examination

**Proposed next implementation.** Keep v1 frozen. Create `recipes/stanford-cards-v2/` for versioned schemas and manifests, `stanford/adjudication.py` for independent decisions, and a separate private content store. Start with CS229, EE263 and EE364A. Cover deterministic dynamics, orthogonal subspaces and noisy measurements. Require source chunk IDs, exact quote offsets, a faithful explanation, assumptions, a worked example, a plausible near-miss, a genuinely unanswerable neighbor and a rubric. Have subject reviewers check transcription and mathematical notation against the original recording or authorized notes, especially quarantine flags. Exclude unresolved cases.

Target 30 reviewed topic families per course for development. Grow only after checking diversity. Reserve a disjoint examination of at least 50 lecture groups with multiple independently written cases per group. Select whole lectures and related concepts before drafting. Verify previous exposure and reserve new material if necessary. Never recycle these public probes as final questions. Two independent reviewers should agree or adjudicate every final answer and reference. Publish a data card with split and family counts, exclusions, exposure history, hashes, reviewer agreement and limitations. Test overlap, corrections, leakage, rights, duplicate groups and reproducible derivation. Block final claims while these gates remain open.

### 2 · Run a paired experiment before expanding compute

Use the existing diagnostic pack for exploratory controls only. For a curriculum-quality conclusion repeat the study on v2 once available. Use fresh bases, fixed generation settings and a common prompt policy. Record each plan and local resource requirements before spending.

| Order | Arm | Funding decision |
| --- | --- | --- |
| A | Qwen3 1.7B, lecture only, seed 42 | Establish a stronger prompted base, latency, fidelity and cost. Stop for label or formatting defects. |
| B | Same Qwen, reviewed UltraChat, seed 42 | Buy only if the baseline struggles with follow-ups. Check for clearer teaching without loss of support or abstention. |
| C | Llama 3.2 3B Instruct, lecture only, seed 42 | Independent model comparison after Meta access. Compare each model's absolute score and change from its own base. |
| D | Best eligible family, repeat both conditions at seeds 43 and 44 | Require stable direction across seeds. Keep a failed run and its bill in the denominator. |
| E | Mistral 7B for capacity or Liquid LFM2.5 1.2B for efficiency | Choose based on the failure diagnosis or serving target. Repeat the control before adding one source. |

Keep OpenHermes, Alpaca and Infinity in separate studies. Never compare a Qwen control against a Llama mixture to infer the value of the mixture. The new `compare` command uses common selection flags. The 25 selection lectures fall below the grouped interval rule of 30, so it reports descriptive results only. The 450 locked rows cover 50 lectures. Local verification selects the stronger of two base prompts and makes 1,350 generations per model. Repeated locked exposure is exploratory. Freeze a complete multi-model evaluation slate before any final test and use a shared atomic exposure registry across operators in the next release.

### 3 · Separate three capabilities

**Proposed modules** — `stanford/retrieval.py`, `stanford/examination.py` and `study/slate.py`. Compare an untuned prompted base, a retrieval-only base, and tuned candidates. A common retrieval index should use permitted source chunks, never answer keys. Freeze index and chunk hashes, top-k, ranker, generation budget and cases. Save retrieval recall@k, evidence coverage, latency and identical supplied passages for every model.

1. **Supplied passage** measures evidence use. Score exact quote membership and relevance, claim precision, faithful paraphrase, false-premise correction, citation and abstention separately.
2. **Retrieved passages** measures end-to-end advice. Attribute failures to missing retrieval or unsupported generation. Include contradictory distractors and ambiguous follow-ups.
3. **Closed-book recall** removes excerpts. Grade subject accuracy on new problems and distinguish learned concepts from memorized quotations. Do not demand invented verbatim citations. Include a general capability retention set.

Produce protocol, evaluator fixtures, blinded predictions, group-level error tables and a replay command for each regime. Test that hidden answers and passages cannot reach recall prompts and that rankings remain paired after shuffled input order.

### 4 · Define a material win and a stop rule

The existing automatic gate checks a gain of at least 10 percentage points, a positive lower lecture-grouped 95% bound and no drop on missing-evidence cases. Even a mechanical pass stays inconclusive for the advisor. **Proposed research gate** — pre-register one primary human endpoint, the fraction of answers both supported and pedagogically useful. Require at least +10 points versus the strongest comparable base, positive lower paired group-bootstrap bound, at least 95% supported-claim precision, zero fabricated quotes in the reviewed sample, and no regression on appropriate abstention or false-premise correction. Compare the treatment to its lecture-only control separately. Treat insufficient power or reviewer disagreement as inconclusive. Choose sample size with observed between-lecture variance before the final exam. Correct for multiple model comparisons or confirm the selected model once on a fresh set.

Log actual GPU charges, review hours, data engineering, evaluation and serving costs separately. Compare cost per accepted answer and p50/p95 latency at matched traffic. For a given volume, additional accepted answers equal volume times the paired human pass-rate difference. Compute incremental cost per additional accepted answer only for positive measured gains. Keep shared costs and overlapping benefits from being counted twice. Use `finetune value` and `rollup` as a ledger. The current CLI does not award a financial return for a lecture score.

### 5 · Release or stop

Publish a redacted model card, data lineage, approved-use statement, held-out results with intervals, adverse cases, resource measurements and rollback instructions. Retain private exports and evidence by revision. Require subject-expert review before any student-facing trial. Compare against qualified instructors on the same blinded cases and measure student learning on new exercises before making any faculty-level claim. If a prompted base with retrieval is better or cheaper at equivalent quality, keep it and stop training. Larger unqualified Qwen profiles, VLMs and evaluation-only Inkling/Ergo remain outside paid studies until their own readiness gates pass.
