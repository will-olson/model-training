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
