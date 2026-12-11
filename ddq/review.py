"""Reviewer actions and the feedback loop. Only human-approved text ever enters the library."""
import json
from datetime import datetime, timezone
from pathlib import Path

from .library import add_version, load_library, save_library


def _log(path: Path, record: dict):
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def apply_review(result: dict, action: str, reviewer: str, library_path, cfg, edited_text: str = ""):
    """action: accept | edit | reject. Mutates result; returns the new library entry for accept/edit, else None."""
    state_dir = Path(library_path).parent
    when = datetime.now(timezone.utc).isoformat(timespec="seconds")
    base = dict(at=when, reviewer=reviewer, number=result.get("number"), question=result["question"],
                action=action, drafted=result["answer"], status=result["status"], flags=result["flags"])
    if action == "reject":
        result["review_state"], result["final_answer"] = "rejected", ""
        _log(state_dir / "review_log.jsonl", base)
        _log(state_dir / "eval_candidates.jsonl", dict(base, note="rejected draft: candidate eval case"))
        return None
    if action not in ("accept", "edit"):
        raise ValueError(f"unknown action {action}")
    text = (edited_text if action == "edit" else result["answer"]).strip()
    if not text:
        raise ValueError("cannot approve an empty answer")
    entries = load_library(library_path)
    new = add_version(entries, result["question"], text, reviewer, cfg.today, cfg.library_valid_days,
                      replaces_id=result.get("used_library_id") or None, topic="reviewed")
    save_library(library_path, entries)
    result["review_state"] = "accepted" if action == "accept" else "edited"
    result["final_answer"] = text
    _log(state_dir / "review_log.jsonl", dict(base, final=text, library_id=new["id"]))
    if action == "edit":
        _log(state_dir / "eval_candidates.jsonl", dict(base, final=text, note="edited draft: candidate eval case"))
    return new
