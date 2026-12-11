"""The approved answer library: versioned, never overwritten. A new version supersedes the old one."""
import json
import shutil
from datetime import date, timedelta
from pathlib import Path

from .config import MOCK_DIR


def load_library(path) -> list:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save_library(path, entries) -> None:
    Path(path).write_text(json.dumps(entries, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def ensure_state(state_dir) -> Path:
    """Runtime library lives in a state folder so the shipped mock data is never mutated."""
    state_dir = Path(state_dir)
    state_dir.mkdir(parents=True, exist_ok=True)
    lib = state_dir / "library.json"
    if not lib.exists():
        shutil.copy(MOCK_DIR / "library.json", lib)
    return lib


def add_version(entries, question, answer, reviewer, today: date, valid_days=365, replaces_id=None, topic="reviewed"):
    """Append an approved answer. If it replaces an entry, mark that entry superseded. Returns the new entry."""
    n = max(int(e["id"][1:]) for e in entries) + 1 if entries else 1
    new = dict(
        id=f"L{n:03d}", topic=topic, canonical_question=question, answer=answer,
        approved_by=reviewer, approved_at=today.isoformat(),
        valid_until=(today + timedelta(days=valid_days)).isoformat(),
    )
    if replaces_id:
        new["supersedes_id"] = replaces_id
        for e in entries:
            if e["id"] == replaces_id:
                e["superseded_by"] = new["id"]
    entries.append(new)
    return new
