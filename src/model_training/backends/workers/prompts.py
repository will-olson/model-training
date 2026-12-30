"""Shared prompt rendering for standalone training and evaluation workers."""

import re


def configure_prompt(tok, config: dict) -> None:
    template = config.get("template", "task")
    if template not in ("task", "chat"):
        raise ValueError(f"Unsupported prompt template: {template}")
    tok._training_template = template
    tok._training_qwen3_no_thinking = bool(
        template == "chat"
        and re.search(r"(?:^|/)qwen3(?:[-_/]|$)", config.get("model", ""), re.IGNORECASE)
    )


def format_prompt(tok, prompt: str) -> str:
    if getattr(tok, "_training_template", "task") != "chat":
        return "### Task\n" + prompt + "\n### Answer\n"
    kwargs = {}
    if getattr(tok, "_training_qwen3_no_thinking", False):
        template = getattr(tok, "chat_template", None)
        if not isinstance(template, str) or "enable_thinking" not in template:
            raise ValueError("Qwen3 chat template must support enable_thinking=False")
        kwargs["enable_thinking"] = False
    return tok.apply_chat_template(
        [{"role": "user", "content": prompt}],
        tokenize=False,
        add_generation_prompt=True,
        **kwargs,
    )


def encode_prompt(tok, prompt: str) -> list[int]:
    return tok.encode(format_prompt(tok, prompt), add_special_tokens=False)
