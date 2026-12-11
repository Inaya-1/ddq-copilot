"""Index over visible chunks and approved library answers. TF-IDF stands in for embeddings so everything runs offline for free."""
import re

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from .textutil import content_tokens, norm_ws


class Index:
    def __init__(self, docs, library, lp: str, today, cfg):
        self.cfg, self.today, self.lp = cfg, today, lp
        # Access control: restricted documents are only visible to the investor they name.
        visible = [d for d in docs if d.access == "all" or d.access == f"restricted:{lp}"]
        superseded = {d.supersedes for d in visible if d.supersedes}
        self.docs = {d.doc_id: d for d in visible if d.doc_id not in superseded}
        self.chunks = [c for d in self.docs.values() for c in d.chunks]
        self.library = [e for e in library if not e.get("superseded_by")]
        self.lib_by_id = {e["id"]: e for e in library}

        self.vec = TfidfVectorizer(analyzer=content_tokens, sublinear_tf=True)
        chunk_texts = [f"{c.section}. {c.text}" for c in self.chunks]
        lib_texts = [e["canonical_question"] for e in self.library]
        self.vec.fit(chunk_texts + lib_texts + [e["answer"] for e in self.library])
        self._idf = dict(zip(self.vec.get_feature_names_out(), self.vec.idf_))
        self._max_idf = float(max(self.vec.idf_))
        self.chunk_m = self.vec.transform(chunk_texts)
        self.lib_m = self.vec.transform(lib_texts) if lib_texts else None

    def weight(self, token: str) -> float:
        # Words the corpus has never used are the most informative misses (e.g. 'cryptocurrency'), so they weigh the most.
        return self._idf.get(token, self._max_idf)

    def coverage(self, qtokens, stokens) -> float:
        """IDF-weighted share of the question's content words found (fuzzily) in the source tokens."""
        from .textutil import covered, fuzzy_eq
        q = set(qtokens)
        if not self.cfg.weighted_coverage:
            return covered(q, stokens) / len(q) if q else 0.0
        total = sum(self.weight(t) for t in q)
        if total == 0:
            return 0.0
        sset = set(stokens)
        got = sum(self.weight(t) for t in q if t in sset or any(fuzzy_eq(t, x) for x in sset))
        return got / total

    def search_chunks(self, question: str, k: int):
        sims = (self.chunk_m @ self.vec.transform([question]).T).toarray().ravel()
        order = np.argsort(-sims)[:k]
        return [(float(sims[i]), self.chunks[i]) for i in order if sims[i] > 0]

    def search_library(self, question: str):
        if self.lib_m is None or not self.library:
            return 0.0, None
        sims = (self.lib_m @ self.vec.transform([question]).T).toarray().ravel()
        i = int(np.argmax(sims))
        return float(sims[i]), self.library[i]

    def source_text(self, source_type: str, source_id: str) -> str:
        if source_type == "library":
            e = self.lib_by_id.get(source_id)
            return norm_ws(e["answer"]) if e else ""
        d = self.docs.get(source_id)
        return norm_ws(d.body) if d else ""

    def fact_values(self, pattern: str):
        """(doc_id, value) for every current visible document that states the fact."""
        out = []
        for d in self.docs.values():
            for m in re.finditer(pattern, d.body):
                out.append((d.doc_id, m.group(1)))
        return out
