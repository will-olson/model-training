# Five starter kits

Use this standalone package for local scoring. For training, copy any edited kit data outside the full source folder and pass its path to the full launcher with --dataset. Four text kits include synthetic preference pairs. The fifth contains chart images and reference values. All data are synthetic.

# Offline evaluation

Use Python 3.10+ from the package root. No dependencies or tokens required.

```sh
python3 score.py nemotron examples/after.json --baseline examples/before.json > comparison.json
python3 score.py inkling kits/inkling/oracle.json
```

Each prediction file is a JSON object keyed by eval ID. Values must be strings. For a structured target, encode the JSON object as a string. See kits/nemotron/oracle.json. The oracle copies the ground truth to verify the scorer and must never be used as a model output. The examples directory contains deliberately constructed before/after cases to demonstrate wins and losses. Import paired results into the HTML Evaluate tab.

A missing or invalid prediction scores zero. An unknown ID outside the evaluation split has no effect. The report compares candidate minus baseline with 1,000 task-level bootstrap draws, seed 42. It records each binary pair, net gain, counts, and the 2.5th and 97.5th percentile estimates. Related rows violate independence. Small synthetic sets do not support deployment decisions.

| Metric | Passing condition | Limitation |
|---|---|---|
| python | Matching syntax tree, ignoring layout | Does not execute code. Equivalent rewrites can fail |
| crm | Single log_note action with matching account and action strings | No live lookup or permission validation |
| exact | Same normalized whitespace and text | Paraphrases may fail |
| json | Identical canonical JSON values | Strict numeric and shape comparison |

For private files pass --dataset and --metric. Training data and eval data share the same input file but only training rows feed optimizer steps. For external vision runs pass the chart image and prompt only. Keep the references out of the external prompt. Free-text evaluation needs separate human review.
