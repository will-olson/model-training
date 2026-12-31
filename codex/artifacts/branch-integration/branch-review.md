# Bot branch reconciliation

This document records the integration decision for each source at the audited snapshot. The original branches and their complete histories remain available. `inventory.json` is a byte-level inventory taken at integration commit `e6daef1`. Its pending entries are not a completed per-file semantic review.

| Branch | Source head | Disposition and remaining work |
|---|---|---|
| `bots/audit-20261230` | `bd81a3d` | The independent API, family-specific strong baselines, retrieval probe, focused tests and 600 synthetic fixtures were imported. Spec pins now have an explicit byte check and the older Kestrel spec is retained separately. A remaining collection of one-off scripts uses bot workspace paths and needs individual adaptation. Audit reports remain on the source branch. |
| `bots/data-run-20261230` | `4c8e8e2` | Text research generators, helper code and rule specs were imported. Two support and two private text families were regenerated with matching training and challenge bytes. Their audited held variants are covered by raw and canonical fingerprints. Kestrel regeneration did not match source hashes. Held raw files are covered where source manifests recorded a hash, with canonical matching only for the four reproduced families. This is not a detector for altered datasets. Full bot outputs remain on the source branch or require regeneration. |
| `bots/jobs-20261230` | `687daa4` | The existing `finetune` workflow already has quote, approvals, monitoring, paired results and investment records. Its rollup was corrected to distinguish active, failed and canceled runs and to expose data hashes. Bot runbooks and scoring scripts remain historical proposals pending command-by-command reconciliation and evaluator review. |
| `bots/models-growth-20261230` | `3e0d2d0` | Four Qwen profile shapes were imported with all training methods disabled pending an actual worker load and training/export check. The multimodal profile is not treated as a causal model. Other scouting documents remain source-branch proposals. |
| `bots/roadmap-20261230` | `bbc33db` | The earlier roadmap is historical and makes claims superseded by later audit findings. Current integration status is kept in `codex/updates/branch-integration.md`; the source roadmap remains accessible. |
| `bots/vlm-support-20261230` | `9b23cf3` | Held for a dedicated implementation. The code does not bind image contents to the approved plan, and Pillow and provider image staging still require worker and end-to-end verification. No VLM capability is enabled by this integration. |

No independent customer data, paid training, GPU validation or business-return measurement was produced by this integration. A source branch's dataset names do not imply the same bytes or audit status as existing main recipes.

The VLM branch's focused test file was rerun from a clean source export with Pillow 11.1.0 installed separately. It passed 11 tests. Those tests use mocks or small fixtures and do not prove image bytes are pinned to an approved plan or demonstrate a real remote model job.
