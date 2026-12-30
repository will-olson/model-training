"""Deterministic seed derivation and Faker factories for model-training generators."""

from __future__ import annotations

import hashlib
import random
from faker import Faker

SCALE_PRESETS: dict[str, dict[str, int]] = {
    "quick": {"train": 64, "selection": 32, "challenge": 100},
    "pilot": {"train": 1200, "selection": 160, "challenge": 200},
    "large": {"train": 5000, "selection": 400, "challenge": 500},
    "mega": {"train": 10000, "selection": 500, "challenge": 600},
}


def derive_seed(master_seed: int, task: str, split: str, family: str, index: int) -> int:
    """Derive a 64-bit deterministic seed so adding rows never shifts earlier rows."""
    payload = f"{master_seed}|{task}|{split}|{family}|{index}".encode("utf-8")
    digest = hashlib.sha256(payload).digest()
    return int.from_bytes(digest[:8], "big")


def make_rng(master_seed: int, task: str, split: str, family: str, index: int) -> random.Random:
    return random.Random(derive_seed(master_seed, task, split, family, index))


def make_faker(
    master_seed: int,
    task: str,
    split: str,
    family: str,
    index: int,
    locale: str = "en_US",
) -> Faker:
    f = Faker(locale)
    f.seed_instance(derive_seed(master_seed, task, split, family, index))
    return f
