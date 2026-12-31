# Bot work audit and product roadmap

This is a handoff for people and coding agents. It records the source-branch
audit at `1cd9f8d`, the subsequent hardening in this change, and the remaining
work. The complete source commits and file-level inventory are linked below.
The inventory is not a claim that every line on every branch was reviewed.

## What the overnight work contributed

The bot work was useful research and prototyping, not a production-ready drop-in.
Independent graders, baseline and overlap checks, dataset generators, synthetic
fixtures, and model profile ideas were incorporated selectively into main.
Existing quote, launch and run-management code was improved rather than replaced
with parallel launchers. The source branches remain available; they were not
merged wholesale.

| Branch and audited head | Incorporated or useful | Remaining / disposition |
| --- | --- | --- |
| `bots/audit-20261230` `bd81a3d` | Offline graders, retrieval and rule baselines, fixtures, tests. | Adapt historical workspace-specific scripts individually. |
| `bots/data-run-20261230` `4c8e8e2` | Text generators, spec pins and reproducibility checks. | One historical Kestrel spec mismatch remains; synthetic held sets are not independently reviewed customer data. |
| `bots/jobs-20261230` `687daa4` | Ideas reconciled with the existing run and investment workflow. | Some proposed runbooks and scoring scripts remain historical, not integrated features. |
| `bots/models-growth-20261230` `3e0d2d0` | Qwen model profile shapes. | Added profiles have training methods disabled until real worker, export and evaluation validation. |
| `bots/roadmap-20261230` `bbc33db` | Product direction and investigation leads. | Claims superseded by current audit and this roadmap. |
| `bots/vlm-support-20261230` `9b23cf3` | Useful prototype; 11 focused fixture/mock tests passed in an isolated source export. | No enabled VLM training: bind image bytes to plans, stage privately, test an actual processor/worker and export before release. |

See [branch review](../branch-integration/branch-review.md), [inventory](../branch-integration/inventory.json), [integration updates](../../updates/branch-integration.md) and [BANKING77 research](../branch-integration/banking77-research.md).

## Changes in this hardening tranche

- Clean-checkout launch tests no longer require a locally imported, ignored
  Stanford corpus. A separate real-corpus integration test still validates it
  when present; a missing corpus fails the production gate, with a test for it.
- A Pilot freezes its evaluation contract before confirmation and rejects
  contract drift before submission. A locked evaluation reserves its exposure
  marker before inference; interruption and concurrency cannot create two
  first-use claims in the same local registry.
- A known selection set saturated by train-only retrieval cannot produce a
  qualifying `passed` verdict, including when an older result is loaded. Its
  original decision and diagnostic remain visible. This is a local safeguard,
  not a guarantee that unknown datasets are independent.
- Support metrics separate queue and escalation classes and tolerate malformed
  labels; critical escalation recall and full-record correctness are reported
  separately. Reconciliation counts predicted referrals and reports baseline
  correctness, while rejecting observed false matches.
- The investment ledger accepts distinct data, evaluation, review and serving
  costs, and a baseline and observation period. Rollups group by task and data
  hash, flag missing bills, and avoid adding potentially overlapping benefit
  entries. User-reported costs and benefits remain unverified.

| Roadmap phase | Status after this tranche |
| --- | --- |
| P0: CI and evidence integrity | Clean-checkout regression and local contract/exposure safeguards implemented; shared-registry coordination remains open. |
| P1: independent task evidence | Known saturated selections blocked from qualifying passes; new independently reviewed selections and functional SDK selection are still needed. |
| P2: model and modality readiness | Existing unvalidated profiles remain disabled; real-model GPU qualification and multimodal integration remain open. |
| P3: economics and operations | Itemized costs, benefit context, version rollups and recovery guidance implemented; independently reconciled finances, named owners and release controls remain open. |

## Evidence and boundaries

The prior local Orchestrator quick run created a private adapter and dataset on
Hugging Face and exported a report. Its 32/32 quick score validates the workflow
on that synthetic set, not business generalization. A locked evaluation was not
run. The support and evidence-reconciliation Pilot selections were each
160/160 under a train-only trigram retrieval baseline; support also repeated
16 ticket texts across the selection set. BANKING77 training-only research had
62/160 selection accuracy for the same family of baseline, but is not a
production pack or a pristine final test. No independent customer labels,
paid job, GPU test, larger-model comparison, deployment or realized business
return was produced by this hardening tranche.

## Five product priorities

1. **Trustworthy evidence and evaluation.** Freeze prompts, data, graders and
   model revisions before training; reserve locked exposure atomically; run
   paired baseline/candidate evaluations with intervals and inspect regressions.
   Build isolated functional SDK grading, including baseline selection; retain
   inconclusive status until that is tested. Compare against sensible rules and
   a stronger model on the same untouched examples.
2. **Independent, licensed task data.** Replace saturated support and
   reconciliation selections with independently sourced, deduplicated and
   reviewed train/selection/locked splits. Record source, license, labeling,
   exact hashes, subgroup coverage and leakage checks. Keep customer data private;
   do not repurpose inspected selection data as a pristine locked benchmark.
3. **A clear guided job-to-result experience.** Keep one shared service for the
   CLI, UI and agents. Show task/model fit, example inputs and outputs, data
   limitations, live quote, provider ownership and explicit paid confirmation;
   support resume, logs, cancellation and artifact inspection. Make the next
   action and the reason for inconclusive results obvious.
4. **Validated model and infrastructure expansion.** Test at least two different
   labs and high-value tasks end to end, including exact revisions, GPU memory,
   worker load, training, private export and repeat evaluation. Keep unsupported
   profiles disabled. Only then add VLM support with pinned image content,
   processor, staging, resource limits and a separate multimodal threat model.
5. **Operational and economic readiness.** Separate timeout quotes, provider
   invoices, preparation, evaluation, human review and serving costs. Record
   observation period, baseline, adoption and benefit assumptions; prevent
   double counting. Publish ownership, recovery, privacy, release and incident
   procedures and test clean-checkout CI before calling the system production ready.

## Release and recovery checklist

Run `bash codex/scripts/verify.sh --workers` on a clean checkout. For optional
real Stanford coverage import the pinned public corpus with
`uv run train stanford import --json`; observe its noncommercial license and
the unreviewed status of its cards. A missing corpus must fail the launch gate.
The clean source-export regression for the three previously failing tests passed
(two launch tests and the missing-corpus guard; the optional real-corpus test
skipped). Offline miniature-weight worker checks exercised TRL and PEFT LoRA
and DPO, adapter replay and the domain preset paths. They are CPU plumbing
checks, not full-size model or production GPU validation.

For an uncertain job submission, do not launch again: use
`uv run finetune runs --sync`, inspect the provider Jobs page and reconcile the
idempotency key and receipt. For an interrupted locked evaluation, the local
marker makes subsequent attempts exploratory; do not delete it to reclaim a
first-use claim. This marker is local to the registry, so cross-machine or
multi-operator enforcement still needs a shared atomic store.

For costs, record actual invoiced amounts, itemized costs and period/baseline
with `uv run finetune value RUN_ID --help`; run `uv run finetune rollup --json`
to see per-version attempts and missing bills. Never treat a timeout estimate as
an invoice or add overlapping benefit periods. Enter `other-cost` only for
expenses not already included in the itemized categories; the ledger cannot
verify that user-supplied amounts are complete or mutually exclusive. Avoid entering tokens into
commands or logs. Paid jobs require a live quote and explicit confirmation.

## Remaining gates before a production claim

The present work does not complete the independently reviewed datasets, a
real-model GPU qualification, sandboxed functional SDK selection, shared
multi-operator exposure tracking, independently verified financial outcomes or
operational ownership. Those require further implementation and, for real
GPU work, a specific quote and approval. Owner assignment and release sign-off
are still outstanding.
