"""Status rules. Strictest first, and any doubt resolves to the stricter status. Rules, not model confidence."""
import re
from datetime import date

from .config import FACTS, SENSITIVE_PATTERNS
from .textutil import content_tokens
from .verify import unsupported_numbers

READY, NEEDS_REVIEW, CANT_ANSWER = "ready", "needs_review", "cant_answer"


def classify(question: str, draft, citations, index):
    """Return (status, reason, flags). flags is the full list of reasons a human should look at."""
    cfg = index.cfg

    # --- can't answer: no usable evidence -------------------------------------------------------------------
    if draft.abstained or not draft.answer:
        return CANT_ANSWER, "no relevant source found", ["no_evidence"]
    if draft.support < cfg.min_support:
        return CANT_ANSWER, f"sources cover only {draft.support:.0%} of the question's key terms", ["weak_support"]
    for ent in re.findall(r"\bFund\s+([IVX]+)\b", question):
        if not any(f"Fund {ent}" in c["quote"] for c in citations):
            return CANT_ANSWER, f"no source covers Fund {ent}", ["entity_not_covered"]

    # --- needs review: evidence exists but a human must look -------------------------------------------------
    flags = []
    bad = [c for c in citations if not c["verified"]]
    if bad:
        flags.append(f"unverified_quote: {len(bad)} citation(s) not found verbatim in the source")
    nums = unsupported_numbers(draft.answer, citations)
    if nums:
        flags.append(f"unsupported_number: {', '.join(sorted(nums))} not in any verified quote")

    for c in citations:
        if c["source_type"] == "library":
            e = index.lib_by_id[c["source_id"]]
            until, label = date.fromisoformat(e["valid_until"]), f"library answer {e['id']}"
        else:
            d = index.docs[c["source_id"]]
            until, label = d.valid_until, d.title
        if until < index.today:
            flags.append(f"stale_source: {label} expired on {until.isoformat()}")
            break

    qtoks = set(content_tokens(question))
    for name, spec in FACTS.items():
        if any(t in qtoks for t in spec["triggers"]):
            vals = index.fact_values(spec["pattern"])
            if len({v for _, v in vals}) > 1:
                flags.append("conflict: " + name + " " + " vs ".join(f"{v} ({doc})" for doc, v in vals))

    for label, pat in SENSITIVE_PATTERNS.items():
        if re.search(pat, question, re.I):
            flags.append(f"sensitive_topic: {label}")

    if flags:
        return NEEDS_REVIEW, flags[0], flags
    return READY, "every quote verified, sources current, no conflicts", []
