"""Drafters. The default is extractive: it only ever reuses sentences from approved sources, so every quote is
verbatim by construction. An Ollama adapter lets a local open-weight model write the answer instead; its output goes
through exactly the same verification and status rules."""
import json
import os
from dataclasses import dataclass, field

from .textutil import content_tokens, covered


@dataclass
class Draft:
    answer: str = ""
    citations: list = field(default_factory=list)   # dicts: source_type, source_id, section, quote
    used_library_id: str = ""
    support: float = 0.0       # share of the question's content words covered by the cited text
    lib_sim: float = 0.0
    top_chunk_score: float = 0.0
    method: str = "extractive"
    abstained: bool = False


class ExtractiveDrafter:
    name = "extractive"

    def draft(self, question: str, index) -> Draft:
        cfg = index.cfg
        qt = content_tokens(question)
        d = Draft()
        if not qt:
            d.abstained = True
            return d

        # 1) Reuse an approved library answer when the question matches one.
        sim, entry = index.search_library(question)
        d.lib_sim = sim
        if entry is not None:
            ctoks = content_tokens(entry["canonical_question"] + " " + entry["answer"])
            cov = index.coverage(qt, ctoks)
            # reverse check: the entry's own topic words (e.g. 'tax') must appear in the question, or it is a different question
            rev = covered(content_tokens(entry["canonical_question"]), qt) / max(1, len(set(content_tokens(entry["canonical_question"]))))
            if sim >= cfg.lib_sim_high or (sim >= cfg.lib_sim_low and cov >= cfg.min_support and rev >= cfg.lib_reverse_cov):
                d.answer = entry["answer"]
                d.citations = [dict(source_type="library", source_id=entry["id"], section=entry["topic"], quote=entry["answer"])]
                d.used_library_id = entry["id"]
                d.support = max(cov, sim)
                d.method = "library"
                return d

        # 2) Otherwise score sentences in the top chunks and answer from the best section.
        hits = index.search_chunks(question, cfg.top_k_chunks)
        if hits:
            d.top_chunk_score = hits[0][0]
        best = None  # (coverage, -rank, chunk, per-sentence coverage list)
        for rank, (score, chunk) in enumerate(hits):
            head = content_tokens(chunk.section)
            covs = []
            for s in chunk.sentences:
                stoks = content_tokens(s) + head
                covs.append(index.coverage(qt, stoks))
            top = max(covs)
            if best is None or (top, -rank) > (best[0], best[1]):
                best = (top, -rank, chunk, covs)
        if best is None:
            d.abstained = True
            return d
        _, _, chunk, covs = best
        order = sorted(range(len(chunk.sentences)), key=lambda i: -covs[i])[: cfg.max_sentences]
        chosen = [i for i in sorted(order) if covs[i] > 0]
        quotes = [chunk.sentences[i] for i in chosen]
        d.answer = " ".join(quotes)
        d.citations = [dict(source_type="doc", source_id=chunk.doc_id, section=chunk.section, quote=q) for q in quotes]
        union = content_tokens(d.answer) + content_tokens(chunk.section)
        d.support = index.coverage(qt, union)
        return d


SYSTEM_PROMPT = (
    "You answer investor due diligence questions for a private equity firm using ONLY the numbered sources. "
    "Reply with JSON: {\"abstain\": bool, \"answer\": str, \"citations\": [{\"source\": \"S1\", \"quote\": \"exact words copied from that source\"}]}. "
    "Every claim in the answer must be supported by a quote copied word for word. If the sources do not answer the question, set abstain to true."
)


def parse_llm_json(text: str) -> dict:
    """Pull the first JSON object out of a model reply."""
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        return {"abstain": True, "answer": "", "citations": []}
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return {"abstain": True, "answer": "", "citations": []}


class OllamaDrafter:
    """Local open-weight model through Ollama. Needs `ollama serve` and a pulled model. Not exercised by the
    offline mock eval; the parsing and the verification it feeds are unit tested."""
    name = "ollama"

    def __init__(self, model=None, host=None):
        self.model = model or os.environ.get("DDQ_MODEL", "llama3.1:8b")
        self.host = host or os.environ.get("OLLAMA_HOST", "http://localhost:11434")

    def draft(self, question: str, index) -> Draft:
        import requests
        extractive = ExtractiveDrafter().draft(question, index)  # reuse its retrieval signals
        hits = index.search_chunks(question, index.cfg.top_k_chunks)
        sources = {f"S{i + 1}": c for i, (_, c) in enumerate(hits)}
        prompt = "\n\n".join(f"[{k}] ({c.doc_id} / {c.section}) {c.text}" for k, c in sources.items())
        r = requests.post(
            f"{self.host}/api/chat",
            json={"model": self.model, "stream": False, "format": "json",
                  "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                               {"role": "user", "content": f"Sources:\n{prompt}\n\nQuestion: {question}"}]},
            timeout=120,
        )
        r.raise_for_status()
        return self.from_reply(r.json()["message"]["content"], sources, extractive)

    @staticmethod
    def from_reply(text: str, sources: dict, signals: Draft) -> Draft:
        data = parse_llm_json(text)
        d = Draft(method="ollama", lib_sim=signals.lib_sim, top_chunk_score=signals.top_chunk_score, support=signals.support)
        if data.get("abstain") or not data.get("answer"):
            d.abstained = True
            return d
        d.answer = data["answer"]
        for c in data.get("citations", []):
            chunk = sources.get(c.get("source"))
            if chunk is not None:
                d.citations.append(dict(source_type="doc", source_id=chunk.doc_id, section=chunk.section, quote=c.get("quote", "")))
        return d
