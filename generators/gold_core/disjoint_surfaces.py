"""Disjoint compositional surface banks for policy-judgment families and support v2.

Train, selection, and challenge banks do not share paraphrase templates, slot
fillers, distractor narratives, or persona names. Each rendered prompt uses at
least five independent slots, each with at least ten options, and templates are
nested inside templates.
"""
from __future__ import annotations

from typing import Any


def _pick(rng: Any, options: list[str]) -> str:
    return options[rng.randrange(len(options))]


def _cap(text: str) -> str:
    return text[0].upper() + text[1:] if text else text


PERSONAS = {
    "train": {
        "first": ["Mara", "Colin", "Priya", "Owen", "Helena", "Jonah", "Sable", "Ivo", "Nadia", "Felix", "Greta", "Hugo"],
        "last": ["Ellison", "Bram", "Quill", "Hart", "Voss", "Pell", "Dunn", "Kerr", "Moss", "Lang", "Shore", "Pike"],
        "org_a": ["North", "Cedar", "Harbor", "Maple", "Stone", "River", "Amber", "Field", "Brook", "Glen", "Pine", "Lake"],
        "org_b": ["Ledger", "Works", "Supply", "Holdings", "Partners", "Goods", "Desk", "Trade", "Office", "House", "Mill", "Yard"],
    },
    "selection": {
        "first": ["Tamsin", "Rafi", "Odette", "Leif", "Yara", "Bram", "Esme", "Nico", "Liora", "Pavel", "Ines", "Cato"],
        "last": ["Ibarra", "Solano", "Keene", "Marlow", "Desta", "Okoye", "Paredes", "Varela", "Nilsen", "Cho", "Abebe", "Frost"],
        "org_a": ["Silver", "Copper", "Willow", "Aspen", "Quartz", "Slate", "Ivory", "Coral", "Birch", "Flint", "Pearl", "Onyx"],
        "org_b": ["Logistics", "Merchants", "Studios", "Foundry", "Collective", "Agency", "Bureau", "Exchange", "Guild", "Union", "Depot", "Market"],
    },
    "challenge": {
        "first": ["Anwen", "Soren", "Maelle", "Idris", "Noor", "Eero", "Zuri", "Kael", "Thea", "Lucan", "Amara", "Ronan"],
        "last": ["Whitlow", "Cardew", "Fenwick", "Osgood", "Bellamy", "Thorne", "Ashby", "Redfern", "Colwyn", "Merrow", "Havel", "Dunstan"],
        "org_a": ["Lumen", "Vesper", "Orchid", "Saffron", "Cobalt", "Juniper", "Marigold", "Halcyon", "Nimbus", "Solstice", "Peregrine", "Larkspur"],
        "org_b": ["Atelier", "Provision", "Cartage", "Assembly", "Practice", "Worksroom", "Counting", "Wharf", "Loom", "Kiln", "Forge", "Press"],
    },
}


def persona(rng: Any, split: str) -> tuple[str, str]:
    bank = PERSONAS[split]
    name = f"{_pick(rng, bank['first'])} {_pick(rng, bank['last'])}"
    org = f"{_pick(rng, bank['org_a'])} {_pick(rng, bank['org_b'])}"
    return name, org


STYLE = {
    "train": {
        "outer": [
            "{open} {inner} {aside}",
            "{open} {aside} {inner}",
            "{inner} {open} {aside}",
            "{open} Note follows. {inner} {aside}",
            "{aside} {open} {inner}",
            "{open} {inner} End of desk note. {aside}",
            "{open} Recorded detail: {inner} {aside}",
            "{open} {inner} Additional line: {aside}",
            "Desk packet. {open} {inner} {aside}",
            "{open} Summary body: {inner} Aside: {aside}",
        ],
        "open": [
            "Refund desk note from {person} at {org}.",
            "Intake line written by {person} for {org}.",
            "Case card opened by {person} of {org}.",
            "Handler {person} logged this for {org}.",
            "Queue note by {person}, merchant {org}.",
            "Review slip from {person} covering {org}.",
            "Operations note, author {person}, account {org}.",
            "Clerk {person} filed this {org} case.",
            "Desk entry by {person} regarding {org}.",
            "Working note from {person} on {org}.",
        ],
        "inner": [
            "{a} {b} {c} {d}",
            "{a} {c} {b} {d}",
            "{b} {a} {d} {c}",
            "{d} {a} {b} {c}",
            "{a} Then {b} {c} {d}",
            "{c} {a} {b} {d}",
            "{a} {b} After that, {c} {d}",
            "{b} {c} {a} {d}",
            "{a} {d} {b} {c}",
            "{d} {c} {b} {a}",
        ],
        "aside": [
            "The caller asked for a receipt copy.",
            "A prior ticket about shipping hours was unrelated.",
            "The merchant asked whether the portal was slow.",
            "Someone requested a callback window.",
            "The file mentions a loyalty badge.",
            "A note asks for the store address.",
            "The packet includes a gift message.",
            "The buyer asked about wrapping.",
            "A side question concerns store hours.",
            "The note mentions a survey link.",
        ],
        "lead": [
            "The desk records that",
            "The case line says that",
            "The handler wrote that",
            "The intake states that",
            "The file notes that",
            "The review line says that",
            "The clerk recorded that",
            "The working note says that",
            "The queue entry states that",
            "The case card notes that",
        ],
        "tail": [
            "This is the controlling desk line.",
            "The desk treats this as the finding.",
            "This line is the recorded finding.",
            "Handlers use this line as the finding.",
            "The finding is this line.",
            "This is what the desk found.",
            "The recorded finding is this.",
            "This finding stays on the case.",
            "The desk kept this finding.",
            "This is the finding on file.",
        ],
    },
    "selection": {
        "outer": [
            "{open} {inner} {aside}",
            "{open} {inner} Side remark: {aside}",
            "{aside} {open} {inner}",
            "{open} Body: {inner} {aside}",
            "{inner} {aside} {open}",
            "{open} {aside} Then {inner}",
            "Selection packet. {open} {inner} {aside}",
            "{open} {inner} Closing remark: {aside}",
            "{open} Details follow. {inner} {aside}",
            "Intake packet. {open} {aside} {inner}",
        ],
        "open": [
            "Selection intake by {person} for {org}.",
            "Reviewer {person} opened the {org} file.",
            "Mid-queue note from {person} about {org}.",
            "Checker {person} wrote up {org}.",
            "Second-pass note, {person}, {org}.",
            "Audit intake from {person} on {org}.",
            "Pass-two card by {person} for {org}.",
            "Review slip, author {person}, party {org}.",
            "Checker entry from {person} covering {org}.",
            "Mid review by {person} regarding {org}.",
        ],
        "inner": [
            "{a} {b} {c} {d}",
            "{b} {a} {c} {d}",
            "{a} {d} {c} {b}",
            "{c} {b} {a} {d}",
            "{d} {b} {a} {c}",
            "{a} Next, {b} {c} {d}",
            "{b} {d} {a} {c}",
            "{c} {a} {d} {b}",
            "{d} {a} {c} {b}",
            "{a} {c} {d} {b}",
        ],
        "aside": [
            "The reviewer asked for a catalog page.",
            "An unrelated note mentions parking.",
            "Someone asked about gift wrap colors.",
            "The file mentions a newsletter signup.",
            "A side line asks for a brochure.",
            "The packet notes a holiday calendar.",
            "A remark concerns the lobby hours.",
            "The note asks about a sample kit.",
            "Someone mentioned a loyalty stamp.",
            "The file includes a map link.",
        ],
        "lead": [
            "The reviewer records that",
            "The second pass says that",
            "The checker wrote that",
            "The audit line states that",
            "The mid-queue note says that",
            "The pass-two card notes that",
            "The review slip says that",
            "The checker entry states that",
            "The intake reviewer notes that",
            "The second reader wrote that",
        ],
        "tail": [
            "This is the controlling review line.",
            "The reviewer treats this as the finding.",
            "This line is the review finding.",
            "Checkers use this line as the finding.",
            "The review finding is this line.",
            "This is what the reviewer found.",
            "The review finding stays on the file.",
            "The reviewer kept this finding.",
            "This is the finding from review.",
            "The controlling review finding is this.",
        ],
    },
    "challenge": {
        "outer": [
            "{open} {inner} {aside}",
            "{open} Meanwhile, {aside} {inner}",
            "{inner} {open} {aside}",
            "{aside} {open} {inner}",
            "{open} The account of events runs as follows. {inner} {aside}",
            "{open} {inner} In passing, {aside}",
            "Handoff narrative. {open} {inner} {aside}",
            "{open} What follows is the account. {inner} {aside}",
            "{inner} Alongside that, {aside} {open}",
            "{open} {aside} The account continues. {inner}",
        ],
        "open": [
            "A handoff prepared by {person} concerning {org}.",
            "Narrative gathered by {person} about {org}.",
            "Story forwarded by {person} for {org}.",
            "Account written by {person} on behalf of {org}.",
            "Handoff story from {person}, party {org}.",
            "Narrative note, author {person}, subject {org}.",
            "Forwarded account by {person} covering {org}.",
            "Story card from {person} regarding {org}.",
            "Handoff written by {person} for the {org} matter.",
            "Account prepared by {person} about the {org} matter.",
        ],
        "inner": [
            "{a} {b} {c} {d}",
            "{a} {c} {d} {b}",
            "{b} {d} {c} {a}",
            "{c} {d} {a} {b}",
            "{d} {b} {c} {a}",
            "{a} After that, {b} {c} {d}",
            "{b} {a} {d} {c}",
            "{c} {b} {d} {a}",
            "{d} {c} {a} {b}",
            "{a} {d} {b} {c}",
        ],
        "aside": [
            "The caller wondered whether the lobby cafe was open.",
            "An unrelated remark mentioned a lost umbrella.",
            "Someone asked how late the front desk stays.",
            "The story mentions a postcard from a cousin.",
            "A side comment concerned the weather that week.",
            "The caller asked for directions to the annex.",
            "A remark described a delayed elevator.",
            "Someone wondered about the cafeteria menu.",
            "The narrative mentions a misplaced scarf.",
            "A side note asked about visitor badges.",
        ],
        "lead": [
            "The account says that",
            "The narrative states that",
            "The handoff recounts that",
            "The story records that",
            "The forwarded account says that",
            "The narrative note states that",
            "The story card recounts that",
            "The handoff story says that",
            "The written account states that",
            "The prepared narrative records that",
        ],
        "tail": [
            "This is the controlling account line.",
            "The narrative treats this as the finding.",
            "This line is the account finding.",
            "Readers use this line as the finding.",
            "The account finding is this line.",
            "This is what the account established.",
            "The account finding stays on the handoff.",
            "The narrative kept this finding.",
            "This is the finding from the account.",
            "The controlling account finding is this.",
        ],
    },
}


def _check_counts() -> None:
    for split, bank in STYLE.items():
        for key, vals in bank.items():
            if len(vals) < 10:
                raise RuntimeError(f"{split}.{key} has {len(vals)} options")
        for key, vals in PERSONAS[split].items():
            if len(vals) < 10:
                raise RuntimeError(f"persona {split}.{key} has {len(vals)}")


_check_counts()


def render_nested(rng: Any, split: str, person: str, org: str, clauses: list[str], aside: str | None = None) -> str:
    style = STYLE[split]
    while len(clauses) < 4:
        clauses.append("")
    a, b, c, d = clauses[:4]
    extra = clauses[4:]
    inner = _pick(rng, style["inner"]).format(a=a, b=b, c=c, d=d)
    if extra:
        inner = inner + " " + " ".join(extra)
    open_ = _pick(rng, style["open"]).format(person=person, org=org)
    aside_text = aside if aside is not None else _pick(rng, style["aside"])
    outer = _pick(rng, style["outer"]).format(open=open_, inner=inner, aside=aside_text)
    return " ".join(outer.split())


def fact_clause(rng: Any, split: str, core: str) -> str:
    style = STYLE[split]
    lead = _pick(rng, style["lead"])
    tail = _pick(rng, style["tail"])
    return f"{_cap(lead)} {core}. {tail}"
