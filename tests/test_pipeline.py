import json
from datetime import date
from pathlib import Path

import pytest

from ddq.config import MOCK_DIR, Config
from ddq.draft import OllamaDrafter, Draft, parse_llm_json
from ddq.library import add_version, ensure_state, load_library
from ddq.pipeline import answer_question, build_index, run_ddq
from ddq.review import apply_review
from ddq.verify import unsupported_numbers, verify_citations
from ddq.xlsx_io import export_ddq, parse_ddq

LP = "Northgate Pension Scheme"
CFG = Config()


@pytest.fixture()
def lib(tmp_path):
    return ensure_state(tmp_path)


def idx(lib, lp=LP, cfg=CFG):
    return build_index(MOCK_DIR / "docs", lib, lp, cfg)


def test_ready_answer_is_cited_and_verified(lib):
    r = answer_question("Which transactions require approval from the Limited Partner Advisory Committee?", idx(lib))
    assert r["status"] == "ready"
    assert r["citations"] and all(c["verified"] for c in r["citations"])


def test_planted_conflict_goes_to_review(lib):
    r = answer_question("What is the firm's current total assets under management?", idx(lib))
    assert r["status"] == "needs_review"
    assert any(f.startswith("conflict:") and "£3.6bn" in f and "£4.3bn" in f for f in r["flags"])


def test_superseded_report_is_never_used(lib):
    i = idx(lib)
    assert "q2_2026_report" not in i.docs and "q3_2026_report" in i.docs
    r = answer_question("How many portfolio companies does the fund currently hold?", i)
    assert "12" in r["answer"] and "11 portfolio" not in r["answer"]


def test_stale_policy_goes_to_review(lib):
    r = answer_question("Who approves portfolio company valuations and how often?", idx(lib))
    assert r["status"] == "needs_review" and any(f.startswith("stale_source") for f in r["flags"])


@pytest.mark.parametrize("q", [
    "Describe the management fee charged during and after the investment period.",
    "Who are the key persons for the fund and what happens if one departs?",
])
def test_sensitive_topics_always_get_a_human(lib, q):
    r = answer_question(q, idx(lib))
    assert r["status"] == "needs_review" and any(f.startswith("sensitive_topic") for f in r["flags"])


@pytest.mark.parametrize("q", [
    "Describe the fund's custody arrangements for cryptocurrency assets.",
    "Describe the investment strategy of Harbourline Capital Fund III.",
])
def test_refuses_when_there_is_no_evidence(lib, q):
    r = answer_question(q, idx(lib))
    assert r["status"] == "cant_answer" and r["answer"] == "" and r["citations"] == []


def test_restricted_document_is_invisible_to_other_investors(lib):
    q = "Describe any side letter terms granted to other investors in the fund."
    assert "side_letter_brightwater" not in idx(lib).docs
    assert answer_question(q, idx(lib))["status"] == "cant_answer"
    assert "side_letter_brightwater" in idx(lib, lp="Brightwater Pension Fund").docs


def test_verifier_catches_a_fabricated_quote(lib):
    i = idx(lib)
    d = Draft(answer="The fund has no ESG policy.", citations=[dict(source_type="doc", source_id="esg_policy", section="x", quote="The fund has no ESG policy.")])
    assert verify_citations(d, i)[0]["verified"] is False


def test_numeric_guard_catches_an_invented_figure():
    cites = [dict(quote="Firm AUM was £4.3bn at 30 September 2026.", verified=True)]
    assert unsupported_numbers("Firm AUM was £9.9bn at 30 September 2026.", cites) == ["9.9"]
    assert unsupported_numbers("Firm AUM was £4.3bn at 30 September 2026.", cites) == []


def test_llm_adapter_parsing_and_verification(lib):
    i = idx(lib)
    hits = i.search_chunks("penetration testing", 3)
    sources = {f"S{k + 1}": c for k, (_, c) in enumerate(hits)}
    src = next(k for k, c in sources.items() if c.doc_id == "cyber_policy")
    good = json.dumps({"abstain": False, "answer": "Testing is annual.", "citations": [{"source": src, "quote": "performs annual penetration testing"}]})
    bad = "Sure! " + json.dumps({"abstain": False, "answer": "Testing is monthly.", "citations": [{"source": src, "quote": "performs monthly penetration testing"}]})
    d_good = OllamaDrafter.from_reply(good, sources, Draft(support=1.0))
    d_bad = OllamaDrafter.from_reply(bad, sources, Draft(support=1.0))
    assert verify_citations(d_good, i)[0]["verified"] is True
    assert verify_citations(d_bad, i)[0]["verified"] is False       # model paraphrased: caught
    assert parse_llm_json("no json here")["abstain"] is True


def test_feedback_loop_reuses_an_approved_answer(lib):
    q = "Who are the fund's external auditors?"
    before = answer_question(q, idx(lib))
    assert before["status"] == "needs_review"        # stale library answer
    edited = dict(before, review_state="pending", number=1)
    new = apply_review(edited, "edit", "IR lead", lib, CFG, edited_text="The fund's financial statements are audited by Whitcombe Lyle LLP.")
    entries = load_library(lib)
    old = next(e for e in entries if e["id"] == before["used_library_id"])
    assert old["superseded_by"] == new["id"] and new["supersedes_id"] == old["id"]   # versioned, not overwritten
    after = answer_question(q, idx(lib))
    assert after["status"] == "ready" and after["used_library_id"] == new["id"]


def test_edited_answer_for_unanswerable_question_is_reused(lib):
    q = "Describe the fund's custody arrangements for cryptocurrency assets."
    r = dict(answer_question(q, idx(lib)), review_state="pending", number=1)
    apply_review(r, "edit", "IR lead", lib, CFG, edited_text="The fund does not hold cryptocurrency assets.")
    assert answer_question(q, idx(lib))["status"] == "ready"


def test_reject_does_not_touch_the_library(lib):
    n = len(load_library(lib))
    r = dict(answer_question("Describe the valuation methodology for unrealised investments.", idx(lib)), review_state="pending", number=1)
    apply_review(r, "reject", "IR lead", lib, CFG)
    assert len(load_library(lib)) == n and r["review_state"] == "rejected"
    assert (lib.parent / "eval_candidates.jsonl").exists()


def test_empty_approval_is_refused(lib):
    r = dict(answer_question("Describe the fund's custody arrangements for cryptocurrency assets.", idx(lib)), review_state="pending", number=1)
    with pytest.raises(ValueError):
        apply_review(r, "accept", "IR lead", lib, CFG)


def test_xlsx_round_trip_exports_only_approved_answers(lib, tmp_path):
    src = (MOCK_DIR / "ddq_northgate.xlsx").read_bytes()
    qs = parse_ddq(src)
    assert len(qs) == 30 and qs[0]["number"] == 1
    results = run_ddq(qs, idx(lib))
    results[0] = apply_and_return(results[0], lib)
    out = tmp_path / "out.xlsx"
    assert export_ddq(src, qs, results, out) == 1
    from openpyxl import load_workbook
    ws = load_workbook(out).active
    filled = [r for r in ws.iter_rows(min_row=4) if r[3].value]
    assert len(filled) == 1 and "2009" in filled[0][3].value


def apply_and_return(r, lib):
    apply_review(r, "accept", "IR lead", lib, CFG)
    return r


def test_library_is_never_mutated_in_place(lib):
    entries = load_library(lib)
    add_version(entries, "q", "a", "x", date(2026, 12, 11), replaces_id="L001")
    assert next(e for e in entries if e["id"] == "L001")["answer"].startswith("Harbourline Capital Partners was founded")


# --- topic check (ddq/status.topic_mismatch) -----------------------------------------------------------------------

def test_wrong_topic_answer_is_not_ready(lib):
    # 'invest' matches the ESG exclusions, but nothing cited mentions sectors
    r = answer_question("Which sectors does the fund invest in?", idx(lib))
    assert r["status"] != "ready"
    assert any(f.startswith("off_topic:") for f in r["flags"])


def test_how_often_needs_a_frequency_in_the_answer():
    from ddq.status import ANSWER_TYPES
    import re
    pat, _, need = [t for t in ANSWER_TYPES if t[1] == "a frequency"][0]
    assert re.search(pat, "How often are valuations done?", re.I)
    assert re.search(need, "Valuations are performed quarterly.")
    assert not re.search(need, "Valuations follow IPEV guidelines.")


def test_loose_library_match_goes_to_review(lib):
    r = answer_question("How often do investors receive reports on the fund?", idx(lib))
    assert r["status"] != "ready"


def test_close_library_match_stays_ready(lib):
    r = answer_question("Describe the firm's history, headquarters and offices.", idx(lib))
    assert r["status"] == "ready"


def test_topic_check_can_be_switched_off(lib):
    r = answer_question("Which sectors does the fund invest in?", idx(lib, cfg=Config(topic_check="off")))
    assert r["status"] == "ready"   # the old behaviour, kept so the before/after can be reproduced
