"""Seeded, rate-controlled noise and format variations for synthetic data."""

from __future__ import annotations

import datetime
import random

OCR_MAP = {"O": "0", "0": "O", "I": "1", "l": "1", "S": "5", "B": "8"}
QWERTY_NEAR = {
    "a": "sqw", "e": "wrd", "i": "uoj", "o": "ipl", "s": "adw",
    "t": "ryf", "n": "bmh", "r": "etf", "c": "xvd", "d": "sfc",
}


def apply_typo(text: str, rng: random.Random, rate: float = 0.15) -> tuple[str, bool]:
    if rng.random() >= rate or len(text) < 8:
        return text, False
    chars = list(text)
    candidates = [i for i, ch in enumerate(chars) if ch.lower() in QWERTY_NEAR and i > 2]
    if not candidates:
        return text, False
    idx = rng.choice(candidates)
    repl = rng.choice(QWERTY_NEAR[chars[idx].lower()])
    chars[idx] = repl.upper() if chars[idx].isupper() else repl
    return "".join(chars), True


def apply_ocr_noise(token: str, rng: random.Random, rate: float = 0.20) -> tuple[str, bool]:
    if rng.random() >= rate:
        return token, False
    chars = list(token)
    positions = [i for i, ch in enumerate(chars) if ch in OCR_MAP]
    if not positions:
        return token, False
    idx = rng.choice(positions)
    chars[idx] = OCR_MAP[chars[idx]]
    return "".join(chars), True


def apply_casing_whitespace(text: str, rng: random.Random, rate: float = 0.20) -> tuple[str, list[str]]:
    tags: list[str] = []
    if rng.random() < rate:
        mode = rng.choice(["lower", "double_space", "leading_trailing"])
        if mode == "lower":
            text = text.lower()
            tags.append("casing_lower")
        elif mode == "double_space":
            text = text.replace(" ", "  ", 2)
            tags.append("whitespace_double")
        else:
            text = " " + text + " "
            tags.append("whitespace_pad")
    return text, tags


def format_money(minor_units: int, currency: str, style: str) -> str:
    """Format integer minor units (e.g. cents) in diverse real-world styles."""
    neg = minor_units < 0
    abs_u = abs(minor_units)
    major, minor = divmod(abs_u, 100)
    sym_map = {"USD": "$", "EUR": "€", "GBP": "£", "CAD": "CA$", "AUD": "A$", "JPY": "¥", "CHF": "CHF "}
    sym = sym_map.get(currency, f"{currency} ")
    if style == "us_symbol":
        s = f"{sym}{major:,}.{minor:02d}"
    elif style == "eu_comma":
        maj_s = f"{major:,}".replace(",", ".")
        s = f"{maj_s},{minor:02d} {currency}"
    elif style == "iso_prefix":
        s = f"{currency} {major:,}.{minor:02d}"
    elif style == "iso_suffix":
        s = f"{major:,}.{minor:02d} {currency}"
    elif style == "plain_decimal":
        s = f"{major}.{minor:02d}"
    elif style == "space_thousands":
        maj_s = f"{major:,}".replace(",", " ")
        s = f"{currency} {maj_s}.{minor:02d}"
    else:
        s = f"{sym}{major:,}.{minor:02d}"
    if neg:
        if style == "us_symbol":
            return f"({s})"
        return f"-{s}"
    return s


def format_date(d: datetime.date, style: str) -> str:
    if style == "iso":
        return d.isoformat()
    if style == "us_slash":
        return d.strftime("%m/%d/%Y")
    if style == "eu_dot":
        return d.strftime("%d.%m.%Y")
    if style == "long_us":
        return d.strftime("%B %d, %Y")
    if style == "short_mon":
        return d.strftime("%d %b %Y")
    return d.isoformat()
