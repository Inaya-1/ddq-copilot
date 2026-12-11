"""Load fund documents (markdown with a small metadata header) and split them into section chunks."""
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from .textutil import norm_ws, split_sentences


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    section: str
    sentences: list
    text: str = ""

    def __post_init__(self):
        self.text = " ".join(self.sentences)


@dataclass
class Doc:
    doc_id: str
    title: str
    as_of: date
    valid_until: date
    access: str
    supersedes: str
    body: str
    chunks: list = field(default_factory=list)


def _parse(path: Path) -> Doc:
    raw = path.read_text(encoding="utf-8")
    _, header, body = raw.split("---", 2)
    meta = {}
    for line in header.strip().splitlines():
        k, _, v = line.partition(":")
        meta[k.strip()] = v.strip()
    doc = Doc(
        doc_id=meta["doc_id"], title=meta["title"],
        as_of=date.fromisoformat(meta["as_of"]), valid_until=date.fromisoformat(meta["valid_until"]),
        access=meta.get("access", "all"), supersedes=meta.get("supersedes", ""), body=body.strip(),
    )
    section, buf, n = "Overview", [], 0

    def flush():
        nonlocal buf, n
        text = norm_ws(" ".join(buf))
        if text:
            n += 1
            doc.chunks.append(Chunk(f"{doc.doc_id}#{n}", doc.doc_id, section, split_sentences(text)))
        buf = []

    for line in doc.body.splitlines():
        if line.startswith("## "):
            flush()
            section = line[3:].strip()
        elif line.startswith("FICTIONAL DOCUMENT"):
            continue
        else:
            buf.append(line)
    flush()
    return doc


def load_docs(docs_dir) -> list:
    return [_parse(p) for p in sorted(Path(docs_dir).glob("*.md"))]
