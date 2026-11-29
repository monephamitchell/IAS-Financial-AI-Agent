# Immaculate Automation Solutions (IAS) — Financial Automation Agent

**ITAI 2376 Capstone | Monepha Mitchell | Individual Project | V6.5 release candidate**

IAS is a local, human-supervised process-automation agent built with Python and Streamlit. It imports fictional or user-supplied CSV/XLSX transactions, validates and categorizes records, reconciles signed cash movements, displays financial dashboards, supports user-approved corrections, and produces IAS-branded reports. Its bounded agent workflows plan and execute supported financial tasks, verify outcomes, log tool actions, stop on invalid requests, and require user approval for write/export actions.

> **Academic prototype, not production financial software.** Cash movements are not audited revenue, profit, or deductible expenses. The pilot does not make payments, file taxes, or provide certified professional advice.

## Demonstrated agent capabilities

- **Financial overview:** independently rechecks totals and identifies major cash-outflow categories.
- **Transaction review:** retrieves flagged items, explains uncertainty, and requires approval for corrections.
- **Custom financial report:** selects an explicit reporting period, calculates and verifies totals, compares to a preceding period where available, screens unusual payments with a disclosed heuristic, and prepares a tailored report for user approval before PDF generation.
- **Strict period validation:** a request for January 2025 with no matching data is blocked; IAS does not silently substitute other months.
- **Period comparison:** compares two explicit comparable periods after verifying data availability; blocks missing dates and incompatible month-versus-year comparisons.
- **Audit and safety:** the Agent Action Log distinguishes completed, blocked, not-run, and pending-user-action steps. Read-only local summaries work without sending financial records to OpenAI.

## Additional application features

- Personal and Business onboarding, separate local workspaces and profile settings.
- XLSX/CSV import, financial charts, budget planning, saved analysis and approval-based category correction memory.
- Formatted IAS Excel templates and branded PDF/Excel/CSV reporting.
- Texas Tax Center for record organization and manual sales-tax tracking; **not tax preparation or filing**.
- Optional OpenAI-powered conversational interface with explicit opt-in before sharing active financial analysis.

## Technical architecture

| Requirement | Implementation |
|---|---|
| Input processing | `IAS/src/core.py` and file uploader |
| Memory | `IAS/src/storage.py` and approved correction persistence |
| Planning and reasoning | `IAS/src/agent_orchestrator.py`, `agent_workflow.py`, `agent_custom_report.py`, `agent_period_comparison.py` |
| Tool execution | Pandas, OpenPyXL, verified Python financial calculations, ReportLab/Excel exporters; optional OpenAI Responses API |
| Output | Dashboard, action log, draft/approved exports |
| Feedback | User-approved category corrections; **not conventional RL training** |
| Safety | Validation, workspace isolation, strict reporting periods, read-only defaults, user approval, failure stops |

## Installation (Windows)

1. Download and **extract** the complete ZIP; do not run from inside a compressed folder.
2. Enter the extracted `IAS_Pilot` folder and double-click `START_IAS_WINDOWS.bat`.
3. Open the local address shown by Streamlit (commonly `http://localhost:8501`).
4. Use fictional files from `IAS/sample_data/` for demonstrations.
5. For optional OpenAI conversations, configure your key privately in `.streamlit/secrets.toml`. Never commit that file, real financial data, or personal credentials.

## Test evidence (November 26, 2026)

The V6.5 automated suite ran in the current local environment: **98 passed, 0 failed** (`python -m pytest IAS_Pilot/IAS/tests -q`). This is a 100% **test pass rate for defined cases**, not a general AI-accuracy percentage. Some agent routes were additionally verified in a Windows browser during development, including safe missing-data behavior, correct month-to-month comparisons, and visible action logs.

| Fictional dataset | Accepted | Invalid | Money in | Money out | Net cash movement |
|---|---:|---:|---:|---:|---:|
| Personal 115 | 115 | 0 | $16,127.75 | $13,959.51 | $2,168.24 |
| Business 64 | 64 | 0 | $38,100.00 | $23,028.96 | $15,071.04 |

**Known limitations:** Intent routing is bounded and may not interpret all natural-language requests; unexpected wording requires additional evaluation. No representative held-out benchmark establishes general categorization or free-form assistant accuracy. Full Windows regression, final student approval, recorded MP4, and GitHub publication are separate release tasks.

## Submission files

- `docs/FN_Report_MonephaMitchell_IAS_ITAI2376.pdf` — updated 7-page technical report.
- `docs/FN_Proposal_MonephaMitchell_IAS_ITAI2376.pdf` — previous proposal draft, review for course instructions.
- `docs/IAS_CAPSTONE_FINAL_CHECKLIST.md` — remaining submission and video actions.
- `docs/IAS_V6_DEMONSTRATION_SCRIPT.md` — initial recording outline.

**Author:** Monepha Mitchell. All published examples should use fictional transactions. No automated payments or automatic tax filing are implemented.
