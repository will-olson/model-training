"""Isolate the training tokenizer from the lightweight CLI's Hub dependencies."""

import json
import os
import subprocess
import sys
from pathlib import Path


def measure(svc, repo, revision, rows):
    """Download tokenizer files only. Never put credentials or dialogue in argv."""
    token, _ = svc.auth.resolve_token()
    command = ["uv", "run", "--no-project", "--python", "3.12"]
    for package in ("transformers==4.57.3", "sentencepiece==0.2.1", "jinja2>=3.1", "protobuf==6.33.5"):
        command.extend(["--with", package])
    command.extend(["python", str(Path(__file__).resolve()), repo, revision])
    response = subprocess.run(
        command,
        check=False,
        input=json.dumps(rows),
        text=True,
        stdout=subprocess.PIPE,
        env={**os.environ, "HF_TOKEN": token} if token else None,
    )
    if response.returncode:
        raise RuntimeError("Tokenizer preflight failed. Check uv, network and model access.")
    return json.loads(response.stdout)


def lengths(tok, rows):
    from model_training.backends.workers.prompts import training_tokens

    if tok.eos_token_id is None:
        raise ValueError("Missing EOS token.")
    result = {}
    for row in rows:
        head, tail = training_tokens(tok, row)
        result[row["id"]] = [len(head) + len(tail), len(tail)]
    return result


if __name__ == "__main__":
    from transformers import AutoTokenizer

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from model_training.backends.workers.prompts import configure_prompt

    tokenizer = AutoTokenizer.from_pretrained(
        sys.argv[1], revision=sys.argv[2], trust_remote_code=False
    )
    configure_prompt(tokenizer, {"model": sys.argv[1], "template": "chat"})
    print(json.dumps(lengths(tokenizer, json.load(sys.stdin))))
