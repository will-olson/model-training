# Handoff to MadiPeni: Muse Glimmer and new-model ideas

From Feldy, Dec 30 2026, about 4:55 AM PT. Draft for William to relay. Nothing here was applied to the repo.

## Model card check (fetched Dec 30 2026)

Source: https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B (README and API), revision 4bc2b4050e6e7ea0d989131dbe55d7eb5b1a72aa.

- License: apache-2.0, not gated. Matches "Apache 2.0".
- Size: ~29.6B total including the vision encoder; safetensors 29,776,626,688 params, BF16, 59.6 GB across 12 shards. Matches "30B" approximately.
- Modalities: input text + image + video, output text. Matches "text+image", and adds video.
- Agentic: card says "designed for agentic workflows and coding". Matches.
- Architecture: "Dense Causal Transformer with Perception Encoder", ~1.8B ViT-G/14; class MuseGlimmerForConditionalGeneration, model_type muse_glimmer. It is a multimodal conditional-generation model, not a plain causal LM.
- Card notes native support in upstream engines is still pending; default reasoning_effort is xhigh (options low/medium/high/xhigh).

## Repo constraints found

- ModelProfile allows only architecture `causal_lm` (src/model_training/catalog.py:14).
- The local backend rejects image rows: "Text-only worker cannot consume images" (src/model_training/backends/local.py:44-45). `train jobs plan --preset qwen-small-doc-to-json-quick --dataset out/multimodal/charts_vlm/train_eval.jsonl` fails with "Text training accepts text-only rows."
- `train jobs plan --model muse-glimmer --recipe doc-to-json ...` fails with "Unsupported model/backend/method: muse-glimmer/peft/lora". So no offline GPU/cost estimate exists; mark unknown.

## Ideas

1. Use Muse Glimmer only as a base-eval-first model for multi-step workflows and page-image/chart extraction, not single-step routing.
   - Workflows: /workspace/mt-run/out/workflows/workflow_ticket_to_tool.jsonl and workflow_pdf_reconcile.jsonl (100 each). Score with `python generators/workflows/score.py --suite <suite> --predictions <preds.jsonl>` or `/workspace/mt-jobs/scoring/score_challenge.py --task workflows ...`.
   - Images: /workspace/mt-run/out/multimodal/charts_vlm/challenge.jsonl (80 image rows) and PNG page renders (invoices 60, bank statements 50, contracts 50, business docs 48).
2. If a catalog entry is wanted, an evaluation-only profile like catalog/models/ergo.yaml (methods: []) plus a catalog/external.yaml entry would fit the current schema better than a trainable profile. Your call.
3. Economics reference (ESTIMATE): Muse Glimmer 30B serverless Standard is $0.35 input / $0.04 cached / $1.50 output per 1M tokens (https://fireworks.ai/pricing, https://www.together.ai/pricing). Reasoning tokens at xhigh are not modeled.
4. Earlier draft diff, not applied, kept only for reference:

```diff
--- /dev/null
+++ b/catalog/models/muse-glimmer.yaml
@@ -0,0 +1,5 @@
+id: muse-glimmer
+repo: meta-models/Muse-Glimmer-1.5-30B
+template: chat
+methods: []
+gated: false
```
