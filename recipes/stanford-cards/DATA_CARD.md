# Stanford lecture cards

These cards are **AI-drafted, not human-verified**. A checksum, machine agreement
or second-pass check does not make them gold.

## Sources

- Learning pack: https://github.com/will-olson/aiEngineering-DataML-learningPack
- Pinned commit: `3775734a99061a645300f447d6918ecb17ba8642`
- Courses: CS106A, CS106B, CS107, CS223A, CS229, EE261, EE263, EE364A, EE364B
- CS157 is excluded because its source notes found no licence
- Full transcripts stay in gitignored `data/stanford/`; only card excerpts are committed

## Licence

Stanford Engineering Everywhere materials are used under
[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/):
attribution, non-commercial, share-alike. The application code is Apache-2.0
and does not relicense these excerpts. Adapters trained on this data are
labelled non-commercial as a precaution. Stanford University does not sponsor
or endorse this project.

## Construction

- 205 lectures, split by whole lecture before drafting: 130 train, 25 selection, 50 locked
- 615 cards, three per lecture
- Each card has an excerpt, a true claim, a subtly wrong claim, a question, a
  false-premise question, a reference answer, an exact quote, required points and
  correction notes
- Wrong claims reverse a term, negate a verb or change a number. When no narrower
  edit fits, the claim denies the quoted sentence. They are not marked with a
  placeholder token
- Quotes must be verbatim, free of `[inaudible]`, and must not touch a recorded error
- Known transcription issues are annotated, never silently rewritten: EE364A lecture 5
  optimality (`= 0` vs `>= 0`), CS223A `risk point` vs `wrist point`, and EE261
  `interval` vs `integral`
- A blind excerpt-only checker answered the claims without seeing drafted answers;
  disagreements were dropped
- Locked cards await human review in Stanford mode

## Limits

Transcripts can omit board work, mislabel speakers and reverse a mathematical
condition. Grounded scores check verdict, quote, citation and required points.
They do not judge tone or the full explanation. Until the 150 locked cards are
approved, edited or rejected, do not describe results as human-verified.
