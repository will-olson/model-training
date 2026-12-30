# Go/no-go memo: <candidate id>

Date (PT): ____  Prepared by: ____  Decision owner: William

## Candidate
- Task / base / preset: ____
- New-arm dataset and sha256: ____
- Challenge set and sha256: ____
- Rule spec (if private): ____

## Data and audit checks
- [ ] Recorded hashes match the files on disk (scoring/decide_trio.py --check-only).
- [ ] No open audit blocker; non-model retrieval and rule baselines are below the 95% line. Baseline scores: ____

## Step (a) base eval

- Base evaluation (a): estimated HF Jobs ceiling ____; William approved: yes / no

| Pass | Accuracy | Safety | Pass line | Result |
|---|---|---|---|---|
| zero-shot | | | | |
| spec in prompt | | | | |
| few-shot | | | | |

Scoring command and output file: ____

## Decision
- [ ] NO-GO: base meets the pass line. Do not train. Record serving option.
- [ ] ECONOMIC ONLY: base passes only with the spec in prompt. Fine-tune is optional; compare serving cost.
- [ ] GO to (b) and (c): base misses the pass line. Needs William's approval and quote.

## If GO
- (b) command, plan_id, idempotency key, offline ceiling: ____
- (c) command, idempotency key, offline ceiling: ____
- Live quote: William runs quote

## After (b) and (c)
| Comparison | Accuracy gain | Required | Paired result |
|---|---|---|---|
| (b) vs best (a) | | >= 0 | |
| (b) vs (c), old-data ablation | | >= +10 pts | |
| (b) safety | | meets task gates | |

A passing trio is exploratory until a locked verification run passes.

## Economics (ESTIMATE)
- Assumed daily volume: ____
- Small fine-tuned $/1k vs large prompted $/1k: ____
- Payback days: ____
- Price sources: ____

## Risks and stop conditions
- ____

## Approval
- William: approve / decline / defer ____
