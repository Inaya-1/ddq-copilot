"""Glue: build an index, answer each question, return plain dicts the UI and the eval both use."""
from dataclasses import asdict

from .corpus import load_docs
from .draft import ExtractiveDrafter
from .library import load_library
from .status import classify
from .verify import verify_citations


def build_index(docs_dir, library_path, lp, cfg):
    from .retrieve import Index
    return Index(load_docs(docs_dir), load_library(library_path), lp, cfg.today, cfg)


def answer_question(question: str, index, drafter=None) -> dict:
    drafter = drafter or ExtractiveDrafter()
    draft = drafter.draft(question, index)
    citations = verify_citations(draft, index)
    status, reason, flags = classify(question, draft, citations, index)
    shown = citations if status != "cant_answer" else []
    return dict(
        question=question,
        answer=draft.answer if status != "cant_answer" else "",
        status=status, status_reason=reason, flags=flags, citations=shown,
        used_library_id=draft.used_library_id, method=draft.method,
        signals=dict(support=round(draft.support, 3), lib_sim=round(draft.lib_sim, 3), top_chunk_score=round(draft.top_chunk_score, 3)),
        retrieved_sources=sorted({c["source_id"] for c in citations}),
    )


def run_ddq(questions, index, drafter=None) -> list:
    """questions: list of dicts with number, section, question."""
    out = []
    for q in questions:
        r = answer_question(q["question"], index, drafter)
        r.update(number=q.get("number"), section=q.get("section", ""), review_state="pending", final_answer=r["answer"])
        out.append(r)
    return out
