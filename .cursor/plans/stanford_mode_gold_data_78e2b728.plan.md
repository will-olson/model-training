---
name: Stanford Mode Gold Data
overview: "Turn the Stanford lecture transcripts into reviewed, lecture-separated training and test data for two jobs: a fact checker and an advisor. Add a maroon Stanford mode to run and judge them, then update the docs, commit and push. No paid job is submitted."
todos:
  - id: baseline-commit
    content: Run the full test suite on the existing uncommitted work, then commit it separately without the railway files; stop and report if tests fail
    status: completed
  - id: import-corpus
    content: Add the pinned transcript import, cleaned passages, correction list and lecture-level train/selection/locked split
    status: completed
  - id: gold-cards
    content: Draft 615 gold cards, run the automatic checks and blind second-model check, and build the lecture-check and lecture-advisor datasets
    status: completed
  - id: grader-recipes
    content: Add the grounded metric, 256-token advisor limit, lecture-grouped pass rule, recipes and presets
    status: completed
  - id: stanford-ui
    content: Add the Quick, Stanford and Full studio switch, the maroon theme, and the Ask, Train and Review sections
    status: completed
  - id: cli-agents
    content: Add the train stanford commands with JSON output
    status: completed
  - id: verify
    content: Run tests, schema check, free smoke check and browser pass with screenshots; submit no paid jobs
    status: completed
  - id: docs-push
    content: Update README, AGENTS, SKILL, paid-testing and NOTICE, add the data card, then commit and push to origin/main
    status: completed
isProject: false
---

# Stanford mode: lecture-backed gold data and two measurable jobs

## What the transcripts show

I profiled all 205 HTML transcripts (about 2.05 million words, nine courses) and the 6,384 passages already in the learning pack, and read a sample closely. There is enough good material: about 3,400 long instructor passages have no `[inaudible]` marker.

**They are authoritative, but not exact, and not gold yet.**

- **Some errors reverse the meaning.** Boyd's optimality condition (EE364A, lecture 5) is transcribed as `= 0`; the correct condition is `>= 0`. EE261 often says "interval" for "integral". CS223A has "risk point" for "wrist point".
- **Gaps:** 4,031 `[inaudible]` markers, 1,138 of them in CS229. Board work is missing.
- **Wrong speakers:** at least one instructor passage in CS106B is labelled as a student.
- **No answers:** the pack's 46 test questions point to lectures but have no reference answers. Its search finds the right lecture in the top five 67% of the time.

Training on the raw text would teach these errors, so every example goes through correction and review.

**Licence:** Stanford's course site uses [CC BY-NC-SA 4.0](http://creativecommons.org/licenses/by-nc-sa/4.0/): attribution, non-commercial, share-alike. This repo is Apache-2.0, so the lecture data gets its own licence file, and adapters are labelled non-commercial as a precaution. CS157 is excluded because its source notes found no licence.

## Two jobs, matching your two ideas

1. **`lecture-check`, the second brain.** Given a claim and a lecture excerpt, return `supported`, `contradicted` or `not_covered`, plus the exact sentence that proves it. It can check another model's draft.
2. **`lecture-advisor`, the professor-level advisor.** Given a question and an excerpt, correct any wrong premise, explain in plain words, include one exact quote, and cite the course and lecture.

Both read the excerpt at training and answer time, so facts come from the lecture, not the model's memory. Start with Qwen3 1.7B, LFM2.5 1.2B and Llama 3.2 3B, the cheaper L4 models. Llama needs your gated access.

## Build the gold data

```mermaid
flowchart LR
  transcripts[Transcripts] --> passages[Clean passages]
  passages --> cards[Gold cards]
  cards --> checks[Automatic checks]
  checks --> review[Your review]
  review --> locked[Locked test]
  checks --> training[Training and selection]
```

A **gold card** holds one excerpt, a true claim, a subtly wrong claim, a question, a question with a false premise, a reference answer, an exact quote, required points and any transcript corrections.

- **615 cards**, three per lecture. Whole lectures are assigned before writing: 130 train, 25 selection, 50 locked, spread across courses.
- Each card gives three rows per job, including one `not_covered` row. Per job: **1,170 train, 225 selection, 450 locked**. Quick runs use 64 and 32 of the train and selection rows.
- I draft the cards. A second model then answers them without seeing my answers, and disagreements are fixed or dropped.
- Scripts reject quotes that are not verbatim, contain `[inaudible]` or touch a known error.
- **You review the 150 locked cards** in Stanford mode: approve, edit or reject. Until then, results say "AI-drafted, not human-verified".

Import is pinned to learning-pack commit `3775734`. The full corpus stays in gitignored `data/stanford/`; only card excerpts are committed.

## Decide whether tuning helped

- Add a `grounded` metric to [task_graders.py](src/model_training/eval/task_graders.py), using the existing `context` column. It checks the verdict, verbatim quote, citation and required points. It does not judge tone or all of the prose, so the results screen shows answers side by side.
- Compare against the same base model with its best prompt **and the same excerpt**.
- Pass only if the gain is at least 10 points, the 95% interval grouped by lecture stays above zero, and `not_covered` accuracy does not drop.
- Also run the locked claims without excerpts, as a diagnostic of whether the model absorbed anything.
- Answers are capped at 128 tokens in [models.py](src/model_training/core/models.py) and [peft_worker.py](src/model_training/backends/workers/peft_worker.py). Allow 256 for the advisor only.

## Stanford mode

- Replace the single mode link in [index.html](src/model_training/web/index.html) with **Quick | Stanford | Full studio**. The new mode lives at `?mode=stanford`.
- Add a `collection` field to recipes so Stanford mode shows only these jobs and Quick mode hides them. Reuse the plan, approval and tracking flow in [quick.js](src/model_training/web/quick.js).
- Three sections in a new `stanford.js`:
  - **Ask:** search the lectures and show cited passages, with no model needed. If a finished adapter exists, compare base and tuned answers using the existing local compare. This may be slow on your Mac.
  - **Train:** choose a job and model, see the quote, approve, then see the verdict.
  - **Review:** work through the locked cards.
- Colours apply only in this mode: near-black maroon background, muted maroon `#7a1f2b` primary buttons with white text, white secondary buttons and links, and forest green `#2f6b4a` for verified and selected states. It starts dark, and the light toggle still works.
- Add matching `train stanford import | build | check | review` commands with `--json`.

## Verify, document, commit and push

- Test lecture separation, quote matching, the grader, the mode switch and theme contrast. Run the full suite, the schema check, the free smoke check and a browser pass with screenshots.
- Update [README.md](README.md), [AGENTS.md](AGENTS.md), [SKILL.md](skills/model-training/SKILL.md), [paid-testing/README.md](paid-testing/README.md) and [NOTICE](NOTICE). Add a data card covering sources, corrections, review status and limits.
- **Your working tree has a large amount of uncommitted work** from the previous plan, in files this work also edits. I will test it first and commit it separately, then commit Stanford mode. The railway work stays out, as that plan says. If the existing tests fail, I stop and tell you.
- Scan for secrets, test a clean checkout, and push to `origin/main` without force.

## Time and cost

- **My time:** about 35 minutes of writing, roughly 25 of it the cards. Reading passages, the second-model check, tests and fixes are extra, and I can't size those yet.
- **Your time:** reviewing 150 cards. This does not block the push, but it does block any "human-verified" claim.
- **GPU spend in this plan:** none. Later, at the app's offline rates, six Quick runs cost at most $6.30 in total and six three-hour pilots at most $37.80. Each needs a live quote and your approval.

## Defaults you can change

- Lecture excerpts are committed publicly under Stanford's licence. The alternative is to keep them in a private Hugging Face dataset.
- I draft the cards and you review the locked set. Writing the locked set yourself would be stronger evidence but much more work.
