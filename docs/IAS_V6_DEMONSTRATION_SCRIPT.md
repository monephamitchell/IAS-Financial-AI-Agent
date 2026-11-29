# IAS V6.2 Capstone — 3–5 Minute Live Demonstration Script

**Course:** ITAI 2376  
**Student:** Monepha Mitchell  
**Group designation:** IAS Individual Project  
**Project option:** Process Automation Agent

**IMPORTANT:** Record the actual V6.2 application running locally on your computer. This file is a script, **not** the required video. Use only fictional data and keep API keys, local folders with confidential information, and personal financial files offscreen.

| Segment | Duration | Record / demonstrate | Narration (suggested) |
|---|---:|---|---|
| 1. Opening | 0:00–0:25 | Welcome screen; credit slide with full name and project | “I'm Monepha Mitchell. This is Immaculate Automation Solutions, my ITAI 2376 Process Automation Agent project. IAS automates financial spreadsheet cleanup and reporting while keeping important decisions under user approval.” |
| 2. Profile and agent flow | 0:25–0:55 | Choose Personal; show profile and landing dashboard | “Users choose Personal or Business and create an independent financial workspace. The system follows a planning-then-execution flow: validate input, categorize transactions, assess exceptions, and prepare results.” |
| 3. Data processing | 0:55–1:45 | Load `IAS_Personal_Demo_115.xlsx` using Start Analysis | “This fictional file contains 115 rows. IAS validates dates, descriptions and signed amounts. We expect 115 accepted records, no invalid rows, $16,127.75 in, $13,959.51 out and $2,168.24 net cash movement. These are cash movements, not audited income.” |
| 4. Review and feedback | 1:45–2:20 | Open Review & Corrections; correct a non-sensitive Uncategorized transaction, approve and save | “Ambiguous items enter a review queue. An approved correction is stored in local memory and can be reused when that description appears again. This demonstrates feedback-based improvement, not full reinforcement learning.” |
| 5. Budget, reports, tax records | 2:20–3:15 | Show Budget Planner; save fictional amount; PDF and Excel Reports; briefly open Tax Center | “IAS provides user-approved budgets, branded downloadable reports, and a Texas Tax Center for record organization. It does not calculate final tax liability or file returns.” |
| 6. Business separation | 3:15–3:40 | Switch to Business; load `IAS_Business_Demo_64_Compatible.xlsx`; show distinct dashboard | “Business data stays separate from Personal data. The Business demo has 64 accepted transactions and a net cash movement of $15,071.04.” |
| 7. Agent and safety | 3:40–4:10 | Open Ask IAS; show guided help, optionally one short API question if configured | “Ask IAS can explain features and summarize validated financial results with user permission. Its process agent builds a visible plan, invokes real read-only financial tools, verifies totals, and stops if the inputs are inconsistent. Demonstrate **Prepare a financial report** and expand **Agent action log**; then manually approve opening Reports. Its tools retrieve actual totals. Reminders and category changes require explicit approval. If API access is unavailable, guided help remains available.” |
| 8. Closing | 4:10–4:30 | Code/repo README, tests, conclusion | “IAS is a local prototype, not production accounting software. Its automated regression suite passes 62 tests. My next steps include browser acceptance, improved security, accessibility, and more advanced agent planning.” |

## Before recording

- Confirm the latest `IAS V6.2` version text in the sidebar.
- Check the full greeting, white sidebar inputs with dark text, the readable category horizontal bar chart, and collapsed dashboard Ask IAS panel.
- Run `PYTHONPATH=IAS/src python -m pytest IAS/tests -q` from the `IAS_Pilot` folder, or use the Windows equivalent described in README.
- Use a clean local profile or a backup copy of saved data; do not delete user records.
- Record the entire workflow, not just mockup screenshots.
- Add opening credits with full name and IAS group designation.
- Save as `FN_Demo_MonephaMitchell_IAS_ITAI2376.mp4`, approximately 3–5 minutes.
- Verify the required deadline and individual-work naming with the current Canvas instructions; the supplied rubric contains conflicting dates.

### Required agent-specific capture

After loading Business data, open Ask IAS and type **How are my business finances looking?** Verify $38,100 received and $23,028.96 paid. Then type **Prepare a financial report** and expand **Agent action log** to show the sequence `verify_summary`, `category_breakdown`, `review_details`, `report_navigation`. Click **Open Reports** (requires user action). This is the clearest demonstration that IAS is more than a chatbot.
