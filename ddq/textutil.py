"""Small text helpers: tokenising, light stemming, sentence splitting and fuzzy word matching."""
import re

STOP = set("""
a an the of to in on for and or by with at as from that this these those it its any each all there their they
is are was were be been being do does did can could should would will may might has have had
what which who whom whose how when where why
describe provide list please explain give state detail details
firm fund funds harbourline iv
current currently total often frequently out among during after before also
apply applies applied
""".split())

PHRASES = [("assets under management", "aum")]
SYNONYMS = {"auditor": "audit", "audited": "audit", "audits": "audit", "auditors": "audit"}


def stem(w: str) -> str:
    w = SYNONYMS.get(w, w)
    for suf, rep in (("ies", "y"), ("sses", "ss"), ("ions", ""), ("ion", ""), ("ing", ""), ("ed", ""), ("es", ""), ("s", "")):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            if suf == "s" and w.endswith("ss"):
                continue
            return w[: len(w) - len(suf)] + rep
    return w


def tokens(text: str):
    text = text.lower()
    for a, b in PHRASES:
        text = text.replace(a, b)
    return re.findall(r"[a-z0-9]+", text)


def content_tokens(text: str):
    """Stemmed non-stopword tokens. Single digits are kept because they carry meaning (Scope 3)."""
    return [stem(t) for t in tokens(text) if t not in STOP and (len(t) > 1 or t.isdigit())]


def fuzzy_eq(a: str, b: str) -> bool:
    if a == b:
        return True
    if min(len(a), len(b)) >= 4 and (a.startswith(b) or b.startswith(a)):
        return True
    n = 0
    for x, y in zip(a, b):
        if x != y:
            break
        n += 1
    return n >= 5


def covered(qtokens, stokens) -> int:
    """How many distinct question tokens appear (fuzzily) in the source tokens."""
    sset = set(stokens)
    return sum(1 for q in set(qtokens) if q in sset or any(fuzzy_eq(q, s) for s in sset))


_SENT = re.compile(r"(?<=[.!?])\s+(?=[A-Z£\"'])")


def split_sentences(text: str):
    text = re.sub(r"\s+", " ", text.strip())
    return [s.strip() for s in _SENT.split(text) if s.strip()]


def norm_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()
