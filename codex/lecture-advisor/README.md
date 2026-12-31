# Lecture advisor: source audit, training and evidence

## Direct first test

From a project checkout with your Hugging Face credentials already configured:

```bash
uv run finetune lecture
```

This opens the Qwen3-1.7B lecture-advisor Quick flow, shows a preset estimate,
performs a live quote, and asks for confirmation before submitting one paid
job. The preset has 64 training and 32 diagnostic rows, an L4 and a 30-minute
timeout. The live timeout estimate is not the actual bill, a billing cap, or a
completion-time prediction. The command does not confirm automatically.

If the corpus has not been imported, the command fails with an import hint:

```bash
uv run train stanford import --json
uv run finetune lecture-audit --json
uv run finetune lecture
```

`lecture-audit` is offline once the source has been imported. It checks pinned
source hashes and split integrity, binds each card excerpt to a chunk in the
same source lecture, checks derived data and displays review counts and
cross-split excerpt overlap. The overlap diagnostic uses exact normalized text
and word-trigram Jaccard >= 0.8 on card excerpts only. It cannot exclude
semantic overlap or contamination from material outside these cards. The
source and excerpt checks do not establish transcript or answer correctness.
The JSON report includes flagged card IDs and counts by split for targeted review;
it does not include the excerpts themselves.

At this checkout's audit, 615/615 card excerpts matched their source lectures,
and 0 exact / 0 near pairs crossed card splits under that diagnostic. The
local review registry had 0/150 locked cards approved. These counts are not
evidence of reviews conducted in another checkout. Matched source chunks carried
flags for inaudible material on 126 cards, non-instructor or unverified role on
9 cards, and an annotated correction on 1 card; 81 cards matched chunks with a
known instructor/student mislabel issue. These are chunk-level flags, not proof
that each excerpt or quote contains the defect. They need case-level review.
All 615 matched chunks report unverified speaker roles and possible transcript
errors. The source is licensed
CC BY-NC-SA 4.0; the repository labels adapters non-commercial, with
attribution and share-alike requirements. Obtain a separate rights assessment
before commercial use. The transcript does not constitute a complete account
of a professor's expertise or teaching.

## Field validation · third private training run

On 2026-12-30, `uv run finetune lecture` completed the third paid end-to-end
training run in this sequence. It exercised the recent FineTune CLI work:
direct Qwen launch, corpus and review warnings, live quoting, explicit paid
confirmation, private staging, hosted monitoring, adapter delivery, paired
base/adapter scoring, and the inspect-cases handoff. This validates the
workflow, not teaching accuracy.

| Run | Base and task | Private adapter | Quick paired result |
| --- | --- | --- | --- |
| 1 | NVIDIA Nemotron Orchestrator 8B · tool routing | [mt-tool-router-72c1e7350a](https://huggingface.co/will-olson/mt-tool-router-72c1e7350a) | 0/32 → 32/32 (+100.0 pp). Four request patterns repeat; no tools executed. |
| 2 | Mistral 7B Instruct v0.3 · clause extraction | [mt-clause-extract-461826afde](https://huggingface.co/will-olson/mt-clause-extract-461826afde) | 0/32 → 28/32 (+87.5 pp). Present clauses improved 0 → 1/5; absent clauses 0 → 27/27. Always returning `[]` scores 27/32. |
| 3 | Alibaba Qwen3 1.7B · lecture advisor | [mt-lecture-advisor-4ecd53f5cd](https://huggingface.co/will-olson/mt-lecture-advisor-4ecd53f5cd) | 0/32 → 26/32 (+81.2 pp), 26 improved, 0 regressed, 6 both-wrong. |

These scores are **not a cross-model leaderboard**: the tasks, datasets and
output contracts differ. Together they show that the same CLI can deliver and
evaluate private LoRA adapters across NVIDIA, Mistral and Alibaba models. The
[NVIDIA field test](../specialize/field-test.md) documents the repeated-row and
zero-width-interval limitations of the first run.

### Qwen run record

| Item | Observation |
| --- | --- |
| Command / preset | `uv run finetune lecture` / `qwen-lecture-advisor-quick` |
| Base revision | `Qwen/Qwen3-1.7B` at `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e` |
| Data | 64 training and 32 diagnostic rows; data SHA-256 `9eb8244d6dd58733811b7bc26254b67f6002ef482ccf94cc000513bdc1665ca1` |
| Worker / plan | `3482804c80e18577c3a674319de8dba836ec9de582ae597a402aad3e3c58fa78` / `5e82f1aaa25590b4fd52f7577e17d3e3720a90773984eac388eed31ecd3cbf27` |
| Compute | L4x1, 30-minute timeout, 535 seconds elapsed |
| Live timeout quote | $0.399990 at $0.8000/hour; an admission estimate, not the actual bill |
| Paired diagnostic | 0/32 → 26/32; +81.2 pp; row-bootstrap 95% interval +68.8 to +93.8 pp |
| Delivery | [Private adapter](https://huggingface.co/will-olson/mt-lecture-advisor-4ecd53f5cd) and [completed job](https://huggingface.co/jobs/will-olson/6b35ca4e96fdc27e8a62798a) |

The zero base score belongs to this exact prompt and automated grader; it does
not measure everything the base model can do. The 32 diagnostic rows are
AI-drafted, no locked cards were approved (0/150), and the source-chunk flags
still require case-level review. Quick did not run the locked evaluation or
independent human semantic review. Inspect the six both-wrong rows before
considering a Pilot.

### Next controlled comparison

Use the [study runbook](studies/commands.md) to inspect the existing Qwen adapter on new student follow-ups. Its 64 training rows all came from CS106A. The larger pack repeats one answer across every abstention example. Treat the current Pilot as an exploratory control across nine courses. Use a reviewed single-source treatment on the same base to isolate the effect of changing the data, or a fresh Meta Llama Pilot on the same lecture-only pack to compare models.

The [research plan](studies/README.md) covers phased investment, subject review, a protected final examination, retrieval and recall controls and release criteria. The [validation record](studies/validation.md) separates measured tokenizer and import results from future paid trials. No public instruction example supplies a Stanford citation or hidden reference.

## What each result means

- Quick tests the training and artifact-delivery workflow. Its 32 examples are
  not a final benchmark.
- The existing Pilot uses whole-lecture splits and selects a base prompt before
  the locked comparison. Its automated metrics check structure, attribution,
  verbatim membership and certain lexical requirements. `not_covered` advisor
  answers must match the reference abstention exactly: this conservative rule
  can reject valid paraphrases.
- A mechanically passing lecture Pilot is returned as **inconclusive**: the
  automatic result is included separately, because a relevant quote and
  semantic correctness still require review of the model's actual answer.
  Do not represent AI-drafted cards or user-supplied scores as verified gold.
- The existing 150 locked cards are AI-drafted until reviewed; review through
  Stanford mode and keep the review registry, reviewed manifest, and datasets
  together. Refresh/freeze the manifest before training, never after seeing
  candidate outcomes. If locked material was previously exposed during
  development, set aside a genuinely new test set. A local marker cannot
  coordinate exposure across independent machines.

## Human scorecard

After a Pilot has saved paired local verification results, create a private
blinded packet:

```bash
uv run finetune lecture-review-pack RUN_ID
```

The command prints paths to an integrity-wrapped `packet.json` and a separate
private `key.json`. Give reviewers only the packet's `body`, not the key. It
contains prompts, draft references and randomly labeled A/B model outputs;
reviewers must still check the source and reference quality. Labels can
sometimes be inferred from response style, so blinding is not guaranteed.
Keep both files and all annotations private.

Save annotations as `{"reviewer":"reviewer-id","cases":[{"id":"case-id",
"A":{...},"B":{...}}]}`, with the same eight dimensions described below for
both responses. Then run:

```bash
uv run finetune lecture-review-score path/to/packet-directory path/to/annotations.json --json
```

The scorer checks packet integrity, unmasks A/B, reports coverage and summarizes
paired labels. It accepts partial review, labels the annotations unverified,
and does not independently authenticate the reviewer.

The `lecture-scorecard` command summarizes manually supplied paired judgments
without presenting them as independently authenticated. Use `true`/`false`
for an applicable criterion and `null` when it does not apply. Reviewers should
see blinded outputs, source evidence, and the rubric before learning which
output came from which model. Never include private contracts or tokens in
committed review files. Suggested judgments are source support, exact and
relevant quotation, faithful paraphrase, correction of false premises,
appropriate abstention, correct citation and teaching clarity.

```json
{
  "regime": "provided_excerpt",
  "dataset_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "cases": [{
    "id": "example-1", "lecture": "cs229/l01", "reviewer": "reviewer-1",
    "base": {
      "supported": false, "quote_exact": true, "quote_relevant": false,
      "paraphrase_faithful": false, "false_premise_corrected": null,
      "appropriate_abstention": null, "citation_correct": true, "teaching_clear": true
    },
    "adapter": {
      "supported": true, "quote_exact": true, "quote_relevant": true,
      "paraphrase_faithful": true, "false_premise_corrected": null,
      "appropriate_abstention": null, "citation_correct": true, "teaching_clear": true
    }
  }]
}
```

The hash above is a placeholder; replace it with the actual frozen evaluation
dataset hash, and use real reviewed cases and appropriate `null` values.

```bash
uv run finetune lecture-scorecard path/to/private-review.json --json
```

The tool counts paired applicable judgments, improvements and regressions by
dimension. It does not authenticate reviewers, verify the source of submitted
annotations, provide a significance interval, or issue a release verdict.
Save evidence of reviewer independence and adjudication separately.

## Research protocol and remaining work

Compare Qwen base and adapter on the same questions, evidence, generation
settings and reviewed cases. Freeze model/data/prompt/worker/evaluator hashes
before training. The contract now hashes the actual selection, gate, derivation
and replay code; older contracts with the former hashes must not be treated as
equivalent. Report absolute performance, changes and regressions; track actual
invoices, review time and inference costs separately from timeout quotes.

Keep three experiments distinct: (1) provided excerpt, (2) retrieval followed
by the same provided passages for all candidates, and (3) recall without
passages. The scorecard can label these regimes, but this change does not build
or validate a retrieval benchmark, a recall runner, reviewer identity verification or
cross-model inference orchestration. Following a Qwen Pilot, Llama can be tested
on the same frozen evaluation under a separately quoted run. Source-grounded
results cannot establish comprehensive subject expertise or professor-level
teaching ability.

Before a defensible final comparison: obtain real independent reviews, verify
any locked-set exposure history, validate semantic judgments and ambiguous
cases, provide shared multi-operator exposure control, run actual model jobs,
and collect measured costs. No paid job or human review was performed by the
implementation of these safeguards.
