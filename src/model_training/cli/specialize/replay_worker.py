"""Copied next to the bundled training worker inside an isolated uv environment."""

import json
import sys
from pathlib import Path


def main():
    from peft import PeftModel
    from training_worker import base_model, generate

    folder = Path(sys.argv[1])
    config = json.loads((folder / "report.json").read_text())
    base, tok = base_model(config)
    if config.get("probe_only"):
        generate(base, tok, "Return JSON.", 1)
        print(
            json.dumps({"device": str(base.device), "dtype": str(base.dtype)}),
            flush=True,
        )
        return
    model = PeftModel.from_pretrained(base, str(folder))
    model.eval()
    limit = config.get("limit", 128)

    def predict(prompts, label):
        results = {}
        for index, (key, prompt) in enumerate(prompts.items(), 1):
            if len(prompts) > 1 and (index == 1 or index % 6 == 0):
                print(
                    f"{label} · generating {index}/{len(prompts)}",
                    file=sys.stderr,
                    flush=True,
                )
            results[key] = generate(model, tok, prompt, limit)
        return results

    for line in sys.stdin:
        batch = json.loads(line)
        if "selection" in batch:
            with model.disable_adapter():
                selected = {
                    name: predict(inputs, name)
                    for name, inputs in batch["selection"].items()
                }
            print(json.dumps({"outputs": selected}), flush=True)
            continue
        with model.disable_adapter():
            outputs = {"base": predict(batch["base"], "Base")}
            if "control" in batch:
                outputs["control"] = predict(batch["control"], "Prompt control")
        outputs["adapter"] = predict(batch["base"], "Adapter")
        print(
            json.dumps(
                {
                    "outputs": outputs,
                    "device": str(model.device),
                    "dtype": str(model.dtype),
                    "limit": limit,
                    "do_sample": False,
                }
            ),
            flush=True,
        )


if __name__ == "__main__":
    main()
