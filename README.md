# DDQ Copilot (mock project)

Drafts answers to an investor's due diligence questionnaire (DDQ) from a fund's own approved answers and documents.
Every answer carries citations, and every answer is labelled **Ready**, **Needs review** or **Can't answer**.
A reviewer accepts, edits or rejects each one, and approved answers go back into the answer library so the next questionnaire reuses them.

> **This is a mock project.** The fund (Harbourline Capital Fund IV), its documents, its past answers and the investor's
> questionnaire are all fictional and were written for this demo. No real firm or investor data is used or included.

![Reviewer UI (dark theme shown; it follows your system light/dark setting)](docs/reviewer_ui.png)

## Why this exists

When a pension fund or other LP considers investing in a PE fund, it sends a questionnaire of 100 to 300 questions on ESG, cybersecurity, valuation, fund size, key people and more. IR teams answer these by copying from old DDQs, policies and reports, which takes days. The risk is not typing time. It is stale answers, documents that contradict each other, and one LP seeing another LP's confidential terms. A wrong DDQ answer is a compliance and reputational problem.

This tool speeds up the first draft and is built to be cautious rather than fluent:

- **It abstains.** If the documents do not support an answer, it says "Can't answer" instead of guessing.
- **It does not trust model confidence.** Status comes from deterministic rules, such as whether a cited quote appears word for word in its source and whether the source has expired.
- **It catches the traps.** The mock data plants a conflicting AUM figure (£3.6bn vs £4.3bn), a stale valuation policy, a superseded quarterly report, a restricted side letter and unanswerable questions.
- **A human approves everything.** Only reviewed text enters the answer library or the exported file.
- **It reports its own failures.** The headline metric is the false-ready rate (a wrong answer marked ready), measured on a held-out split. See Results.

## Run it locally (free, offline, no account or API key)

Needs Python 3.9+. From the project folder:

```bash
python3 -m venv .venv                      # one-off: a private Python environment for this project
source .venv/bin/activate                  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py                       # opens http://localhost:8501
```

Press **Draft answers**. To stop it, press Ctrl+C in the terminal. Next time you only need the `source` and `streamlit run` lines.
The full command list is below.

Everything runs on your machine. No account, API key, GPU or internet is needed after install.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python data/mock/build_mock.py        # regenerates the mock library, questionnaire and golden set
pytest -q                             # 20 tests
python eval/run_eval.py --show-failures
streamlit run app.py                  # reviewer UI (open /?draft=1 to start already drafted); "Draft answers" uses the mock Northgate questionnaire
```

No API key, no GPU, no download. Retrieval is TF-IDF and the default drafter only reuses sentences from approved sources.

## Architecture

GitHub renders this diagram (a PNG copy is at `docs/architecture.png`). Each box names the module that does the work.

```mermaid
flowchart TD
    XLSX["LP questionnaire (.xlsx)<br/>xlsx_io.parse_ddq"] --> PIPE["pipeline.py<br/>answer_question, once per question"]

    subgraph KB["Knowledge base (local files)"]
        DOCS["Fund documents<br/>data/mock/docs<br/>valid_until, supersedes, access"]
        LIB["Approved answer library<br/>library.json, versioned"]
    end

    DOCS --> RET["retrieve.py<br/>TF-IDF index<br/>drops superseded and restricted docs"]
    LIB --> RET

    PIPE --> DRAFT
    subgraph DRAFTING["draft.py (swappable drafter)"]
        DRAFT["ExtractiveDrafter (default)<br/>OllamaDrafter (optional, untested live)"]
        DRAFT --> STEP1{"Library answer<br/>similar enough?"}
        STEP1 -- "yes" --> REUSE["Reuse approved answer"]
        STEP1 -- "no" --> PICK["Pick best section and sentences<br/>from current documents"]
    end
    RET --> DRAFT

    REUSE --> VERIFY
    PICK --> VERIFY["verify.py<br/>every quote verbatim in source?<br/>every number inside a quote?"]
    VERIFY --> STATUS["status.py<br/>rules, strictest first"]

    STATUS --> CANT["Can't answer"]
    STATUS --> REVIEW["Needs review"]
    STATUS --> READY["Ready"]

    CANT --> UI
    REVIEW --> UI
    READY --> UI["app.py (Streamlit reviewer UI)<br/>accept, edit, reject"]

    UI --> APPLY["review.apply_review<br/>human-approved text only"]
    APPLY -- "new version supersedes old" --> LIB
    APPLY --> EXPORT["xlsx_io.export_ddq<br/>approved answers only"]
    EXPORT --> OUT["Completed questionnaire (.xlsx)"]

    EVAL["eval/run_eval.py<br/>golden.json, dev/test split"] -. "runs the same pipeline" .-> PIPE
```

The loop that matters: reviewed answers return to the library as new versions, so the next questionnaire starts with more approved answers, while the old versions stay on record.

## How it works

```
LP questionnaire (.xlsx) -> parse questions
   for each question:
     1. match an approved library answer, else
     2. retrieve the best section from current fund documents, pick its best sentences
     3. verify: every cited quote must appear word for word in its source
     4. classify with rules (below)
   -> reviewer accepts / edits / rejects -> new library version -> export approved answers to the LP's XLSX
```

**Status rules** (`ddq/status.py`, strictest first; any doubt resolves to the stricter status):

| Status | When |
| --- | --- |
| Can't answer | no relevant source, the sources cover under half of the question's key terms, or the question names a fund the sources do not cover |
| Needs review | a quote is not verbatim in its source, an answer figure is not in a verified quote, a cited source is past its `valid_until`, two current sources disagree on a fact, or the question touches fees and carry, key persons, litigation or incidents |
| Ready | none of the above |

Other behaviour worth knowing:
- **Superseded documents are never used.** The Q3 report supersedes Q2, so Q2 figures cannot leak into answers.
- **Access control.** A restricted document (the Brightwater side letter) is only visible to the investor it names.
- **Library versions, never overwrites.** An approved edit creates a new entry that supersedes the old one. Only human-approved text enters the library.
- **Export writes approved answers only.** Drafts are never written into the file you send.

## Results

Thirty questions were labelled by hand (`data/mock/golden.json`): 16 should be ready, 8 need review, 6 cannot be answered.
Ten are a **dev** split used while building. Twenty are a **test** split that I did not tune against.

| Metric | Dev (10) | Test (20) | All (30) |
| --- | --- | --- | --- |
| False-ready rate (wrong answer marked ready) | 0% (0/5) | **20% (2/10)** | 13% (2/15) |
| Abstention recall (unanswerable marked can't answer) | 100% (1/1) | 100% (5/5) | 100% (6/6) |
| Citation precision | 100% | 85% | 90% |
| Source hit rate (a gold source was cited) | 100% | 73% | 83% |
| Answer correctness (ready questions that contain the required facts) | 100% | 73% | 81% |
| Status accuracy | 100% | 95% | 97% |

Raw output is in `results/`. Reproduce with `python eval/run_eval.py`.

### What the held-out test found

The design target was a false-ready rate of at most 2%. **This baseline does not meet it.** Two answers were marked ready that should not have been:

- **Q3 "Which sectors does the fund invest in?"** was answered from the ESG exclusions section, because the single word *invest* matched. Support was exactly at the 50% threshold.
- **Q23 "How often do investors receive reports?"** matched the library answer about *tax* reporting because *investors* and *reporting* overlap.

One safe miss: **Q12** (exclusion list) was marked can't answer because the question uses words the policy does not.

A keyword-overlap check cannot tell that an answer is about the wrong thing. The real fix is a second model call that judges whether the quoted sentences answer the question, and the Ollama adapter is where that would go. It is not built or measured here.

### A fix that made things worse

I tried IDF-weighting the coverage check and requiring a library question's own words to appear in the new question (`python eval/run_eval.py --experiment-idf`). Test status accuracy fell from 95% to 80%, and Q23 stayed wrong, so the default stays on the simpler version. I chose between the two after seeing test results, so the test numbers above are slightly optimistic.

## Honest limits

- **Everything is mock, and I wrote the corpus, the labels and the rules.** That makes the numbers optimistic. They show the harness works, not how this would perform on a real fund's documents.
- **No language model was run.** The default drafter is extractive. `OllamaDrafter` (`ddq/draft.py`) is written and its reply parsing and verification are unit tested, but it has not been run against a live model, so I have no accuracy numbers for it.
- **TF-IDF, not embeddings.** Chosen so it runs offline for free. Expect weaker retrieval on paraphrased questions.
- **Thirty questions, not fifty.** Too small for tight confidence intervals. One question moves a rate by several points.
- **Time saving is not measured.** I have no data on how long a real DDQ takes with and without this. Measure it with real reviewers before claiming anything.
- **No auth, no database, no queue.** State is JSON files in `.ddq_state/`. The design doc proposes Postgres with pgvector and roles for a real deployment.
- Library entries expire at their `valid_until` (12 months after approval by default). Documents are checked against their own `valid_until`.

## Layout

```
app.py                   Streamlit reviewer UI
ddq/                     corpus, retrieve, draft, verify, status, pipeline, review, xlsx_io
data/mock/               fictional docs, library, questionnaire, golden set, build_mock.py
eval/run_eval.py         metrics, dev/test split
tests/                   pipeline and app tests
results/                 saved eval output, including the experiment that did not help
MEMO.md                  one-page memo for a partner
```

## Interface notes

The reviewer UI uses the system font, light and dark themes that follow the system setting, status shown as a word (never colour alone),
44px touch targets, a segmented filter, and a question list with a detail pane. It also respects reduced-motion and high-contrast
settings. The first-run "Draft answers" button is in the page itself (it used to be only in the sidebar, which is collapsed on phones).
Not done: a screen-reader pass and testing on a real phone.
