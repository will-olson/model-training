"""Private local records. Keep receipts and original training reports immutable."""

import json
import os
import tempfile

from model_training.eval import canonical, digest


def fingerprint(data):
    return digest(canonical(data).encode())


def write(path, data):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", delete=False) as tmp:
        json.dump({"body": data, "sha256": fingerprint(data)}, tmp, allow_nan=False)
    os.replace(tmp.name, path)


def read(path):
    obj = json.loads(path.read_text())
    if fingerprint(obj["body"]) != obj["sha256"]:
        raise ValueError(f"Content mismatch in {path.name}")
    return obj["body"]


def directory(svc, record):
    return svc.store.run_dir(record.run_id) / "finetune"
