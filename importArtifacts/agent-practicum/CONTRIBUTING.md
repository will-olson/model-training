# Rebuild and verify

Start from a clean tree. Use Python 3.12 and uv. No credentials are needed below.

```sh
python3 build_app.py
uv run --with huggingface_hub==2.8.0 python -m unittest -v
uv run lab.py smoke runs/sanity
uv run --no-project --python 3.12 --with-requirements requirements-train.txt python -m tests.miniatures
uv run --no-project --python 3.12 --with-requirements requirements-train.txt python -m tests.preference
```

For browser tests install Playwright and Chromium and run python tests/ui.py. Set CHROMIUM for a custom executable. The optional kits/generate.py script regenerates synthetic fixtures and requires Inkscape. Back up any changes before running it.

Review the recipe, licenses, files, hardware and scoring contract with every change. A new recipe needs an independent held-out test, a field-level validator and a documented failure mode. The visual guide and dashboard should distinguish measurements from targets.

For public distribution use a clean checkout. Inspect the manifest and run `uv run lab.py publish --public` only if you intend to upload the listed files publicly under your HF account. The static Space is also a Git remote. Review all embedded data first. The remote URL is https://huggingface.co/spaces/OWNER/agent-practicum-v2 after creation. To publish on GitHub use your own authenticated remote. Neither route is required for training.
