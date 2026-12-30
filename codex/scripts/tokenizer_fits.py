"""Check preset and locked datasets with a model's real tokenizer, without weights.

Run in an environment with transformers installed. The default is offline; use
--download to allow the Hugging Face client to download public tokenizers.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from model_training.backends.workers.prompts import configure_prompt
from model_training.catalog import profiles
from model_training.recipes import RecipeRegistry

from codex.scripts.preflight import check_rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, help="Catalog model ID")
    parser.add_argument("--revision", help="Pin a Hugging Face model revision")
    parser.add_argument("--dataset", type=Path, action="append", default=[],
                        help="Also check a custom JSONL; repeat for train and locked data")
    parser.add_argument("--template", choices=("task", "chat"), default="chat",
                        help="Prompt template for custom datasets")
    parser.add_argument("--limit", type=int, default=128, choices=range(1, 129),
                        help="Answer token limit for custom datasets")
    parser.add_argument("--download", action="store_true", help="Allow tokenizer download")
    args = parser.parse_args()

    from transformers import AutoTokenizer

    registry = RecipeRegistry()
    profile = profiles(registry).get(args.model)
    if not profile:
        raise ValueError("Unknown trainable model ID")
    tok = AutoTokenizer.from_pretrained(profile.repo, revision=args.revision,
                                        local_files_only=not args.download, trust_remote_code=False)
    if tok.eos_token_id is None:
        raise ValueError("Tokenizer has no EOS token")
    results = []
    for spec in registry.list(trainable_only=True):
        for preset in spec.presets:
            if preset.kind != "adapter" or preset.model_id != profile.id:
                continue
            configure_prompt(tok, {
                "model": profile.repo,
                "template": preset.template or profile.template,
            })
            dataset = registry.dataset_path(spec.key, preset.method, preset.dataset)
            sources = {dataset, *registry.recipe_dir(spec.key).rglob("*locked*.jsonl")}
            for source in sorted(sources):
                rows = [json.loads(line) for line in Path(source).read_text().splitlines() if line.strip()]
                longest, answer = check_rows(tok, rows, spec.generation_limit)
                results.append({"preset": preset.id, "dataset": str(source), "rows": len(rows),
                                "max_total_tokens": longest, "max_answer_tokens": answer})
    configure_prompt(tok, {"model": profile.repo, "template": args.template})
    for source in args.dataset:
        rows = [json.loads(line) for line in source.read_text().splitlines() if line.strip()]
        longest, answer = check_rows(tok, rows, args.limit)
        results.append({"preset": None, "dataset": str(source), "rows": len(rows),
                        "template": args.template, "max_total_tokens": longest,
                        "max_answer_tokens": answer})
    print(json.dumps({"model": profile.repo, "requested_revision": args.revision,
                      "resolved_revision": tok.init_kwargs.get("_commit_hash"),
                      "results": results, "checked": len(results)}, indent=2))


if __name__ == "__main__":
    main()
