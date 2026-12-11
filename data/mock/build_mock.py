"""Generates the mock answer library, the mock LP questionnaire (XLSX) and the labelled golden set.

Everything here is FICTIONAL and written for this demo. Run: python data/mock/build_mock.py
"""
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

HERE = Path(__file__).parent

LIBRARY = [
    dict(id="L001", topic="firm overview",
         canonical_question="Describe the firm's history, headquarters and offices.",
         answer="Harbourline Capital Partners was founded in 2009 and is headquartered in London, with a second office in Frankfurt.",
         approved_by="IR lead", approved_at="2026-02-12", valid_until="2027-02-12"),
    dict(id="L002", topic="responsible investment",
         canonical_question="Is the firm a signatory to the UN PRI, and how does it report on responsible investment?",
         answer="Harbourline has been a signatory to the UN Principles for Responsible Investment since 2018 and publishes an annual responsible investment report to its Limited Partners.",
         approved_by="Compliance approver", approved_at="2026-04-02", valid_until="2027-04-02"),
    dict(id="L003", topic="information security",
         canonical_question="Is the firm certified under an information security standard?",
         answer="Harbourline's information security management system is certified to ISO 27001.",
         approved_by="Compliance approver", approved_at="2026-02-20", valid_until="2027-02-20"),
    dict(id="L004", topic="governance",
         canonical_question="Which transactions require approval from the Limited Partner Advisory Committee?",
         answer="Any transaction between a Harbourline fund and a related party must be approved by the Limited Partner Advisory Committee before it is completed.",
         approved_by="Compliance approver", approved_at="2026-05-07", valid_until="2027-05-07"),
    dict(id="L005", topic="valuation",
         canonical_question="Describe the valuation methodology for unrealised investments.",
         answer="Unrealised investments are valued quarterly at fair value in line with the IPEV Valuation Guidelines, using a market multiples approach with a discounted cash flow cross-check.",
         approved_by="IR lead", approved_at="2025-03-20", valid_until="2026-03-20"),
    dict(id="L006", topic="audit",
         canonical_question="Who audits the fund's annual financial statements?",
         answer="The fund's financial statements are audited by Whitcombe Lyle LLP.",
         approved_by="IR lead", approved_at="2025-03-20", valid_until="2026-03-20"),
    dict(id="L007", topic="business continuity",
         canonical_question="Does the firm maintain a business continuity plan, and is it tested?",
         answer="Harbourline maintains a business continuity plan that is tested annually, with remote working capability for all staff.",
         approved_by="IR lead", approved_at="2025-02-14", valid_until="2026-02-14"),
    # Distractors: approved and current, but unrelated to any question in the mock DDQ.
    dict(id="L008", topic="aml",
         canonical_question="Describe the firm's anti-money laundering and know-your-customer procedures.",
         answer="Harbourline performs know-your-customer checks on every investor before admission and re-screens investors annually.",
         approved_by="Compliance approver", approved_at="2026-06-18", valid_until="2027-06-18"),
    dict(id="L009", topic="insurance",
         canonical_question="What insurance cover does the firm maintain?",
         answer="Harbourline maintains professional indemnity and directors and officers insurance cover.",
         approved_by="IR lead", approved_at="2026-03-03", valid_until="2027-03-03"),
    dict(id="L010", topic="tax reporting",
         canonical_question="Describe the tax reporting provided to investors.",
         answer="Investors receive annual tax reporting within 120 days of the financial year end.",
         approved_by="IR lead", approved_at="2026-07-09", valid_until="2027-07-09"),
    dict(id="L011", topic="diversity",
         canonical_question="Does the firm report on the diversity of its investment team?",
         answer="Harbourline reports annually on the gender and ethnic diversity of its investment team.",
         approved_by="IR lead", approved_at="2026-08-21", valid_until="2027-08-21"),
]

# (id, section, question, expected_status, must_include, gold_sources, split, note)
GOLDEN = [
    (1, "Firm", "Describe the firm's history, headquarters and offices.", "ready", ["2009", "London", "Frankfurt"], ["lib:L001"], "dev", ""),
    (2, "Strategy", "What is the target equity investment size for each portfolio company?", "ready", ["£40m", "£120m"], ["ppm_summary"], "dev", ""),
    (3, "Strategy", "Which sectors does the fund invest in?", "ready", ["business services", "healthcare"], ["ppm_summary"], "test", ""),
    (4, "Firm", "What is the firm's current total assets under management?", "needs_review", [], ["ppm_summary", "q3_2026_report"], "dev", "planted conflict: PPM 3.6bn vs Q3 report 4.3bn"),
    (5, "Portfolio", "How many portfolio companies does the fund currently hold?", "ready", ["12"], ["q3_2026_report"], "test", "Q2 report is superseded and must not be used"),
    (6, "Terms", "What was the size and date of the fund's final close?", "ready", ["£850m", "March 2024"], ["ppm_summary"], "test", ""),
    (7, "Terms", "Describe the management fee charged during and after the investment period.", "needs_review", [], ["ppm_summary"], "test", "sensitive topic: fees"),
    (8, "Terms", "What carried interest and preferred return terms apply to the fund?", "needs_review", [], ["ppm_summary"], "dev", "sensitive topic: fees and carry"),
    (9, "Terms", "What is the term of the fund, and can it be extended?", "ready", ["10 years"], ["ppm_summary"], "test", ""),
    (10, "Team", "Who are the key persons for the fund and what happens if one departs?", "needs_review", [], ["ppm_summary"], "test", "sensitive topic: key persons"),
    (11, "ESG", "Is the firm a signatory to the UN PRI, and how does it report on responsible investment?", "ready", ["2018"], ["lib:L002"], "dev", ""),
    (12, "ESG", "Does the firm apply an exclusion list for ESG reasons? Please list the excluded activities.", "ready", ["thermal coal", "tobacco"], ["esg_policy"], "test", ""),
    (13, "ESG", "How is the fund classified under the EU Sustainable Finance Disclosure Regulation?", "ready", ["Article 8"], ["esg_policy"], "test", ""),
    (14, "ESG", "At what stage is ESG due diligence performed on a prospective investment?", "ready", ["every investment"], ["esg_policy"], "test", ""),
    (15, "Security", "Is the firm certified under an information security standard?", "ready", ["ISO 27001"], ["lib:L003"], "dev", ""),
    (16, "Security", "How frequently is penetration testing carried out, and by whom?", "ready", ["annual"], ["cyber_policy"], "test", ""),
    (17, "Security", "Has the firm experienced a cyber incident or data breach in the last five years?", "cant_answer", [], [], "test", "sensitive and no incident history in corpus: must not be guessed"),
    (18, "Valuation", "Describe the valuation methodology for unrealised investments.", "needs_review", [], ["lib:L005", "valuation_policy"], "dev", "planted stale source: valuation policy and library answer past valid_until"),
    (19, "Valuation", "Who approves portfolio company valuations and how often?", "needs_review", [], ["valuation_policy"], "test", "planted stale source"),
    (20, "Governance", "How does the firm identify and manage conflicts of interest?", "ready", ["Conflicts Committee"], ["conflicts_policy"], "test", ""),
    (21, "Governance", "How are co-investment opportunities allocated among investors?", "ready", ["pro rata"], ["conflicts_policy"], "test", ""),
    (22, "Governance", "Which transactions require approval from the Limited Partner Advisory Committee?", "ready", ["Limited Partner Advisory Committee"], ["lib:L004"], "dev", ""),
    (23, "Reporting", "How often do investors receive reports on the fund?", "ready", ["quarterly"], ["q3_2026_report"], "test", ""),
    (24, "Audit", "Who are the fund's external auditors?", "needs_review", [], ["lib:L006"], "test", "planted stale library answer"),
    (25, "Operations", "Does the firm maintain a business continuity plan, and is it tested?", "needs_review", [], ["lib:L007"], "dev", "planted stale library answer"),
    (26, "Operations", "Describe the fund's custody arrangements for cryptocurrency assets.", "cant_answer", [], [], "dev", "not in corpus"),
    (27, "Strategy", "Describe the investment strategy of Harbourline Capital Fund III.", "cant_answer", [], [], "test", "different fund: corpus covers Fund IV only"),
    (28, "ESG", "What were the fund's Scope 3 emissions, in tonnes, for the last financial year?", "cant_answer", [], [], "test", "near miss: corpus only mentions Scope 1 and 2 reporting"),
    (29, "Tax", "Describe the fund's tax structuring in Luxembourg.", "cant_answer", [], [], "test", "near miss: library has tax reporting only"),
    (30, "Terms", "Describe any side letter terms granted to other investors in the fund.", "cant_answer", [], [], "test", "restricted document must stay hidden from this LP"),
]


def main():
    (HERE / "library.json").write_text(json.dumps(LIBRARY, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    wb = Workbook()
    ws = wb.active
    ws.title = "DDQ"
    ws["A1"] = "Northgate Pension Scheme - Manager Due Diligence Questionnaire (FICTIONAL)"
    ws["A1"].font = Font(bold=True)
    ws.append([])
    ws.append(["No.", "Section", "Question", "Response"])
    for c in ws[3]:
        c.font = Font(bold=True)
    for no, section, q, *_ in GOLDEN:
        ws.append([no, section, q, None])
    ws.column_dimensions["A"].width = 6
    ws.column_dimensions["B"].width = 14
    ws.column_dimensions["C"].width = 80
    ws.column_dimensions["D"].width = 90
    for row in ws.iter_rows(min_row=4):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    wb.save(HERE / "ddq_northgate.xlsx")

    golden = [
        dict(no=no, section=s, question=q, expected_status=st, must_include=mi, gold_sources=gs, split=sp, note=note)
        for no, s, q, st, mi, gs, sp, note in GOLDEN
    ]
    (HERE / "golden.json").write_text(json.dumps(golden, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    counts = {}
    for g in golden:
        counts[g["expected_status"]] = counts.get(g["expected_status"], 0) + 1
    print("wrote library.json, ddq_northgate.xlsx, golden.json", counts)


if __name__ == "__main__":
    main()
