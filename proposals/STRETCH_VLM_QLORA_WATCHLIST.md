# Stretch: VLM Training Path Gaps, QLoRA Cost Cuts & Model-Upgrade Watch List

**Date:** 2026-12-30 (PT)  
**Author:** MadiPeni (Growth)

---

## 1. Exact Code Gaps for VLM (Image + Text) Fine-Tuning

Verified by reading `catalog.py`, `peft_worker.py`, `hf_jobs.py`, `bundler.py`, and `requirements-train.txt` on `main` (`6afcb4b`):

1. **`src/model_training/catalog.py` (line 13):**
   - `architecture: Literal["causal_lm"] = "causal_lm"` rejects multimodal architectures.
   - **Needed:** Add `"image_text_to_text"` (or `"multimodal_lm"`) to `ModelProfile.architecture`, plus optional `freeze_vision_tower: bool = True`.
2. **`src/model_training/backends/workers/peft_worker.py` (lines 22–60, 254–285):**
   - `base_model()` hardcodes `AutoModelForCausalLM.from_pretrained(...)` and `AutoTokenizer.from_pretrained(...)`.
   - **Needed:** When `architecture == "image_text_to_text"`, load `AutoModelForImageTextToText.from_pretrained(...)` and `AutoProcessor.from_pretrained(...)`; update `batches()` and `generate()` to read `row["image"]` (staged alongside `data.jsonl`), open via `PIL.Image.open()`, and pass `pixel_values` + `image_grid_thw` (where applicable) into `adapted(...)` and `model.generate(...)`.
   - Also increase `maxlen` (currently hardcoded to `1024` in `batches()` and `generate()`) because a single rendered PDF page PNG expands to 512–1,500+ visual tokens!
3. **`src/model_training/backends/hf_jobs.py` (lines 170–225):**
   - `submit_adapter()` currently stages only `data.jsonl` into the private dataset repo.
   - **Needed:** Stage referenced local image files (e.g. `charts/*.png`, `pngs/*.png`) into the same private dataset repo with SHA-256 manifest verification so the remote worker can read `/mnt/training/<relative_image_path>`.
4. **`requirements-train.txt` & `bundler.py`:**
   - `requirements-train.txt` pins `transformers==4.57.3` and omits `pillow`.
   - **Needed:** Add `pillow` (and `torchvision` if required by processor) when bundling VLM jobs, and upgrade `transformers` (to `>=5.x` once stable/verified) to unlock `gemma4`, `mistral3`, `qwen4_moe`, and `muse_glimmer`.

---

## 2. QLoRA Cost-Reduction Options (Available TODAY)

Verified in `src/model_training/backends/workers/bundler.py` (line 60) and `peft_worker.py` (lines 83–84, 261–275):
- **QLoRA is already implemented and wired!** Passing `--method qlora --backend peft` automatically appends `bitsandbytes==0.48.2` to the PEP 723 worker script, loads 4-bit NF4 with double quantization and BF16 compute, and calls `peft.prepare_model_for_kbit_training(..., use_gradient_checkpointing=False)`.
- **Immediate savings (using `hf_jobs.py:FALLBACK_PER_MINUTE_USD`):**
  - 7B–8B models (`qwen3-8b`, `qwen25-coder-7b`, `mistral`): BF16 LoRA needs `a100-large` ($0.140/min → **$25.20** / 180m Pilot). NF4 QLoRA fits `l4x1` ($0.035/min → **$6.30** / 180m Pilot) — **4× (75%) cheaper**.
  - 14B models (`qwen3-14b`): BF16 LoRA needs `a100-large` ($0.140/min). NF4 QLoRA fits `a10g-large` ($0.083/min) — **41% cheaper**.
- **One small future optimization (separate `src/` PR later):** `peft_worker.py:84` currently sets `use_gradient_checkpointing=False`. Enabling `use_gradient_checkpointing=True` for QLoRA cuts activation VRAM further, making 14B QLoRA safer on 24 GB GPUs (`l4x1`/`a10g-large`) and enabling longer contexts (>1024 tokens) without OOM.

---

## 3. Model-Upgrade Watch List (2026–2027)

| Model | License | Why Watch | Exact Trigger to Add to `catalog/models/` |
|---|---|---|---|
| `meta-models/Muse-Glimmer-1.5-30B` | Apache 2.0 | 29.78B multimodal (text+image+video), 1M ctx, built for agentic & coding workflows | Native `muse_glimmer` lands in upstream `transformers` + VLM worker PR merges |
| `google/gemma-4-E4B-it` & `gemma-4-12B-it` | Apache 2.0 | Huge license win over gated Gemma 3; strong `any-to-any` 4B/12B multimodal | `transformers>=5.x` pin + VLM worker PR merges |
| `mistralai/Ministral-3-8B-Instruct-2512-BF16` | Apache 2.0 | 8.92B multimodal, 262k ctx | `transformers>=5.x` (`mistral3`/`ministral3`) + VLM worker PR merges |
| `Qwen/Qwen4-35B-A3B` | Apache 2.0 | 35B MoE (3B active) + vision + 1M ctx; strong long-horizon agent | `transformers>=5.x` (`qwen4_moe`) + VLM worker + MoE QLoRA verification |
| `nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-BF16` | OpenMDW-1.1 | Fresh Dec 2026 4.1B 262k-ctx model | Legal OK on OpenMDW-1.1 + upstream `dory2` in `transformers` |
| `mistralai/Devstral-Small-2505` | Apache 2.0 | 23.6B agentic coding specialist | Add `mistral-common` tokenizer support (`tekken.json`) to worker |
