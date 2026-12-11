# Memo: DDQ Copilot

**To:** Head of Investor Relations · **Status:** working prototype on mock data, not yet tried on real documents

## Problem
Every fundraise, LPs send due diligence questionnaires of 100 to 300 questions. Most answers already exist in past questionnaires, policies and quarterly reports, but they are scattered, and IR spends days finding, re-checking and re-wording them. The risk is as large as the effort: a stale or wrong answer sent to an LP is a compliance problem.

## What I built
A tool that drafts a first pass of a questionnaire from the fund's own approved material and tells the reviewer how far to trust each answer:

- **Ready**: the answer reuses approved text or a current document, and every quote checks out word for word.
- **Needs review**: something needs a human, such as an expired policy, two sources that disagree (it caught firm AUM of £3.6bn in one document and £4.3bn in another), or a sensitive topic such as fees or key persons.
- **Can't answer**: no source supports an answer. The tool says so instead of guessing, and lists these as a gap report to route to topic owners.

Reviewers accept or edit each answer. Approved answers go back into the library, so the next questionnaire starts further ahead. Only reviewer-approved answers are exported into the LP's file.

## What the test showed
On 30 labelled mock questions, 6 of 6 unanswerable questions were refused, 97% of statuses matched my labels, and every quote shown was word for word in its source (guaranteed here because the drafter only copies sentences). On the 20 questions I held back, **2 of 10 answers marked ready were wrong** (a question about sectors answered with the ESG exclusions, and a question about reporting frequency answered with the tax reporting line). That is well above the 2% I would accept for anything sent to an LP.

## Risks
- Ready is not safe yet. Until it is, a human should read every answer, and this tool should be pitched as a drafting aid.
- The mock data is small, fictional and written by me, so the numbers will look better than real performance.
- The time saving is unmeasured.

## Recommendation and next steps
1. Add a second check that asks a model whether the quoted sentences actually answer the question, and re-run the eval. This targets both wrong-ready cases.
2. Pilot on one real, already-completed questionnaire with IR, using the firm's own approved answers inside the firm's environment.
3. Time a real reviewer on 20 questions with and without the tool, then decide whether to extend it.
4. Add document-level permissions and a compliance sign-off for sensitive topics before any wider use.
