# IAS V6.4 — reporting-period safety patch

## Reproduced failure
A natural-language request for **January 2025** was previously interpreted as **all months** because the custom-report agent recognized `YYYY-MM` but not the English month/year format. A multi-month report was then offered for approval. This violated the user's explicit reporting constraints.

## Corrective behavior
- Parses month/year requests in English (e.g., `January 2025`, `Jan 2025`) or numeric form (`2025-01`, `2025/01`).
- Requires an exact match to accepted transaction months. A missing requested month stops the workflow before reporting or approval.
- Rejects conflicting month requests, year-only requests, and month names without a year rather than defaulting to all records.
- Marks `select_reporting_period` as `blocked`; later steps become `not_run`, with no proposed action and no PDF draft.
- Uses only adjacent calendar months for available prior-month comparisons; does not treat distant earlier records as the immediately preceding month.
- Reduces unnecessary spacing on the standard financial PDF; the 64-row fictional Business report now renders on one page with the disclaimer intact.

## Controlled tests
85/85 automated tests pass, including 10 new period/approval/PDF regression tests. This is a regression pass rate, not a general-purpose AI accuracy score. Browser-based verification on Windows is still required.

## Required acceptance scenario
Load the 64-row Business demo and ask:

> Generate a financial report for January 2025. Do not use transactions from other months.

**Expected:** The assistant states no accepted transactions exist for `2025-01`, shows no approval action, and does not generate a report. The agent trace blocks at `select_reporting_period`. A separate valid report for October 2026 should still work normally.

## Scope notes
This patch does not claim full multi-period comparison support, unrestricted financial agency, audited financial accuracy, or automatic tax filing.
