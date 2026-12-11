"""Reviewer UI. Run: streamlit run app.py   (everything here is mock data; no network needed)."""
import os
from io import BytesIO
from pathlib import Path

import streamlit as st

from ddq.config import MOCK_DIR, ROOT, Config
from ddq.library import ensure_state
from ddq.pipeline import build_index, run_ddq
from ddq.review import apply_review
from ddq.xlsx_io import export_ddq, parse_ddq

st.set_page_config(page_title="DDQ Copilot (mock)", layout="wide")
STATE = Path(os.environ.get("DDQ_STATE_DIR", ROOT / ".ddq_state"))
LABEL = {"ready": "Ready", "needs_review": "Needs review", "cant_answer": "Can't answer"}
ICON = {"ready": "🟢", "needs_review": "🟠", "cant_answer": "🔴"}
SAMPLE = MOCK_DIR / "ddq_northgate.xlsx"


def reindex():
    cfg = Config()
    lib = ensure_state(STATE)
    return build_index(MOCK_DIR / "docs", lib, st.session_state["lp"], cfg), cfg, lib


def draft_all():
    index, cfg, _ = reindex()
    new = run_ddq(st.session_state["questions"], index)
    old = st.session_state.get("results")
    if old:  # keep anything a human already decided
        new = [o if o["review_state"] != "pending" else n for o, n in zip(old, new)]
    st.session_state["results"] = new


st.title("DDQ Copilot")
st.caption("MOCK PROJECT · fictional fund (Harbourline Capital Fund IV) · no real firm or investor data")

with st.sidebar:
    st.text_input("Investor (LP) asking", "Northgate Pension Scheme", key="lp")
    st.text_input("Reviewer", "IR associate", key="reviewer")
    up = st.file_uploader("LP questionnaire (.xlsx)", type="xlsx")
    st.caption("No file? The mock Northgate questionnaire is used.")
    if st.button("Draft answers", key="run", type="primary"):
        src = up.getvalue() if up else SAMPLE.read_bytes()
        st.session_state["src"] = src
        st.session_state["questions"] = parse_ddq(src)
        st.session_state["results"] = None
        draft_all()
    if st.session_state.get("results") and st.button("Re-draft pending questions", key="redraft"):
        draft_all()
        st.session_state["msg"] = "Re-drafted. Approved answers are now in the library and get reused."

results = st.session_state.get("results")
if not results:
    st.info("Press **Draft answers** in the sidebar to draft the whole questionnaire.")
    st.stop()

counts = {s: sum(1 for r in results if r["status"] == s) for s in LABEL}
approved = sum(1 for r in results if r["review_state"] in ("accepted", "edited"))
c = st.columns(5)
c[0].metric("Questions", len(results))
for col, s in zip(c[1:4], LABEL):
    col.metric(f"{ICON[s]} {LABEL[s]}", counts[s])
c[4].metric("Approved by a reviewer", approved)
if st.session_state.get("msg"):
    st.success(st.session_state.pop("msg"))

flt = st.radio("Show", ["All", "Needs review", "Can't answer", "Ready"], horizontal=True, key="flt")
want = {"All": None, "Needs review": "needs_review", "Can't answer": "cant_answer", "Ready": "ready"}[flt]
idxs = [i for i, r in enumerate(results) if want is None or r["status"] == want]
if not idxs:
    st.write("Nothing in this view.")
    st.stop()

left, right = st.columns([2, 3])
with left:
    sel = st.selectbox(
        "Question", idxs, key="sel",
        format_func=lambda i: f"{ICON[results[i]['status']]} {results[i]['number']}. {results[i]['question'][:70]}"
        + ("  ✔" if results[i]["review_state"] in ("accepted", "edited") else ""),
    )
r = results[sel]
with right:
    st.subheader(f"{ICON[r['status']]} {LABEL[r['status']]}")
    st.caption(r["status_reason"])
    st.markdown(f"**Q{r['number']} · {r['section']}** — {r['question']}")
    text = st.text_area("Answer (edit freely)", value=r["final_answer"] or r["answer"], height=140, key=f"txt_{sel}_{r['review_state']}")
    if r["flags"]:
        st.markdown("**Flags**\n" + "\n".join(f"- {f}" for f in r["flags"]))
    if r["citations"]:
        st.markdown("**Sources**")
        for ci in r["citations"]:
            tick = "✅ verbatim in source" if ci["verified"] else "❌ NOT found in source"
            st.markdown(f"- `{ci['source_id']}` · {ci['section']} · {tick}\n  > {ci['quote']}")
    elif r["status"] == "cant_answer":
        st.markdown("No approved source supports an answer. Write one below, or route to the topic owner.")
    b = st.columns(3)
    done = None
    _, cfg, lib = reindex()
    if b[0].button("Accept draft", key="accept", disabled=not r["answer"]):
        done = ("accept", "")
    if b[1].button("Save my edit", key="save_edit"):
        done = ("edit", text)
    if b[2].button("Reject", key="reject"):
        done = ("reject", "")
    if done:
        try:
            apply_review(r, done[0], st.session_state["reviewer"], lib, cfg, edited_text=done[1])
            st.session_state["msg"] = f"Q{r['number']}: {done[0]} recorded." + (" Added to the answer library." if done[0] != "reject" else "")
            st.rerun()
        except ValueError as e:
            st.error(str(e))

st.divider()
gaps = [x for x in results if x["status"] == "cant_answer" and x["review_state"] == "pending"]
with st.expander(f"Gap report: {len(gaps)} unanswered questions to route to topic owners"):
    for x in gaps:
        st.markdown(f"- Q{x['number']} ({x['section']}): {x['question']}")

buf = BytesIO()
n = export_ddq(st.session_state["src"], st.session_state["questions"], results, buf)
st.download_button(f"Download completed XLSX ({n} approved answers)", data=buf.getvalue(), file_name="ddq_completed.xlsx",
                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key="download", disabled=n == 0)
st.caption("Only reviewer-approved answers are written into the file. Drafts are never exported.")
