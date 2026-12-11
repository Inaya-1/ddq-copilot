# Sources and data provenance

**All data in this repo is mock.** Nothing was downloaded, copied or adapted from a real firm, investor or public document.

| Data | Where it came from |
| --- | --- |
| `data/mock/docs/*.md` (8 documents) | Written for this project. Fictional fund "Harbourline Capital Fund IV". Every file is labelled FICTIONAL. |
| `data/mock/library.json` (11 past answers) | Written for this project. |
| `data/mock/ddq_northgate.xlsx` (30 questions) | Written for this project, in my own words. Not copied from the ILPA questionnaire or any LP's. |
| `data/mock/golden.json` (labels) | Written by hand for this project, with a dev/test split. |

Planted test cases: an expired valuation policy, two documents that disagree on firm AUM, a superseded quarterly report, a restricted side letter, and six questions the corpus cannot answer.

## Public material (not included)
The design for this project suggested using public documents (the ILPA due diligence questionnaire, pension fund board reports, SEC EDGAR filings) as references for realistic wording and layout. **None of them is bundled or was used in this build.** If you add any, record the URL, retrieval date and licence here, and check the publisher's terms before redistributing a copy.

## Software
All free and open source: Python, scikit-learn, numpy, openpyxl, Streamlit, requests, pytest. Check each package's licence before publishing. The optional Ollama adapter needs a locally run open-weight model whose licence you should check too.
