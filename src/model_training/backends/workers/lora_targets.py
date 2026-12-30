"""Fail closed for explicitly requested, model-specific LoRA targets."""


def validate_lora_targets(model, config: dict) -> None:
    if "lora_override" not in config:
        return
    import torch

    override = config["lora_override"]
    requested = override["target_modules"]
    if (not requested or config.get("target_modules") != requested
            or config.get("lora_r") != override["r"]
            or config.get("lora_alpha") != override["alpha"]):
        raise ValueError("LoRA settings differ from the explicit configuration")
    found = {name: [] for name in requested}
    for path, module in model.named_modules():
        name = path.rsplit(".", 1)[-1]
        if name in found:
            found[name].append(module)
    missing = [name for name, modules in found.items() if not modules]
    if missing:
        raise ValueError("Missing LoRA target modules: " + ", ".join(missing))
    unsupported = [
        name for name, modules in found.items()
        if any(not isinstance(module, torch.nn.Linear) for module in modules)
    ]
    if unsupported:
        raise ValueError("LoRA targets must all be linear modules: " + ", ".join(unsupported))
