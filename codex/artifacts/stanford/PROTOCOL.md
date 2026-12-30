# Stanford lecture evaluation protocol

This is a proposed research protocol, not evidence that an adapter works.
Stanford University does not sponsor or endorse this project.

## Source and rights

The source is the [learning pack](https://github.com/will-olson/aiEngineering-DataML-learningPack)
at commit `3775734a99061a645300f447d6918ecb17ba8642`. Its existing Ask index
contains lecture chunks and a small set of retrieval queries. A chunk is source
material, not a human-verified reference answer; an index hit does not establish
that the excerpt is accurate or sufficient. Keep original text, speaker labels,
links and hashes; record all corrections separately. Check ambiguous equations
against the lecture video or an authoritative course source.

[Stanford Engineering Everywhere](https://see.stanford.edu/) links to
[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) for SEE
materials. Confirm the rights and source of each included item, including any
third-party or student material, before distributing it or using it to train.
The IntroLogic mirror reports no verified Creative Commons license and is
excluded unless rights are established separately. The application code is
Apache-2.0; that does not relicense third-party transcripts. Whether a
particular model or dataset is a derivative and what redistribution requires is
a legal question, not something a checksum or this application determines.

## Candidate tasks

* **Lecture check:** given a claim and excerpt, identify support,
  contradiction, or insufficient evidence, and identify an exact supporting
  quotation when one exists. A `not_covered` answer must not invent a quote.
* **Lecture advisor:** given a question and excerpt, explain the relevant
  material, distinguish a mistaken premise from missing evidence, and cite the
  lecture. An exact quotation must actually occur in the provided source.

These are source-conditioned tasks. Even with correct citations, an adapter
does not become a general expert or an independent verifier. Quoted passages
can contain transcription mistakes, and correct-looking prose can be wrong.

## Gold, splits and review

The target is 615 cards from 205 lectures, three per lecture, assigned by whole
lecture before drafting: 130 train, 25 selection, and 50 locked lectures.
Counts are goals, not a claim that the cards exist. A card records the
original excerpt and quote, source revision and hashes, question, reference
answer and claims, explicit rubric, correction notes, author, and review
history. Cards without a recorded human review are drafts, not human-verified
gold. A model-generated answer or a second model's agreement is not a human
review and cannot certify factual correctness.

Training derivatives must exclude locked lectures and any overlapping source,
question or paraphrase family. Freeze selection and locked manifests and their
hashes independently of runs. The locked set is not uploaded as part of a
training job and is not used for prompt, model, epoch, or threshold selection.
Group by lecture when estimating uncertainty. Public transcripts may have
appeared in pretrained weights; source disjointness cannot rule that out.

## Measurement

Compare base and tuned models using the same fixed held-out questions and
retrieved passages. Select a strong prompted base using selection data only;
report that comparator separately as well as a same-prompt base. Evaluate
retrieval on its own and then end-to-end so missing or irrelevant retrieval is
not mistaken for a model failure. Test withheld evidence, misleading
questions, transcription errors, and out-of-scope requests.

Report absolute results and paired changes with lecture-grouped intervals,
course/task breakdowns, abstention, and regressions. A proposed gate is at
least +10 percentage points with a positive lower bound on the grouped 95%
interval and no regression in a predeclared `not_covered` subgroup. Small or
unreviewed sets, uncertain subgroup estimates, unverified prediction
provenance and repeated test access yield an inconclusive result, not a pass.
Use blinded, independently checked human ratings for correctness, faithfulness,
pedagogy and citation quality; measure agreement and adjudicate disagreements.
Automated exact quote, citation and rubric-term checks are diagnostics, not
proof that a claim or explanation is correct.

All paid compute remains subject to a fresh quote and explicit approval.
