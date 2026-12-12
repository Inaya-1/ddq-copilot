"""Status rules. Strictest first, and any doubt resolves to the stricter status. Rules, not model confidence."""
import re
from datetime import date

from .config import FACTS, SENSITIVE_PATTERNS
from .textutil import content_tokens, covered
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

    topic = topic_mismatch(question, draft, citations, index)
    if topic:
        flags.append(topic)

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


# What kind of answer a question asks for. If the answer does not contain that kind of thing, it is probably about
# something else (a classic expected-answer-type check from question answering).
_NUM = r"(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|twelve)"
ANSWER_TYPES = [
    (r"\bhow\s+long\b", "a duration", rf"\b{_NUM}[\s-]+(?:years?|months?|weeks?|days?|hours?)\b"),
    (r"\bhow\s+(?:often|frequently)\b", "a frequency",
     r"\b(?:annual(?:ly)?|quarter(?:ly)?|monthly|weekly|daily|twice|once|every|each\s+(?:year|quarter|month))\b"),
    (r"\bhow\s+many\b", "a number", rf"\b{_NUM}\b"),
]
_SKIP = {"is", "are", "was", "were", "does", "do", "did", "has", "have", "the", "a", "an", "kind", "type", "types", "of"}


def focus_word(question: str):
    """The thing a which/what question asks for: 'Which sectors ...' -> 'sector'. None when there is no clear one."""
    m = re.search(r"\b(?:which|what)\b(.*)", question, re.I)
    if not m:
        return None
    for w in re.findall(r"[A-Za-z]+", m.group(1)):
        if w.lower() in _SKIP:
            continue
        toks = content_tokens(w)
        return toks[0] if toks else None
    return None


def topic_mismatch(question: str, draft, citations, index):
    """Keyword overlap can pass on the wrong topic: a generic word like 'invest' matches while the thing the question
    asks for ('sectors') does not. Any of these sends the answer to a human:
      1. the question asks for a duration, frequency or number and the answer contains none;
      2. a which/what question's focus word is not in the cited text or its heading;
      3. a library answer was reused on a loose match (similarity below lib_sim_high) rather than a close one."""
    if getattr(index.cfg, "topic_check", "on") == "off":
        return None
    answer = draft.answer
    for pat, kind, need in ANSWER_TYPES:
        if re.search(pat, question, re.I) and not re.search(need, answer, re.I):
            return f"off_topic: the question asks for {kind} and the answer gives none"
    focus = focus_word(question)
    if focus:
        cited = []
        for c in citations:
            cited += content_tokens(c["quote"]) + content_tokens(c.get("section", ""))
            if c["source_type"] == "library":
                cited += content_tokens(index.lib_by_id[c["source_id"]]["canonical_question"])
        if not covered([focus], cited):
            return f"off_topic: the question asks about '{focus}' and the cited text does not mention it"
    if draft.method == "library" and draft.lib_sim < index.cfg.lib_sim_high:
        return f"loose_match: library answer reused at similarity {draft.lib_sim:.2f}; confirm it answers this question"
    return None
