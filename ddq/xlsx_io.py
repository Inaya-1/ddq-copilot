"""Read an LP's questionnaire from XLSX and write approved answers back into the same layout."""
from io import BytesIO

from openpyxl import load_workbook
from openpyxl.styles import Alignment


def _open(src):
    return load_workbook(BytesIO(src) if isinstance(src, (bytes, bytearray)) else src)


def _find_header(ws):
    for row in ws.iter_rows(min_row=1, max_row=20):
        cells = {str(c.value).strip().lower(): c.column for c in row if c.value is not None}
        if "question" in cells:
            names = {"number": ("no.", "no", "number", "#", "ref"), "section": ("section", "topic"),
                     "response": ("response", "answer", "reply")}
            cols = {"question": cells["question"], "header_row": row[0].row}
            for key, opts in names.items():
                for o in opts:
                    if o in cells:
                        cols[key] = cells[o]
                        break
            return cols
    raise ValueError("Could not find a header row with a 'Question' column in the first 20 rows")


def parse_ddq(src) -> list:
    ws = _open(src).active
    cols = _find_header(ws)
    out = []
    for r in range(cols["header_row"] + 1, ws.max_row + 1):
        q = ws.cell(r, cols["question"]).value
        if q and str(q).strip():
            out.append(dict(
                row=r,
                number=ws.cell(r, cols["number"]).value if "number" in cols else len(out) + 1,
                section=ws.cell(r, cols["section"]).value if "section" in cols else "",
                question=str(q).strip(),
            ))
    return out


def export_ddq(src, questions, results, out_path) -> int:
    """Write final answers for reviewer-approved results into the Response column. Returns how many were written."""
    wb = _open(src)
    ws = wb.active
    cols = _find_header(ws)
    if "response" not in cols:
        cols["response"] = ws.max_column + 1
        ws.cell(cols["header_row"], cols["response"]).value = "Response"
    n = 0
    for q, r in zip(questions, results):
        if r["review_state"] in ("accepted", "edited") and r["final_answer"]:
            c = ws.cell(q["row"], cols["response"])
            c.value = r["final_answer"]
            c.alignment = Alignment(wrap_text=True, vertical="top")
            n += 1
    wb.save(out_path)
    return n
