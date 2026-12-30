"""Split-partitioned paraphrase banks guaranteeing zero template crossover across splits."""

from __future__ import annotations

from dataclasses import dataclass
import random


@dataclass(frozen=True)
class SplitBank:
    train: tuple[str, ...]
    selection: tuple[str, ...]
    challenge: tuple[str, ...]

    def __post_init__(self) -> None:
        t, s, c = set(self.train), set(self.selection), set(self.challenge)
        if t & s or t & c or s & c:
            raise ValueError("Paraphrase bank templates must be strictly disjoint across splits")

    def pick(self, split: str, rng: random.Random) -> str:
        bank = getattr(self, split)
        return bank[rng.randrange(len(bank))]
