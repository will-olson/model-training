# LFM2.5 1.2B

Local notes · Extract an action item. Match a concise action line. Exact match is deliberately strict. Measure target-device latency separately.

[Model card](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct)

Synthetic schema examples only. Rows share templates across splits. Replace with independently reviewed cases before measuring generalization. The oracle is a grading fixture. Keep it out of training.

Run from the package root

```sh
python3 score.py liquid kits/liquid/oracle.json
```
