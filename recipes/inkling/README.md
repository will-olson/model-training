# Inkling 2 Small

Chart extraction · Extract chart values. Match all chart values. Evaluation only. Use an external multimodal runtime to produce predictions.

[Model card](https://huggingface.co/thinkingmachines/Inkling-2-Small)

Synthetic schema examples only. Rows share templates across splits. Replace with independently reviewed cases before measuring generalization. The oracle is a grading fixture. Keep it out of training.

Run from the package root

```sh
python3 score.py inkling kits/inkling/oracle.json
```
