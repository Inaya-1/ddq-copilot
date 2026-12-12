"""Evaluation harness. Run: python eval/run_eval.py [--split dev|test|all] [--show-failures]

Metrics (all rule-based, no model judge):
  false-ready rate     of answers marked ready, the share that should not have been (wrong status, missing a required fact, or an unverified citation)
  abstention recall    of questions the corpus cannot answer, the share marked cant_answer
  citation precision   of citations on non-abstained answers, the share whose quote is found verbatim in the cited source AND comes from a gold source
  source hit rate      of questions with gold sources, the share where at least one gold source was cited
  answer correctness   of ready questions, the share where the answer contains every required fact
  status accuracy      three-class accuracy, with a confusion matrix
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ddq.config import MOCK_DIR, Config  # noqa: E402
from ddq.pipeline import answer_question, build_index  # noqa: E402

LP = "Northgate Pension Scheme"   # the investor who sent the mock questionnaire
STATUSES = ["ready", "needs_review", "cant_answer"]


def gold_source_ids(g):
    return {s.split(":", 1)[1] if s.startswith("lib:") else s for s in g["gold_sources"]}


def evaluate(split="all", cfg=None, drafter=None, library_path=None):
    cfg = cfg or Config()
    if split == "holdout2":
        golden = json.loads((MOCK_DIR / "golden_holdout2.json").read_text(encoding="utf-8"))
    else:
        golden = json.loads((MOCK_DIR / "golden.json").read_text(encoding="utf-8"))
    if split not in ("all", "holdout2"):
        golden = [g for g in golden if g["split"] == split]
    index = build_index(MOCK_DIR / "docs", library_path or MOCK_DIR / "library.json", LP, cfg)
    rows = []
    for g in golden:
        r = answer_question(g["question"], index, drafter)
        cited = {c["source_id"] for c in r["citations"]}
        answered = r["status"] != "cant_answer"
        has_all_facts = all(f.lower() in r["answer"].lower() for f in g["must_include"])
        unverified = any(not c["verified"] for c in r["citations"])
        rows.append(dict(g=g, r=r, cited=cited, answered=answered, has_all_facts=has_all_facts, unverified=unverified))

    def pct(a, b):
        return None if b == 0 else a / b

    ready_pred = [x for x in rows if x["r"]["status"] == "ready"]
    false_ready = [x for x in ready_pred if x["g"]["expected_status"] != "ready" or not x["has_all_facts"] or x["unverified"]]
    unanswerable = [x for x in rows if x["g"]["expected_status"] == "cant_answer"]
    ready_gold = [x for x in rows if x["g"]["expected_status"] == "ready"]
    cites = [(c, x) for x in rows for c in x["r"]["citations"]]
    good_cites = [1 for c, x in cites if c["verified"] and (not gold_source_ids(x["g"]) or c["source_id"] in gold_source_ids(x["g"]))]
    with_gold = [x for x in rows if gold_source_ids(x["g"])]
    ok_status = [x for x in rows if x["r"]["status"] == x["g"]["expected_status"]]
    conf = Counter((x["g"]["expected_status"], x["r"]["status"]) for x in rows)

    m = dict(
        n=len(rows),
        false_ready_rate=pct(len(false_ready), len(ready_pred)), n_pred_ready=len(ready_pred), n_false_ready=len(false_ready),
        abstention_recall=pct(sum(1 for x in unanswerable if x["r"]["status"] == "cant_answer"), len(unanswerable)), n_unanswerable=len(unanswerable),
        citation_precision=pct(len(good_cites), len(cites)), n_citations=len(cites),
        retrieval_recall=pct(sum(1 for x in with_gold if gold_source_ids(x["g"]) & x["cited"]), len(with_gold)), n_with_gold=len(with_gold),
        answer_correctness=pct(sum(1 for x in ready_gold if x["r"]["status"] == "ready" and x["has_all_facts"]), len(ready_gold)), n_ready_gold=len(ready_gold),
        status_accuracy=pct(len(ok_status), len(rows)),
        confusion={f"{a}->{b}": n for (a, b), n in sorted(conf.items())},
    )
    return m, rows


def fmt(v):
    return "n/a" if v is None else f"{v:.0%}"


def print_report(m, rows, label, show_failures):
    print(f"\n=== {label}  (n={m['n']}) ===")
    print(f"false-ready rate     {fmt(m['false_ready_rate']):>5}   ({m['n_false_ready']} of {m['n_pred_ready']} predicted-ready answers)")
    print(f"abstention recall    {fmt(m['abstention_recall']):>5}   (of {m['n_unanswerable']} unanswerable questions)")
    print(f"citation precision   {fmt(m['citation_precision']):>5}   ({m['n_citations']} citations)")
    print(f"source hit rate      {fmt(m['retrieval_recall']):>5}   (of {m['n_with_gold']} questions with gold sources)")
    print(f"answer correctness   {fmt(m['answer_correctness']):>5}   (of {m['n_ready_gold']} questions that should be ready)")
    print(f"status accuracy      {fmt(m['status_accuracy']):>5}")
    print("confusion (gold -> predicted):", m["confusion"])
    if show_failures:
        for x in rows:
            if x["r"]["status"] != x["g"]["expected_status"] or (x["r"]["status"] == "ready" and not x["has_all_facts"]):
                print(f"  Q{x['g']['no']:>2} gold={x['g']['expected_status']:<12} pred={x['r']['status']:<12} {x['r']['status_reason']}")
                print(f"      {x['g']['question']}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="all", choices=["dev", "test", "all", "holdout2", "everything"])
    ap.add_argument("--show-failures", action="store_true")
    ap.add_argument("--json", help="write metrics to this path")
    ap.add_argument("--experiment-idf", action="store_true", help="IDF-weighted coverage + reverse library check (worse on held-out data)")
    a = ap.parse_args()
    out = {}
    for sp in ({"all": ["dev", "test", "all"], "everything": ["dev", "test", "all", "holdout2"]}.get(a.split) or [a.split]):
        cfg = Config(weighted_coverage=True, lib_reverse_cov=0.5) if a.experiment_idf else Config()
        m, rows = evaluate(sp, cfg=cfg)
        print_report(m, rows, sp, a.show_failures)
        out[sp] = m
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=2) + "\n")
