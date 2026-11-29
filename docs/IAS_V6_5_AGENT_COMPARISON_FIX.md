# IAS V6.5 — Period-comparison intent and safety correction

## Why this release exists

A Windows user test revealed that the request "Compare my October 2026 business expenses with my entire 2025 business expenses. If the periods or data are not comparable, explain why" was routed to an all-time business summary. The prior response did not evaluate the two periods.

## New bounded agent tool

`IAS/src/agent_period_comparison.py` provides explicit comparison-intent detection before the general summary and custom-report routes. The workflow audits these actual steps:

1. `verify_source_data` — independently reconciles accepted transactions and dashboard totals.
2. `interpret_requested_periods` — extracts two explicit month/year or full-year periods without guessing omitted years.
3. `check_period_data` — rejects missing records without substituting other dates.
4. `validate_comparability` — rejects month-vs-year total comparisons and incomplete year datasets.
5. `calculate_period_outflows` — calculates cash paid for each accepted period and the delta.
6. `prepare_comparison` — explains the read-only calculation and its limitations.

A blocked workflow records the first failed tool step, marks subsequent steps `not_run`, and produces **no report, download, mutation, or approval action**. Period comparisons use local computations only and do not consume OpenAI API credits. IAS distinguishes cash outflows from audited accounting expenses.

## Verified expected behavior (fictional demo)

**Request:** Compare my October 2026 business expenses with my entire 2025 business expenses. If the periods or data are not comparable, explain why.

**Expected:** No accepted 2025 transactions are present, so the comparison is blocked. The trace shows `check_period_data — blocked`. IAS neither substitutes 2026 transactions for 2025 nor provides unrelated aggregate results.

**Supported positive case:** Compare September 2026 business spending versus October 2026 business spending. With the included demo, both months are available; IAS calculates and explains the difference in accepted cash outflows.

## Scope and limitations

- The local parser supports two explicit calendar months or two full calendar years; quarters, relative dates without clear anchors, and mixed-duration comparisons require a clearer request or more data.
- A full-year comparison requires accepted transactions for all 12 months in each year. The tool cannot prove the input constitutes complete accounting records.
- Complex, novel language forms may not be recognized, and the current evaluation does **not** establish general natural-language accuracy.
- No silent categorization, tax decision, bank action, or reporting export is performed.
- This package is a **release candidate** until visually verified on Windows. The final capstone PDF/report and video still need review/update after testing.

## Local verification

From the extracted `IAS_Pilot` directory, install `requirements.txt` in your virtual environment, then run:

```bash
python -m pytest -q IAS/tests
```

V6.5 test run in the development environment: **98 passed** (85 previously passing, plus 13 new comparison tests).
