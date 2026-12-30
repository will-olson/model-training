# Model Scout — Hugging Face Open Models for `model-training`

**Date:** 2026-12-30 (PT)  
**Author:** MadiPeni (Growth, model-training tiger team)  
**Repo baseline:** `will-olson/model-training` `main` (`6afcb4b`, v1.3.1+UI fix)  
**Worker constraints verified from code:**
- `src/model_training/catalog.py`: `ModelProfile.architecture` currently allows only `"causal_lm"`; `methods` allows `["lora", "qlora", "dpo"]`; `extra="forbid"`.
- `src/model_training/backends/workers/peft_worker.py`: loads via `AutoModelForCausalLM.from_pretrained(..., trust_remote_code=False, use_safetensors=True)` and `AutoTokenizer.from_pretrained(...)`; requires a BF16-capable CUDA GPU for remote jobs.
- `requirements-train.txt`: pins `torch==2.8.0`, `transformers==4.57.3`, `peft==0.18.0`, `accelerate==1.12.0`, `huggingface-hub==0.36.0`.
- `src/model_training/backends/workers/bundler.py`: automatically appends `bitsandbytes==0.48.2` when `method == "qlora"`.
- `src/model_training/backends/hf_jobs.py` (`FALLBACK_PER_MINUTE_USD`, offline dry-run rates):
  - `l4x1` (24 GB): $0.035/min ($1.05 / 30m Quick, $6.30 / 180m Pilot)
  - `a10g-small` (24 GB): $0.058/min
  - `a10g-large` (24 GB, higher CPU/RAM): $0.083/min
  - `a100-large` (80 GB): $0.140/min ($4.20 / 30m Quick, $25.20 / 180m Pilot)
  - `h200` (141 GB): $0.200/min ($6.00 / 30m Quick, $36.00 / 180m Pilot)
  - `h200x2` (282 GB): $0.400/min ($12.00 / 30m Quick, $72.00 / 180m Pilot)

---

## 1. Required First Check: `meta-models/Muse-Glimmer-1.5-30B`

- **Source URLs:**
  - Model card & API: https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B (API: https://huggingface.co/api/models/meta-models/Muse-Glimmer-1.5-30B)
  - Config: https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B/raw/main/config.json
  - Getting started: https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B/raw/main/GETTING_STARTED.md
- **Verification of reported claims:**
  - **Exists:** Yes (`gated: false`, 99,263 downloads as of 2026-12-30).
  - **Release date:** Created `2026-12-10`, last modified `2026-12-18` (matches Dec 10, 2026 report).
  - **License:** **Apache 2.0** (`https://www.apache.org/licenses/LICENSE-2.0`). No revenue cap, no MAU cap, no custom attribution beyond standard Apache 2.0 `NOTICE`.
  - **Parameters:** **29.78B** BF16 (`safetensors.total = 29,776,626,688`, ~59.6 GB weights in BF16).
  - **Modality:** **Text + image + video** (`pipeline_tag: image-text-to-text`, dedicated perception encoder; 1,048,576 max context; designed for agentic workflows and coding).
  - **Architecture:** `MuseGlimmerForConditionalGeneration` (`model_type: muse_glimmer`, `text_config.model_type: muse_glimmer_text`, `hidden_size: 6656`, `num_hidden_layers: 52`, `eos_token: "<|end_of_text|>"`, no `chat_template` in `tokenizer_config.json`).
  - **GPU tier on HF Jobs (ESTIMATE):** BF16 LoRA (~60 GB weights + optimizer/activations) needs `h200` (141 GB, $0.20/min) or `a100-large` (80 GB, $0.14/min, tight with gradient checkpointing); NF4 QLoRA (~18 GB weights) fits `a100-large` (80 GB) or `a10g-large`/`l4x1` (24 GB, very tight at 30B).
  - **Trainable today in v1.3.1? NO (Watch-List / Stretch).** Two hard blockers verified from source:
    1. `GETTING_STARTED.md` explicitly warns: *"Until native Muse Glimmer 1.5 support lands in upstream engines, see the Muse Glimmer 1.5 Getting Started guide... We are actively working with upstream engine maintainers and ecosystem partners to land native Muse Glimmer 1.5 support."* It is not in `transformers==4.57.3`.
    2. `peft_worker.py` loads `AutoModelForCausalLM` with `trust_remote_code=False` and text-only `AutoTokenizer`, whereas Muse Glimmer 1.5 is `MuseGlimmerForConditionalGeneration` (`image-text-to-text`).
  - **Task fit (once VLM + transformers upgrade lands):** Top candidate for **multi-step workflow agents**, **page-image VLM extraction**, and **internal-SDK code** at Apache 2.0.

---

## 2. Full Model Family Comparison

| Model Repo | Created / Mod | License & Clauses | Params (Safetensors) | Modality / Arch | v1.3.1 Trainable? | HF Jobs GPU Tier (LoRA / QLoRA) | Best Task Families |
|---|---|---|---|---|---|---|---|
| `meta-models/Muse-Glimmer-1.5-30B` | 2026-12-10 / 12-18 | **Apache 2.0** (no rev/MAU cap) | 29.78B BF16 | text+image+video / `MuseGlimmerForConditionalGeneration` | No (needs upstream `transformers` + VLM worker) | `h200` / `a100-large` | Workflow agents, VLM page extraction, SDK code |
| `Qwen/Qwen4-35B-A3B` | 2026-12-03 / 12-08 | **Apache 2.0** (no rev/MAU cap) | 56.82B total (35B MoE, 3B active + 20B n-gram + 2B MTP) | text+image / `Qwen4MoeForConditionalGeneration` | No (needs `transformers>=5.x` + VLM worker) | `h200x2` or `h200` / `a100-large` | Long-horizon workflow agents, VLM doc extraction |
| `Qwen/Qwen3-4B` | 2025-04-27 / 07-26 | **Apache 2.0** (no rev/MAU cap) | **4.02B** BF16 | text / `Qwen3ForCausalLM` | **YES (today)** | **`l4x1` ($0.035/min)** / `l4x1` | Doc-to-JSON, private-policy support, tool routing, SQL |
| `Qwen/Qwen3-8B` | 2025-04-27 / 07-26 | **Apache 2.0** (no rev/MAU cap) | **8.19B** BF16 | text / `Qwen3ForCausalLM` | **YES (today)** | `a100-large` ($0.14/min) / **`l4x1` ($0.035/min)** | Private-policy support, reconciliation, multi-step workflows, doc-to-JSON |
| `Qwen/Qwen3-14B` | 2025-04-27 / 07-26 | **Apache 2.0** (no rev/MAU cap) | **14.77B** BF16 | text / `Qwen3ForCausalLM` | **YES (today)** | `a100-large` ($0.14/min) / `a10g-large` or `a100-large` | Hard multi-step workflows, complex private rules, clause/contract extraction |
| `Qwen/Qwen2.5-Coder-7B-Instruct` | 2024-09-17 | **Apache 2.0** (no rev/MAU cap) | **7.62B** BF16 | text (code) / `Qwen2ForCausalLM` | **YES (today)** | `a100-large` ($0.14/min) / **`l4x1` ($0.035/min)** | Internal-SDK code (`api-snippets`, `api-request`), `sql-query` |
| `Qwen/Qwen3-30B-A3B` | 2025-04-27 / 07-26 | **Apache 2.0** (no rev/MAU cap) | 30.53B BF16 (3B active MoE) | text / `Qwen3MoeForCausalLM` | Partial (`qwen3_moe` in 4.57.3, needs `h200` BF16 or `a100-large` QLoRA) | `h200` / `a100-large` | High-throughput MoE serving for complex JSON/workflows |
| `google/gemma-4-E4B-it` | 2026-03-02 / 11-03 | **Apache 2.0** (major upgrade over Gemma 3 custom license!) | 8.00B total (E4B effective) | any-to-any (text+image+audio) / `Gemma4ForConditionalGeneration` | No (needs `transformers>=5.x` + VLM worker) | `a100-large` / `l4x1` | Page-image VLM extraction, low-cost multimodal |
| `google/gemma-4-12B-it` | 2026-05-23 / 10-30 | **Apache 2.0** | 11.96B BF16 | any-to-any / `Gemma4UnifiedForConditionalGeneration` | No (needs `transformers>=5.x` + VLM worker) | `a100-large` / `a10g-large` | High-accuracy VLM charts/invoices extraction |
| `google/gemma-3-4b-it` | 2025-02-20 | **Gemma License** (gated=`manual`, Prohibited Use Policy, redistribution notice) | 4.30B | text+image / `Gemma3ForConditionalGeneration` | No (gated + VLM worker) | `l4x1` / `l4x1` | Superseded by ungated Apache 2.0 Gemma 4 |
| `nvidia/NVIDIA-Nemotron-Nano-9B-v2` | 2025-08-12 / 2026-03-05 | **NVIDIA Open Model License** (commercial OK, attribution & redistribution terms, non-OSI) | 8.89B BF16 | text / `NemotronHForCausalLM` (hybrid Mamba-Transformer) | No (`nemotron_h` needs custom/Mamba kernels + `trust_remote_code` in 4.57.3) | `a100-large` / `a10g-large` | Reasoning/tool routing if Mamba kernels added |
| `nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-BF16` | 2026-12-20 / 12-28 | **OpenMDW-1.1** (permissive model license, non-OSI, check legal) | 4.12B BF16 | text / `Dory2ForCausalLM` | No (`dory2` Dec 2026, not in `transformers==4.57.3`) | `l4x1` / `l4x1` | Watch-list small 4B reasoning model |
| `nvidia/Nemotron-3.5-Parse` | 2026-09-03 / 12-11 | **OpenMDW-1.1** | 0.63B | image-text-to-text / `RadioMBartPrefixForCausalLM` | No (encoder-decoder VLM, not `CausalLM`) | `l4x1` | Specialized OCR/document parsing pre-processor |
| `mistralai/Ministral-3-8B-Instruct-2512-BF16` | 2025-10-31 / 2026-11-24 | **Apache 2.0** | 8.92B BF16 | text+image / `Mistral3ForConditionalGeneration` | No (`mistral3`/`ministral3` needs newer `transformers` + VLM worker) | `a100-large` / `l4x1` | Multimodal doc extraction & general tasks once VLM worker lands |
| `mistralai/Ministral-3-14B-Instruct-2512-BF16` | 2025-10-31 / 2026-11-24 | **Apache 2.0** | 13.95B BF16 | text+image / `Mistral3ForConditionalGeneration` | No (`mistral3`/`ministral3` needs newer `transformers` + VLM worker) | `a100-large` / `a10g-large` | Higher-capacity multimodal doc/workflow extraction |
| `mistralai/Mistral-Nemo-Instruct-2407` | 2024-07-17 | **Apache 2.0** | 12.25B BF16 | text / `MistralForCausalLM` | Partial (no `chat_template` in `tokenizer_config.json`, older 2024 base) | `a100-large` / `a10g-large` | Superseded by Qwen3-8B / Qwen3-14B |
| `mistralai/Devstral-Small-2505` | 2025-05-12 / 08-18 | **Apache 2.0** | 23.57B BF16 | text (code) / `MistralForCausalLM` | No (404 on `tokenizer_config.json` — uses `tekken.json` / `mistral-common`) | `a100-large` / `a100-large` | Watch-list for agentic coding once `mistral-common` tokenizer added |
| `meta-llama/Llama-3.2-11B-Vision-Instruct` | 2024-09-18 / 12-04 | **Llama 3.2 Community License** (gated=`manual`, "Built with Llama" attribution, 700M MAU commercial cap, EU multimodal restriction) | 10.67B | text+image / `MllamaForConditionalGeneration` | No (gated + VLM worker) | `a100-large` / `a10g-large` | Vision extraction only if user accepts Llama 3.2 license & VLM worker lands; Gemma 4 / Muse Glimmer / Ministral 3 are better Apache 2.0 alternatives |

---

## 3. Source URLs Cited

- `meta-models/Muse-Glimmer-1.5-30B`: https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B
- `Qwen/Qwen4-35B-A3B`: https://huggingface.co/Qwen/Qwen4-35B-A3B
- `Qwen/Qwen3-4B`: https://huggingface.co/Qwen/Qwen3-4B (LICENSE: https://huggingface.co/Qwen/Qwen3-4B/blob/main/LICENSE)
- `Qwen/Qwen3-8B`: https://huggingface.co/Qwen/Qwen3-8B (LICENSE: https://huggingface.co/Qwen/Qwen3-8B/blob/main/LICENSE)
- `Qwen/Qwen3-14B`: https://huggingface.co/Qwen/Qwen3-14B (LICENSE: https://huggingface.co/Qwen/Qwen3-14B/blob/main/LICENSE)
- `Qwen/Qwen3-30B-A3B`: https://huggingface.co/Qwen/Qwen3-30B-A3B
- `Qwen/Qwen2.5-Coder-7B-Instruct`: https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct
- `google/gemma-4-E4B-it`: https://huggingface.co/google/gemma-4-E4B-it (License: https://ai.google.dev/gemma/docs/gemma_4_license)
- `google/gemma-4-12B-it`: https://huggingface.co/google/gemma-4-12B-it
- `google/gemma-3-4b-it`: https://huggingface.co/google/gemma-3-4b-it
- `nvidia/NVIDIA-Nemotron-Nano-9B-v2`: https://huggingface.co/nvidia/NVIDIA-Nemotron-Nano-9B-v2 (License: https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/)
- `nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-BF16`: https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-BF16 (License: https://openmdw.ai/license/1-1/)
- `nvidia/Nemotron-3.5-Parse`: https://huggingface.co/nvidia/Nemotron-3.5-Parse
- `mistralai/Ministral-3-8B-Instruct-2512-BF16`: https://huggingface.co/mistralai/Ministral-3-8B-Instruct-2512-BF16
- `mistralai/Ministral-3-14B-Instruct-2512-BF16`: https://huggingface.co/mistralai/Ministral-3-14B-Instruct-2512-BF16
- `mistralai/Mistral-Nemo-Instruct-2407`: https://huggingface.co/mistralai/Mistral-Nemo-Instruct-2407
- `mistralai/Devstral-Small-2505`: https://huggingface.co/mistralai/Devstral-Small-2505
- `meta-llama/Llama-3.2-11B-Vision-Instruct`: https://huggingface.co/meta-llama/Llama-3.2-11B-Vision-Instruct

---

## 4. Top 4 Catalog Picks Added Now (Zero `src/` Changes, Immediate v1.3.1 Compatibility)

All 4 picks are **Apache 2.0**, **ungated**, natively supported by `transformers==4.57.3` with `AutoModelForCausalLM` and `trust_remote_code=False`, have verified `chat_template` and `eos_token` in `tokenizer_config.json`, and use standard `q_proj, v_proj` (and `k_proj, o_proj`) linear projections:

1. **`qwen3-4b` (`Qwen/Qwen3-4B`)** — Ungated Apache 2.0 4B replacement/complement to gated Llama 3.2 3B. Runs on `l4x1` ($0.035/min = $1.05 Quick / $6.30 Pilot) for both LoRA and QLoRA. Ideal for high-volume `doc-to-json`, `private-policy support`, and `tool-router`.
2. **`qwen3-8b` (`Qwen/Qwen3-8B`)** — Strongest ungated Apache 2.0 8B dense model for v1.3.1. Runs BF16 LoRA on `a100-large` ($0.14/min) or NF4 QLoRA on `l4x1` ($0.035/min — 4× cheaper!). Ideal for `private-policy support`, `reconciliation-messy`, and `multi-step workflow agents`.
3. **`qwen25-coder-7b` (`Qwen/Qwen2.5-Coder-7B-Instruct`)** — Code-specialized Apache 2.0 7.6B model. Directly targets `internal-SDK code` (`api-snippets`, `api-request`) and `sql-query` where general 3B–7B models drop syntax/contract details.
4. **`qwen3-14b` (`Qwen/Qwen3-14B`)** — High-capacity Apache 2.0 14.8B dense model for the hardest private-rule, contract-clause, and multi-step workflow tasks where 4B–8B plateaus, while still fitting single-GPU `a100-large` (80 GB) for BF16 LoRA and `a10g-large`/`a100-large` for QLoRA.

**Watch-list (Stage 2 after VLM worker + `transformers>=5.x` upgrade):** `google/gemma-4-E4B-it`, `google/gemma-4-12B-it`, `mistralai/Ministral-3-8B-Instruct-2512-BF16`, `meta-models/Muse-Glimmer-1.5-30B`, and `Qwen/Qwen4-35B-A3B`. See `proposals/STRETCH_VLM_QLORA_WATCHLIST.md`.
