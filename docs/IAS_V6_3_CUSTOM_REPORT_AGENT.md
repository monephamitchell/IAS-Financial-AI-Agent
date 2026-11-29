# IAS V6.3 — User-requested custom financial review agent

## What is genuinely new

Prior pilot reports exported precomputed analysis summaries. V6.3 introduces a separate request-driven workflow that **creates a tailored review artifact** from existing transaction-processing tools:

1. Identify a supported request for a financial report.
2. Verify the active workspace dataset by recalculating cash totals from accepted records.
3. Choose the requested year-month, or the latest month in the upload if the request asks for a monthly report; otherwise use the entire analyzed upload.
4. Calculate cash received, paid, and net movement for that period.
5. Compare category cash outflows against the preceding available month.
6. Screen possible unusually large **non-recurring** payments using an explainable, conservative peer-median rule.
7. Include existing human-review flags and draft a bespoke report.
8. Pause for the user's **Approve & generate tailored PDF** decision. A PDF is not generated until that approval is clicked; a separate download control handles actual download.

The specific report content changes with the request and reporting period. This is not merely the same static Reports page opened from a chat command. No financial records are changed.

## How to demonstrate (recommended 3–5 minute demo excerpt)

1. Launch IAS and select the **Business** workspace.
2. Import `IAS/sample_data/IAS_Business_Demo_64_Compatible.xlsx` (64 accepted records, no invalid rows; $38,100 in, $23,028.96 out, $15,071.04 net over the full three-month upload).
3. Open the cloud assistant and ask: **“Review unusual business expenses and prepare a monthly financial report.”**
4. The agent should select **October 2026** as the latest available month. Expected October results: **22 accepted**, **$12,700.00 received**, **$7,527.23 paid**, **$5,172.77 net**.
5. Expand **Agent action log** and verify seven completed steps and one pending approval step.
6. Expand **Review custom report details before approving**. Inspect the scope, category comparisons, any outlier flags, and existing review items.
7. Click **Approve & generate tailored PDF**, then **Download approved custom PDF**. Compare it to the standard full-period report; the custom report is for October, and includes previous-month comparison and review methodology.
8. Change to **Personal** and confirm you cannot use the Business draft across workspaces.

This workflow is local and does not consume OpenAI API credits. The broader OpenAI-powered conversational assistant remains a separate, optional feature.

## Review methodology and limitations

Possible unusual payments require (a) three or more other same-category outflows during the selected period, (b) an amount at least 2.5 times the peer median, and (c) a difference of at least $75. A description + amount repeated across two months is treated as recurring and excluded from this particular screen. This *heuristic* can miss unusual payments and can flag legitimate ones. It is not fraud detection, accounting classification, proof of a deductible expense, or audited income.

Monthly requests select the latest available month of the **uploaded data**, which may not be the current calendar month. Category comparison is omitted if no prior month exists. Changes are nominal dollar differences, not statistically significant trends.

The feature is a **bounded, human-supervised tool-using agent**, not unrestricted autonomy or measured general natural-language intelligence. Some requests still use rule-based routing; natural-language accuracy has not been established on a representative labeled benchmark.

## Verified automated checks

- Full test suite: **75 passing tests** at packaging, including 13 new focused checks for custom reporting, file generation, workflow approval, scope, recurrence, missing data, and workspace separation.
- Example PDF generated and visually reviewed from fictional data; no extra nearly-empty page in the monthly example.
- **Windows browser end-to-end test is still required.** Automated tests and PDF rendering do not certify the visual browser interaction.

## Capstone report note

The included prior capstone report is a draft prepared before V6.3. If submitting V6.3 as the final version, update its agent description and test total using this addendum, inspect its citations and rubric alignment, and include screenshots of this actual approved report workflow. Do not submit the old report unchanged while claiming it describes V6.3.
