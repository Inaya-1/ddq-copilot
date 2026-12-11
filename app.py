"""Reviewer UI. Run: streamlit run app.py   (everything here is mock data; no network needed)."""
import html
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
SAMPLE = MOCK_DIR / "ddq_northgate.xlsx"

STYLE = """
<style>
:root { --bg:#f5f5f7; --surface:#ffffff; --surface-2:#fafafc; --text:#1d1d1f; --text-2:#6e6e73; --line:rgba(0,0,0,.08); --accent:#0062ce; --fill:#0071e3;
  --green:#1a7a33; --orange:#9a5200; --red:#c4001a; --green-bg:rgba(52,199,89,.14); --orange-bg:rgba(255,159,10,.16); --red-bg:rgba(255,59,48,.12);
  --shadow:0 1px 2px rgba(0,0,0,.04),0 8px 24px rgba(0,0,0,.06); --ease:cubic-bezier(.32,.72,0,1);
  --font:-apple-system,BlinkMacSystemFont,"SF Pro Text","Segoe UI",system-ui,sans-serif; }
@media (prefers-color-scheme: dark) { :root { --bg:#000; --surface:#1c1c1e; --surface-2:#232326; --text:#f5f5f7; --text-2:#a1a1a6; --line:rgba(255,255,255,.12);
  --accent:#3f9eff; --fill:#0a6fd0; --green:#30d158; --orange:#ff9f0a; --red:#ff6961; --shadow:0 8px 24px rgba(0,0,0,.5); } }
@media (prefers-contrast: more) { :root { --line: currentColor; } }

.stApp { background: var(--bg); color: var(--text); }
.stApp, .stApp *:not([data-testid="stIconMaterial"]):not(.material-icons):not([class*="material"]) { font-family: var(--font); }
[data-testid="stHeader"] { background: transparent; }
.block-container { max-width: 78rem; padding: 2rem 1.5rem 4rem; }
h1, h2, h3 { letter-spacing: -.02em; font-family: var(--font); }

/* Header */
.hero { display:flex; align-items:baseline; gap:.75rem; flex-wrap:wrap; margin-bottom:.25rem; }
.hero h1 { font-size:2.25rem; font-weight:700; margin:0; padding:0; line-height:1.1; }
.tag { font-size:.75rem; font-weight:600; color:var(--text-2); background:var(--surface); border-radius:999px; padding:.2rem .6rem; box-shadow:inset 0 0 0 .5px var(--line); }
.sub { color:var(--text-2); font-size:.9375rem; margin:.25rem 0 1.5rem; }

/* Cards */
.card { background:var(--surface); border-radius:1.125rem; box-shadow:var(--shadow); padding:1.25rem 1.5rem; }
.empty { text-align:left; padding:2rem; }
.empty h2 { font-size:1.5rem; margin:0 0 .5rem; }
.empty p { color:var(--text-2); margin:0 0 .25rem; max-width:40rem; }
.tile { background:var(--surface); border-radius:1rem; box-shadow:var(--shadow); padding:.875rem 1rem; min-height:5.75rem; }
.tile .k { margin-bottom:.125rem; }
.tile .v { font-size:1.75rem; font-weight:600; letter-spacing:-.02em; line-height:1.25; font-variant-numeric:tabular-nums; }
.tile .s { font-size:.6875rem; font-weight:600; }
[data-testid="stMetric"] { background:var(--surface); border-radius:1rem; box-shadow:var(--shadow); padding:.875rem 1rem; min-height:5.75rem; }
[data-testid="stMetricLabel"] p { font-size:.75rem; color:var(--text-2); font-weight:500; }
[data-testid="stMetricValue"] { font-size:1.75rem; font-weight:600; letter-spacing:-.02em; font-variant-numeric:tabular-nums; }

/* Status chips: always a word, never colour alone */
.chip { display:inline-block; font-size:.75rem; font-weight:600; padding:.2rem .65rem; border-radius:999px; white-space:nowrap; }
.chip.ready { background:var(--green-bg); color:var(--green); } .chip.needs_review { background:var(--orange-bg); color:var(--orange); }
.chip.cant_answer { background:var(--red-bg); color:var(--red); } .chip.neutral { background:var(--surface-2); color:var(--text-2); box-shadow:inset 0 0 0 .5px var(--line); }

/* Buttons: 44px targets, press feedback on pointer-down, one prominent action */
.stButton > button, .stDownloadButton > button { min-height:2.75rem; border-radius:999px; font-weight:500; padding:.4rem 1.25rem; border:0; transition:transform .1s ease-out, background .15s; }
.stButton > button:active, .stDownloadButton > button:active { transform:scale(.97); }
.stButton > button[kind="primary"] { background:var(--fill); color:#fff; }
.stButton > button[kind="secondary"], .stDownloadButton > button { background:var(--surface); color:var(--accent); box-shadow:inset 0 0 0 .5px var(--line); }
.stButton > button:focus-visible, .stDownloadButton > button:focus-visible, textarea:focus-visible { outline:2px solid var(--accent) !important; outline-offset:2px; }
.stButton > button:disabled { opacity:.45; }

/* Filter: segmented control */
.st-key-flt [role="radiogroup"] { background:rgba(120,120,128,.16); border-radius:999px; padding:.1875rem; display:inline-flex; gap:0; flex-wrap:wrap; }
.st-key-flt label { margin:0; padding:.375rem 1rem; min-height:2.25rem; border-radius:999px; display:flex; align-items:center; cursor:pointer; transition:background .2s var(--ease); }
.st-key-flt label > div:first-child { display:none; }
.st-key-flt label:has(input:checked) { background:var(--surface); box-shadow:0 1px 3px rgba(0,0,0,.15); font-weight:600; }
.st-key-flt label p { font-size:.875rem; }

/* Question list: master list, selected row filled */
.st-key-qlist [role="radiogroup"] { gap:.125rem; }
.st-key-qlist label { margin:0; padding:.625rem .75rem; min-height:2.75rem; border-radius:.75rem; width:100%; cursor:pointer; transition:background .15s, transform .1s ease-out; align-items:center; }
.st-key-qlist label:hover { background:rgba(0,113,227,.10); }
.st-key-qlist label:active { transform:scale(.98); }
.st-key-qlist label > div:first-child { display:none; }
.st-key-qlist label:has(input:checked) { background:var(--fill); }
.st-key-qlist label:has(input:checked), .st-key-qlist label:has(input:checked) * { color:#fff !important; }
.st-key-qlist label { color:var(--text); font-size:.875rem; line-height:1.35; }

/* Detail */
.qtitle { font-size:1.25rem; font-weight:600; letter-spacing:-.015em; line-height:1.3; margin:.75rem 0 .25rem; }
.meta { font-size:.8125rem; color:var(--text-2); }
.reason { font-size:.9375rem; color:var(--text-2); margin:.5rem 0 0; }
.flag { background:var(--orange-bg); border-radius:.75rem; padding:.5rem .75rem; margin:.375rem 0; font-size:.875rem; }
.src { background:var(--surface-2); border-radius:.875rem; padding:.75rem 1rem; margin:.5rem 0; font-size:.875rem; box-shadow:inset 0 0 0 .5px var(--line); }
.src .h { display:flex; justify-content:space-between; gap:.5rem; flex-wrap:wrap; font-size:.75rem; color:var(--text-2); margin-bottom:.375rem; }
.src q { quotes:none; display:block; color:var(--text); }
.h3 { font-size:.8125rem; font-weight:600; color:var(--text-2); margin:1.25rem 0 .25rem; letter-spacing:.01em; }
textarea { border-radius:.875rem !important; font-size:.9375rem !important; }
[data-testid="stAlert"] { border-radius:.875rem; }
[data-testid="stExpander"] { border-radius:1rem; background:var(--surface); box-shadow:var(--shadow); border:0; }
[data-testid="stSidebar"] { background:var(--surface-2); }
@keyframes rise { from { opacity:0; transform:translateY(6px); } }
.rise { animation:rise .3s var(--ease) both; }
@media (max-width: 640px) { .hero h1 { font-size:1.75rem; } .block-container { padding:3rem .75rem 3rem; }
  .st-key-tiles [data-testid="stHorizontalBlock"] { flex-wrap:wrap; row-gap:.75rem; }
  .st-key-tiles [data-testid="stColumn"] { min-width:calc(50% - .5rem) !important; flex:1 1 calc(50% - .5rem) !important; }
  .st-key-flt label { padding:.375rem .625rem; } .st-key-flt label p { font-size:.8125rem; } }
@media (prefers-reduced-motion: reduce) { *, *::before, *::after { transition-duration:.01ms !important; animation-duration:.01ms !important; } }
</style>
"""


def chip(status):
    return f'<span class="chip {status}">{LABEL[status]}</span>'


def short(t, n=64):
    return t if len(t) <= n else t[: n - 1].rsplit(" ", 1)[0].rstrip(",;:") + "\u2026"


def esc(t):
    return html.escape(str(t), quote=False)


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


st.markdown(STYLE, unsafe_allow_html=True)
st.markdown('<div class="hero"><h1>DDQ Copilot</h1><span class="tag">Mock project</span></div>'
            '<p class="sub">Drafts answers to an investor questionnaire from the fund\'s own approved material. Fictional fund (Harbourline Capital Fund IV), no real firm or investor data.</p>',
            unsafe_allow_html=True)


def run_draft():
    up = st.session_state.get("upload")
    src = up.getvalue() if up else SAMPLE.read_bytes()
    st.session_state["src"] = src
    st.session_state["questions"] = parse_ddq(src)
    st.session_state["results"] = None
    draft_all()


with st.sidebar:
    st.markdown("### Settings")
    st.text_input("Investor (LP) asking", "Northgate Pension Scheme", key="lp")
    st.text_input("Reviewer", "IR associate", key="reviewer")
    st.file_uploader("LP questionnaire (.xlsx)", type="xlsx", key="upload")
    st.caption("No file? The mock Northgate questionnaire is used.")
    if st.session_state.get("results") and st.button("Re-draft pending questions", key="redraft"):
        draft_all()
        st.session_state["msg"] = "Re-drafted. Approved answers are now in the library and get reused."

if st.query_params.get("draft") == "1" and not st.session_state.get("results"):   # deep link: open already drafted (used for the README screenshot)
    run_draft()
results = st.session_state.get("results")
if not results:
    st.markdown('<div class="card empty rise"><h2>Draft a questionnaire in one step</h2>'
                '<p>Every answer comes with its sources and a status: <b>Ready</b>, <b>Needs review</b> or <b>Can\'t answer</b>. '
                'You accept, edit or reject each one, and only approved answers reach the file you send.</p>'
                '<p>Uses the mock Northgate questionnaire unless you upload one in Settings (left).</p></div>', unsafe_allow_html=True)
    st.write("")
    if st.button("Draft answers", key="run", type="primary"):
        run_draft()
        st.rerun()
    st.stop()

counts = {s: sum(1 for r in results if r["status"] == s) for s in LABEL}
approved = sum(1 for r in results if r["review_state"] in ("accepted", "edited"))
with st.container(key="tiles"):
    c = st.columns(5)
    c[0].metric("Questions", len(results))
    for col, s in zip(c[1:4], LABEL):
        col.markdown(f'<div class="tile"><div class="k">{chip(s)}</div><div class="v">{counts[s]}</div></div>', unsafe_allow_html=True)
    c[4].metric("Approved by a reviewer", approved)
if st.session_state.get("msg"):
    st.success(st.session_state.pop("msg"))

st.write("")
flt = st.radio("Show", ["All", "Needs review", "Can't answer", "Ready"], horizontal=True, key="flt", label_visibility="collapsed")
want = {"All": None, "Needs review": "needs_review", "Can't answer": "cant_answer", "Ready": "ready"}[flt]
idxs = [i for i, r in enumerate(results) if want is None or r["status"] == want]
if not idxs:
    st.write("Nothing in this view.")
    st.stop()

left, right = st.columns([2, 3], gap="large")
with left:
    st.markdown(f'<div class="h3">{len(idxs)} question{"s" if len(idxs) != 1 else ""}</div>', unsafe_allow_html=True)
    with st.container(height=640, border=False, key="qlist"):
        sel = st.radio(
            "Question", idxs, key="sel", label_visibility="collapsed",
            format_func=lambda i: f"{results[i]['number']}. {short(results[i]['question'])}"
            + f"  ·  {LABEL[results[i]['status']]}" + ("  ·  Approved" if results[i]["review_state"] in ("accepted", "edited") else ""),
        )
r = results[sel]
with right:
    st.markdown(
        f'<div class="card rise"><div>{chip(r["status"])}'
        + ('&nbsp;<span class="chip neutral">Approved</span>' if r["review_state"] in ("accepted", "edited") else "")
        + f'</div><div class="qtitle">{esc(r["question"])}</div><div class="meta">Question {r["number"]} · {esc(r["section"])}</div>'
        f'<p class="reason">{esc(r["status_reason"])}</p></div>', unsafe_allow_html=True)
    st.write("")
    text = st.text_area("Answer (edit freely)", value=r["final_answer"] or r["answer"], height=140, key=f"txt_{sel}_{r['review_state']}")
    if r["flags"]:
        st.markdown('<div class="h3">Needs a human look</div>' + "".join(f'<div class="flag">{esc(f)}</div>' for f in r["flags"]), unsafe_allow_html=True)
    if r["citations"]:
        cards = ""
        for ci in r["citations"]:
            ok = ci["verified"]
            cards += (f'<div class="src"><div class="h"><span>{esc(ci["source_id"])} · {esc(ci["section"])}</span>'
                      f'<span class="chip {"ready" if ok else "cant_answer"}">{"Verbatim in source" if ok else "Not found in source"}</span></div>'
                      f'<q>{esc(ci["quote"])}</q></div>')
        st.markdown('<div class="h3">Sources</div>' + cards, unsafe_allow_html=True)
    elif r["status"] == "cant_answer":
        st.markdown('<div class="src">No approved source supports an answer. Write one above, or route to the topic owner.</div>', unsafe_allow_html=True)
    st.write("")
    b = st.columns(3)
    done = None
    _, cfg, lib = reindex()
    if b[0].button("Accept draft", key="accept", type="primary", disabled=not r["answer"], use_container_width=True):
        done = ("accept", "")
    if b[1].button("Save my edit", key="save_edit", use_container_width=True):
        done = ("edit", text)
    if b[2].button("Reject", key="reject", use_container_width=True):
        done = ("reject", "")
    if done:
        try:
            apply_review(r, done[0], st.session_state["reviewer"], lib, cfg, edited_text=done[1])
            st.session_state["msg"] = f"Q{r['number']}: {done[0]} recorded." + (" Added to the answer library." if done[0] != "reject" else "")
            st.rerun()
        except ValueError as e:
            st.error(str(e))

st.write("")
gaps = [x for x in results if x["status"] == "cant_answer" and x["review_state"] == "pending"]
with st.expander(f"Gap report: {len(gaps)} unanswered questions to route to topic owners"):
    for x in gaps:
        st.markdown(f"- Q{x['number']} ({x['section']}): {x['question']}")

buf = BytesIO()
n = export_ddq(st.session_state["src"], st.session_state["questions"], results, buf)
st.download_button(f"Download completed XLSX ({n} approved answers)", data=buf.getvalue(), file_name="ddq_completed.xlsx",
                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key="download", disabled=n == 0)
st.caption("Only reviewer-approved answers are written into the file. Drafts are never exported.")
