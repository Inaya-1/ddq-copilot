"""Thresholds, rules and fact patterns. Thresholds were tuned on the dev split of the golden set only."""
from dataclasses import dataclass
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MOCK_DIR = ROOT / "data" / "mock"


@dataclass
class Config:
    today: date = date(2026, 12, 11)   # fixed so runs are reproducible; the app lets you change it
    top_k_chunks: int = 6              # chunks whose sentences are scored
    max_sentences: int = 3             # sentences used in a drafted answer
    lib_sim_high: float = 0.55         # library match on question similarity alone
    lib_sim_low: float = 0.20          # library match needs enough question coverage as well
    lib_reverse_cov: float = 0.0       # EXPERIMENT (off): share of a library question's own words that must appear in the new question
    weighted_coverage: bool = False    # EXPERIMENT (off): IDF-weight the coverage check; worsened held-out accuracy, see results/
    topic_check: str = "on"            # "on": off-topic answers go to review (see status.topic_mismatch); "off": the old behaviour
    min_support: float = 0.5           # share of the question's content words the cited text must cover
    library_valid_days: int = 365      # approved answers expire after this long


# Topics that always go to a human, even when the evidence is good.
SENSITIVE_PATTERNS = {
    "litigation or enforcement": r"litigation|lawsuit|regulatory\s+(?:action|investigation|fine)|investigation|enforcement",
    "key persons": r"key[\s-]+person",
    "fees and carry": r"management\s+fee|carried\s+interest|preferred\s+return|fee\s+offset|\bcarry\b",
    "incidents or breaches": r"cyber\s+incident|data\s+breach|\bbreach",
}

# Facts that must agree across current sources. A fact is checked when the question mentions a trigger word.
FACTS = {
    "firm AUM": {"triggers": ["aum"], "pattern": r"AUM was (£[\d.]+bn)"},
    "portfolio company count": {"triggers": ["portfolio"], "pattern": r"held (\d+) portfolio companies"},
}
