"""Disjoint compositional surface banks for policy-judgment families and support v3.

Train, selection, and challenge banks do not share paraphrase templates, slot
fillers, distractor narratives, or persona names, and avoid overlapping content
vocabulary in wrappers so sentence similarity stays well below 0.80.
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
        "first": ["Tamsin", "Rafi", "Odette", "Leif", "Yara", "Bramwell", "Esme", "Nico", "Liora", "Pavel", "Ines", "Cato"],
        "last": ["Ibarra", "Solano", "Keene", "Marlow", "Desta", "Okoye", "Paredes", "Varela", "Nilsen", "Cho", "Abebe", "Frost"],
        "org_a": ["Silver", "Copper", "Willow", "Aspen", "Quartz", "Slate", "Ivory", "Coral", "Birch", "Flint", "Pearl", "Onyx"],
        "org_b": ["Logistics", "Merchants", "Studios", "Foundry", "Collective", "Agency", "Bureau", "Exchange", "Guild", "Union", "Depot", "Market"],
    },
    "challenge": {
        "first": ["Anwen", "Soren", "Maelle", "Idris", "Noor", "Eero", "Zuri", "Kael", "Thea", "Lucan", "Amara", "Ronan"],
        "last": ["Whitlow", "Cardew", "Fenwick", "Osgood", "Bellamy", "Thorne", "Ashby", "Redfern", "Colwyn", "Merrow", "Havel", "Dunstan"],
        "org_a": ["Lumen", "Orchid", "Saffron", "Cobalt", "Juniper", "Marigold", "Halcyon", "Nimbus", "Solstice", "Peregrine", "Larkspur", "Beryl"],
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
            "{open} Log entry follows. {inner} {aside}",
            "{aside} {open} {inner}",
            "{open} {inner} End of desk log. {aside}",
            "{open} Filed particulars: {inner} {aside}",
            "{open} {inner} Extra remark: {aside}",
            "Desk folder. {open} {inner} {aside}",
            "{open} Case body: {inner} Side item: {aside}",
        ],
        "open": [
            "Desk note from {person} at {org}.",
            "Intake log written by {person} for {org}.",
            "Case card opened by {person} of {org}.",
            "Handler {person} filed this for {org}.",
            "Queue slip by {person}, client {org}.",
            "Operations memo from {person} covering {org}.",
            "Clerk {person} logged this {org} folder.",
            "Working sheet from {person} on {org}.",
            "Desk entry by {person} regarding {org}.",
            "Intake sheet prepared by {person} for {org}.",
        ],
        "inner": [
            "{a} {b} {c} {d}",
            "{a} {c} {b} {d}",
            "{b} {a} {d} {c}",
            "{d} {a} {b} {c}",
            "{a} Then {b} {c} {d}",
            "{c} {a} {b} {d}",
            "{a} {b} Next, {c} {d}",
            "{b} {c} {a} {d}",
            "{a} {d} {b} {c}",
            "{d} {c} {b} {a}",
        ],
        "aside": [
            "The caller asked for a receipt copy.",
            "A prior ticket about shipping hours was unrelated.",
            "The merchant asked whether the portal was slow.",
            "Someone requested a callback window.",
            "The folder mentions a loyalty badge.",
            "A note asks for the store address.",
            "The packet includes a gift message.",
            "The buyer asked about wrapping.",
            "A side question concerns store hours.",
            "The slip mentions a survey link.",
        ],
        "lead": [
            "The desk log states that",
            "The case card states that",
            "The handler logged that",
            "The intake sheet shows that",
            "The folder records that",
            "The operations memo says that",
            "The clerk entered that",
            "The working sheet says that",
            "The queue slip shows that",
            "The desk entry states that",
        ],
        "tail": [
            "Kept on the desk log.",
            "Logged as a case fact.",
            "Saved on the intake sheet.",
            "Stored inside the clerk folder.",
            "Recorded on the queue slip.",
            "Marked on the operations memo.",
            "Held in the working sheet.",
            "Filed under the desk entry.",
            "Entered on the case card.",
            "Confirmed on the intake log.",
        ],
    },
    "selection": {
        "outer": [
            "{open} {inner} {aside}",
            "{open} {inner} Secondary remark: {aside}",
            "{aside} {open} {inner}",
            "{open} Audit summary: {inner} {aside}",
            "{inner} {aside} {open}",
            "{open} {aside} Subsequently {inner}",
            "Validation bundle. {open} {inner} {aside}",
            "{open} {inner} Closing check: {aside}",
            "{open} Verification items follow. {inner} {aside}",
            "Pass-two bundle. {open} {aside} {inner}",
        ],
        "open": [
            "Validation check by {person} for {org}.",
            "Auditor {person} examined the {org} dossier.",
            "Second-pass summary from {person} about {org}.",
            "Checker {person} inspected {org}.",
            "Mid-queue verification, {person}, {org}.",
            "Audit dossier from {person} on {org}.",
            "Pass-two tally by {person} for {org}.",
            "Verification brief, author {person}, party {org}.",
            "Checker brief from {person} covering {org}.",
            "Secondary audit by {person} regarding {org}.",
        ],
        "inner": [
            "{a} {b} {c} {d}",
            "{b} {a} {c} {d}",
            "{a} {d} {c} {b}",
            "{c} {b} {a} {d}",
            "{d} {b} {a} {c}",
            "{a} Afterward, {b} {c} {d}",
            "{b} {d} {a} {c}",
            "{c} {a} {d} {b}",
            "{d} {a} {c} {b}",
            "{a} {c} {d} {b}",
        ],
        "aside": [
            "The auditor asked for a catalog page.",
            "An unrelated remark mentions parking.",
            "Someone inquired about gift wrap colors.",
            "The dossier mentions a newsletter signup.",
            "A margin comment requests a brochure.",
            "The bundle notes a holiday calendar.",
            "A comment concerns the lobby hours.",
            "The brief asks about a sample kit.",
            "Someone mentioned a loyalty stamp.",
            "The dossier includes a map link.",
        ],
        "lead": [
            "The auditor verified that",
            "The second pass indicates that",
            "The checker inspected and saw that",
            "The audit brief documents that",
            "The verification tally reports that",
            "The pass-two summary indicates that",
            "The validation dossier confirms that",
            "The checker brief reports that",
            "The secondary audit documents that",
            "The inspection pass verified that",
        ],
        "tail": [
            "Verified during pass-two inspection.",
            "Checked against the audit dossier.",
            "Confirmed by the validation brief.",
            "Noted in the checker tally.",
            "Retained inside the verification bundle.",
            "Documented for secondary audit.",
            "Attested on the pass-two summary.",
            "Preserved in the mid-queue check.",
            "Logged for auditor review.",
            "Backed by the validation check.",
        ],
    },
    "challenge": {
        "outer": [
            "{open} {inner} {aside}",
            "{open} Meanwhile, {aside} {inner}",
            "{inner} {open} {aside}",
            "{aside} {open} {inner}",
            "{open} The chronology unfolds below. {inner} {aside}",
            "{open} {inner} In passing, {aside}",
            "Handoff chronicle. {open} {inner} {aside}",
            "{open} Below is what transpired. {inner} {aside}",
            "{inner} Alongside that, {aside} {open}",
            "{open} {aside} The chronicle continues. {inner}",
        ],
        "open": [
            "Handoff chronicle gathered by {person} concerning {org}.",
            "Narrative assembled by {person} about {org}.",
            "Dispatched story from {person} for {org}.",
            "Chronicle drafted by {person} on behalf of {org}.",
            "Field story from {person}, party {org}.",
            "Dispatched narrative, writer {person}, subject {org}.",
            "Forwarded chronicle by {person} covering {org}.",
            "Story dispatch from {person} regarding {org}.",
            "Handoff drafted by {person} for the {org} matter.",
            "Chronicle assembled by {person} about the {org} matter.",
        ],
        "inner": [
            "{a} {b} {c} {d}",
            "{a} {c} {d} {b}",
            "{b} {d} {c} {a}",
            "{c} {d} {a} {b}",
            "{d} {b} {c} {a}",
            "{a} Thereafter, {b} {c} {d}",
            "{b} {a} {d} {c}",
            "{c} {b} {d} {a}",
            "{d} {c} {a} {b}",
            "{a} {d} {b} {c}",
        ],
        "aside": [
            "The visitor wondered whether the downstairs cafe was open.",
            "An unrelated comment mentioned a lost umbrella.",
            "Someone wondered how late the reception stays staffed.",
            "The chronicle mentions a postcard from a cousin.",
            "A stray remark concerned the rain that week.",
            "The visitor asked for directions to the east wing.",
            "A passing remark described a stalled elevator.",
            "Someone wondered about the cafeteria menu.",
            "The chronicle mentions a misplaced scarf.",
            "A stray comment asked about guest lanyards.",
        ],
        "lead": [
            "The chronicle recounts that",
            "The narrative relates that",
            "The handoff conveys that",
            "The dispatched story explains that",
            "The forwarded chronicle relates that",
            "The field story conveys that",
            "The story dispatch explains that",
            "The drafted chronicle recounts that",
            "The narrative dispatch relates that",
            "The assembled story conveys that",
        ],
        "tail": [
            "Part of the dispatched chronicle.",
            "Carried in the handoff narrative.",
            "Present in the field story.",
            "Included with the story dispatch.",
            "Conveyed by the forwarded chronicle.",
            "Reflected in the assembled narrative.",
            "Contained within the handoff draft.",
            "Captured in the narrative dispatch.",
            "Related throughout the chronicle.",
            "Set out in the field dispatch.",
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
