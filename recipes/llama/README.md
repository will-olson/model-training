# Llama 3.2 3B Instruct

Support routing · Route incoming tickets. Match a queue label. Requires account access and acceptance of the applicable model terms.

[Model card](https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct)

Synthetic schema examples only. Rows share templates across splits. Replace with independently reviewed cases before measuring generalization. The oracle is a grading fixture. Keep it out of training.

Run from the package root

```sh
python3 score.py llama kits/llama/oracle.json
```
