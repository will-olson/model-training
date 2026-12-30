"""Access and insurance fact cores. Each list has at least 10 options."""

def _ten(prefix: str, tails: list[str]) -> list[str]:
    out = [f"{prefix} {t}".strip() for t in tails]
    if len(out) < 10:
        raise RuntimeError(prefix)
    return out

TAILS_TRAIN = ["on the desk note", "in the case line", "on the intake", "in the file", "on the review line", "in the queue entry", "on the case card", "in the working note", "on the clerk line", "in the desk entry"]
TAILS_SEL = ["on the selection intake", "in the second pass", "on the checker line", "in the audit line", "on the mid-queue note", "in the pass-two card", "on the review slip", "in the checker entry", "on the second reader note", "in the review intake"]
TAILS_CH = ["in the handoff account", "on the narrative", "in the forwarded story", "on the story card", "in the written account", "on the handoff story", "in the prepared narrative", "on the account card", "in the narrative handoff", "on the forwarded account"]

ACCESS_CORE = {"train": {}, "selection": {}, "challenge": {}}

ACCESS_BASE = {
    "train": {
        "employee": "the requester is a current employee",
        "contractor": "the requester is a contractor",
        "vendor": "the requester is an outside vendor",
        "public": "the resource is public",
        "internal": "the resource is internal",
        "confidential": "the resource is confidential",
        "restricted": "the resource is restricted",
        "terminated": "the requester has been terminated",
        "active": "the requester is still active",
        "mgr": "manager approval is recorded",
        "no_mgr": "manager approval is not recorded",
        "mfa": "multi-factor enrollment is complete",
        "no_mfa": "multi-factor enrollment is missing",
        "train_ok": "required training is complete",
        "train_no": "required training is incomplete",
        "sponsor": "a sponsor is named",
        "no_sponsor": "no sponsor is named",
        "emerg": "the request is marked emergency",
        "no_emerg": "the request is not marked emergency",
    },
    "selection": {
        "employee": "the person asking is on staff",
        "contractor": "the person asking is engaged as a contractor",
        "vendor": "the person asking represents a vendor",
        "public": "the target system is public",
        "internal": "the target system is internal",
        "confidential": "the target system is confidential",
        "restricted": "the target system is restricted",
        "terminated": "the person asking has left the company",
        "active": "the person asking is still with the company",
        "mgr": "a manager has approved the request",
        "no_mgr": "a manager has not approved the request",
        "mfa": "the second sign-in factor is enrolled",
        "no_mfa": "the second sign-in factor is not enrolled",
        "train_ok": "the security course is finished",
        "train_no": "the security course is unfinished",
        "sponsor": "an internal sponsor is listed",
        "no_sponsor": "no internal sponsor is listed",
        "emerg": "the ticket is flagged as an emergency",
        "no_emerg": "the ticket is not flagged as an emergency",
    },
    "challenge": {
        "employee": "the ask comes from someone on the payroll",
        "contractor": "the ask comes from a worker engaged for a fixed project",
        "vendor": "the ask comes from a supplier representative",
        "public": "the requested area is open to anyone",
        "internal": "the requested area is for staff generally",
        "confidential": "the requested area holds customer files that stay inside the company",
        "restricted": "the requested area is the room only cleared operators may enter",
        "terminated": "the person asking has already been walked out",
        "active": "the person asking is still engaged",
        "mgr": "the line manager gave the go-ahead",
        "no_mgr": "the line manager has not given the go-ahead",
        "mfa": "the extra sign-in step is already in place",
        "no_mfa": "the extra sign-in step is not in place",
        "train_ok": "the required course was completed",
        "train_no": "the required course was left unfinished",
        "sponsor": "a staff member is standing behind the ask",
        "no_sponsor": "no staff member is standing behind the ask",
        "emerg": "the ask is raised because service is down right now",
        "no_emerg": "the ask is an ordinary request",
    },
}

TAILS = {"train": TAILS_TRAIN, "selection": TAILS_SEL, "challenge": TAILS_CH}
for split, facts in ACCESS_BASE.items():
    for key, base in facts.items():
        ACCESS_CORE[split][key] = _ten(base, TAILS[split])

INS_BASE = {
    "train": {
        "none": "no one was hurt",
        "minor": "one person had a minor injury",
        "severe": "one person had a severe injury",
        "report": "an incident report is attached",
        "no_report": "no incident report is attached",
        "active": "the policy is active",
        "inactive": "the policy is not active",
        "fraud": "the narrative has a fraud signal",
        "no_fraud": "the narrative has no fraud signal",
    },
    "selection": {
        "none": "there were no injuries",
        "minor": "the injury was minor",
        "severe": "the injury was severe",
        "report": "a police report is on the file",
        "no_report": "no police report is on the file",
        "active": "coverage is in force",
        "inactive": "coverage has ended",
        "fraud": "the adjuster flagged a fraud concern",
        "no_fraud": "the adjuster flagged no fraud concern",
    },
    "challenge": {
        "none": "nobody involved needed medical attention",
        "minor": "one person was shaken but walked away with a scrape",
        "severe": "one person was taken from the scene and kept overnight",
        "report": "the responding officer left a written account with the file",
        "no_report": "the responding officer left no written account with the file",
        "active": "premiums were current when the loss happened",
        "inactive": "premiums had stopped before the loss happened",
        "fraud": "parts of the story conflict with the photos",
        "no_fraud": "the story lines up with the photos",
    },
}
INS_CORE = {"train": {}, "selection": {}, "challenge": {}}
for split, facts in INS_BASE.items():
    for key, base in facts.items():
        INS_CORE[split][key] = _ten(base, TAILS[split])
