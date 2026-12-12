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
The first version got **2 of 10 Ready answers wrong** on held-out questions: a question about sectors was answered with the ESG exclusions, and a question about reporting frequency with the tax reporting line. Keyword matching could not tell the answers were about the wrong thing.

I added a check on what kind of answer each question asks for (a duration, a frequency, a number, or a named thing such as "sectors"), and loose matches to past answers now go to review. To measure it fairly, I wrote 18 new questions and committed them before running the fix. On those, **0 of 7 Ready answers were wrong** (before the fix: 1 of 11), and all 3 unanswerable questions were refused.

The cost: more correct answers now go to a reviewer (54% of should-be-ready answers stay Ready, down from 77%). For a document that goes to an LP, I would rather the reviewer opens an extra answer than trusts a wrong one.

## Risks
- Seven Ready answers is a small sample. Until it holds on a real questionnaire, a human should still skim Ready answers, and the tool should be pitched as a drafting aid.
- The mock data is small, fictional and written by me, so the numbers will look better than real performance.
- The time saving is unmeasured.

## Recommendation and next steps
1. Add a second check that asks a model whether the quoted sentences actually answer the question. This should win back answers the keyword rules now send to review.
2. Pilot on one real, already-completed questionnaire with IR, using the firm's own approved answers inside the firm's environment.
3. Time a real reviewer on 20 questions with and without the tool, then decide whether to extend it.
4. Add document-level permissions and a compliance sign-off for sensitive topics before any wider use.
