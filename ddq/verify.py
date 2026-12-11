"""Deterministic checks that do not depend on a model."""
import re

from .textutil import norm_ws


def verify_citations(draft, index):
    """Mark each citation verified only if its quote appears verbatim in the cited source. Returns the list."""
    out = []
    for c in draft.citations:
        src = index.source_text(c["source_type"], c["source_id"])
        quote = norm_ws(c.get("quote", ""))
        out.append({**c, "verified": bool(quote) and quote in src})
    return out


_NUM = re.compile(r"\d[\d,.]*\d|\d")


def unsupported_numbers(answer: str, citations) -> list:
    """Numbers in the answer that no verified quote contains (catches a model inventing a figure)."""
    quoted = " ".join(c["quote"] for c in citations if c.get("verified"))
    have = {n.rstrip(".,") for n in _NUM.findall(quoted)}
    return [n for n in {m.rstrip(".,") for m in _NUM.findall(answer)} if n not in have]
