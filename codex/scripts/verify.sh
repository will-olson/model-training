#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
uv sync --locked --extra dev
.venv/bin/python -m pytest -q
.venv/bin/python -m pytest -q generators/audit_independent/test_api_and_gold.py generators/audit_independent/test_baselines.py generators/audit_independent/test_retrieval_determinism.py
.venv/bin/python -m generators.audit_independent.spec_pins > /dev/null
.venv/bin/python codex/scripts/schemas.py --check
node --input-type=module --check < src/model_training/web/app.js
node --input-type=module --check < src/model_training/web/quick.js
node --input-type=module --check < src/model_training/web/api.js
uv build --wheel
if [[ "${1:-}" == "--workers" ]]; then
  work=$(mktemp -d)
  uv venv "$work/train" --python 3.12
  uv pip install --python "$work/train/bin/python" --index-url https://download.pytorch.org/whl/cpu 'torch==2.8.0+cpu'
  uv pip install --python "$work/train/bin/python" -r requirements-train.txt trl==0.24.0 datasets==4.3.0
  .venv/bin/python codex/scripts/integration.py "$work/train/bin/python"
  .venv/bin/python codex/scripts/specialize_smoke.py "$work/train/bin/python"
  .venv/bin/python codex/scripts/domain_smoke.py "$work/train/bin/python"
fi
