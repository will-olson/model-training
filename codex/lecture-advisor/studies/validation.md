# Validation record for lecture studies

This record separates prior paid field evidence from the checks run during integration on top of `937ef59`. No hosted job was purchased, private Hub asset inspected or real human rating submitted here.

## Reproduced locally

- Verified the pinned Stanford import, 6,384 chunks from 205 lectures, 615 source-bound cards, zero normalized exact and zero high-overlap cross-split excerpt pairs under the existing diagnostic. Local locked approvals were **0 of 150**.
- Recomputed the sample composition. Quick training covers eight CS106A lectures. Quick diagnostics use three CS106A lectures and one CS106B lecture. Pilot covers 130 / 25 / 50 disjoint lectures for training, selection and locked evaluation. Each of those splits covers all nine courses.
- All 615 abstention targets in the full pack share one answer sentence. This weakens discrimination even if a candidate has a high mechanical score.
- Ran tokenizer preflight over 1,395 Pilot rows and 450 locked rows. The counts below include native chat rendering and target EOS. No base weights are needed for this check.

| Tokenizer and revision prefix | Total training tokens per epoch | Supervised per epoch | Longest row / 1,024 | Longest answer / 256 |
| --- | ---: | ---: | ---: | ---: |
| Qwen3 1.7B `70d244cc86cc` | 279,362 | 92,190 | 369 | 139 |
| Mistral 7B Instruct v0.3 `c170c708c41d` | 301,258 | 100,198 | 400 | 149 |
| Liquid LFM2.5 1.2B Instruct `b9d816ab510f` | 273,340 | 89,248 | 366 | 139 |

The Qwen tokenizer revision matches the [field run](../README.md#qwen-run-record). A subsequent Hub revision requires new preflight. Meta Llama access, full-weight loading and GPU runtime were not tested. Token counts do not establish memory fit or training success.

| Pinned source | Read from Hub | Qwen candidate result |
| --- | --- | --- |
| UltraChat `f220fe796ce3` | Bounded JSONL prefix | 24 staged privately |
| OpenHermes 2.5 `b82037821055` | Bounded JSON array, `airoboros2.2` label | 24 staged privately |
| Alpaca `dce01c9b08f8` | Parquet training shard | 24 staged privately |
| Infinity-Instruct `bddc39a8fead` | Public metadata and file inventory only | Gated. Reader and rejection paths exercised with synthetic fixtures only. |

Staging selects candidates for review. None received a rights attestation or content approval here. No third-party training records are committed. Archive hashes are local integrity checks and do not authenticate external licenses.

## Regression coverage

- Full project test run during development passed 527 tests with eight skips. The new study tests ran separately. After the final integration changes, 15 targeted study, lecture and interaction tests passed, plus 32 worker, replay, length and provider tests. These runs overlap. An early concurrent edit triggered the Pilot contract drift check during a test. The stable-code rerun passed without weakening that check.
- The independent generator suite passed 19 tests. Schema verification, generator spec checks and JavaScript syntax checks passed.
- The fake Hub test submits no real compute. It stages a two-turn example, declines review and launch, checks the signed-off condition, simulates fresh control and treatment launches and export, checks common selection and locked fingerprints, creates a blinded packet, then tampers with a candidate and verifies refusal.
- Standalone worker tests check chat roles, loss masking, token-count drift and rejection of auxiliary evaluation rows. These are structural tests. No learning gain can be inferred from a test double.

## Reproduce

```bash
uv run --extra dev pytest -q tests/finetune/test_study.py
uv run --extra dev pytest -q
bash codex/scripts/verify.sh
uv run finetune study matrix --json
uv run finetune study preflight --model qwen --json
```

Use the [terminal runbook](commands.md) for optional remote samples and separately approved jobs. The next evidence record should include actual costs, run IDs, frozen plan and worker hashes, test exposure, paired scores by variant, blind review coverage and disagreements, qualitative regressions and the resulting continue or stop decision.
