# IAS V6.2 — Agent Capability and Capstone Readiness Assessment

**Student:** Monepha Mitchell  
**Project:** Immaculate Automation Solutions (IAS), ITAI 2376  
**Candidate designation:** IAS V6.2 — Human-Supervised Process Automation Agent  
**Evidence date:** November 22, 2026  
**Demo data:** Fictional. Do not publish secrets or real personal or client financial records.

## Agent description (what is implemented)

IAS is a **bounded, human-supervised process automation agent**, not an unrestricted autonomous financial agent. Its intent router recognizes supported financial tasks and constructs an executable plan. The coordinator then invokes real calculation, categorization, verification and review tools, records a step-by-step audit, stops on failures, and proposes user-controlled UI actions (for example, opening Reports). Optional OpenAI tool calling can select a bounded workflow; the built-in supported workflows work without an API key or transmitting financial records.

Supported user goals:

1. Verify and explain financial health / cash movement, with category breakdown.
2. Review and explain flagged or exceptional transactions.
3. Prepare a report using verified totals, categories, and review items; the user chooses whether to download.
4. Compare expenses against an existing approved **monthly** budget when the analysis covers exactly one month. IAS will not present a multi-month vs. one-month comparison as accurate.

The batch import agent likewise logs real pipeline processing, independent reconciliation of accepted-row totals, category breakdown, and next-action decisions. Proposed reminders and category corrections still require confirmation. Personal and Business conversations are cleared when switching workspaces to prevent carrying over previous chats.

**Not implemented / not claimed:** open-ended general autonomous planning, unrestricted third-party actions, payments, bank connections, tax filing, automatic tax-deductibility determination, production-grade secure multiuser infrastructure, verified factual accuracy of optional model-generated free-form answers, or automatic PDF downloading without user action.

## Measured test results

| Measure | Observed result | Interpretation |
|---|---:|---|
| Automated tests for V6.2 | 62/62 pass (100% passing on this suite) | Software regression performance on defined test cases; **not 100% AI accuracy** |
| Fictional Personal demo | 115/115 accepted, 0 invalid | Import validity for this dataset; net cash movement $2,168.24 |
| Fictional Business demo | 64/64 accepted, 0 invalid | Import validity for this dataset; cash received $38,100.00, paid $23,028.96, net $15,071.04 |
| Agent execution tests | Run/plan/verification/approval/failure/isolation paths pass | Demonstrates bounded workflow and safe stop behavior |
| General-language intent recognition | 8 fixed representative phrase tests pass | Small design-specific sample; no statistically meaningful population estimate |
| Cross-workspace protection | Tests pass | No evidence of cross-workspace summary use in tested paths |
| Independent categorization accuracy | **Not measured on representative labeled holdout data** | Cannot assign a defensible overall classifier accuracy |
| Optional OpenAI answer accuracy | **Not measured** | Requires labeled question set, human grading, and error analysis |
| Windows full UI and video demonstration | **Not performed in this environment** | Still requires user acceptance |

An earlier eight-example feedback-memory check improved from 62.5% before corrections to 100% after approved corrections on those same examples. That is *not* a valid estimate of generalization or unseen-data accuracy.

## Assignment-condition mapping

| Requirement | Evidence | Assessment |
|---|---|---|
| Project option: process automation agent | Imports, categorizes, reconciles, flags, proposes next actions | Implemented within bounded scope |
| Input, memory, reasoning, output | CSV/XLSX and chat; local SQLite; plan and tool router; dashboards/reports | Implemented |
| Established agent pattern | Explicit planning-then-execution, execution audit, verified stop/error paths | Implemented, bounded |
| Two or more tools | Pandas/OpenPyXL document processing; calculation modules; optional OpenAI API; ReportLab exports | Implemented; final demonstration must explain selection/failures |
| Feedback or RL concept | User-approved category corrections stored and reused | Implemented feedback mechanism, **not RL training** |
| Safety | Input validation, scoped tools, opt-in sharing, approvals, fallback, credential screening | Implemented basic safeguards; **not a security certification** |
| Well-organized source, requirements, README, safe configuration | Included in ZIP | Prepared; review GitHub before publishing |
| 5–7 page report | Updated 7-page report included | Draft; human review required |
| 3–5 minute demonstration video | Video outline/script included | **Not recorded — outstanding requirement** |
| GitHub publication | Instructions and README draft included | **Not published — outstanding** |
| Final live UI acceptance | Windows demo not run in this environment | **Outstanding** |
| Assignment dates/group naming | Source assignment has conflicting historical dates; user works individually | Confirm instructor's current requirements |

## Completeness / accuracy verdict

- **Implementation:** The defined agent architecture and major coursework concepts have direct code and test evidence. This is a viable **bounded agent capstone**, not just a chatbot.
- **Submission completeness:** **Not yet 100%**, because the recorded MP4, user UI acceptance, final report sign-off, and repository publication are outstanding.
- **Test-suite pass rate:** **100% (62 of 62 tests)**. This is not a predictive score for actual users or a grade.
- **Overall AI/model accuracy:** **Unknown / not measurable from available evidence**. Requires a pre-labeled held-out dataset and evaluated assistant requests to calculate meaningful accuracy, precision, recall, and failure rates.
- **Expected academic grade:** Cannot be determined without your instructor's evaluation.

## Final testing workflow to record

1. Launch clean IAS, select Personal, finish profile.
2. Import fictional Personal demo; confirm 115 accepted and $2,168.24 net cash movement.
3. Ask “How are my finances looking?” and “Identify transactions needing review.” Expand **Agent action log**.
4. Ask “Prepare a financial report.” Verify the multi-step log and click **Open Reports** yourself; inspect PDF and XLSX.
5. Go to Review & Corrections; approve one fictional category correction and re-run.
6. Switch Business, import 64-row business demo; confirm $38,100.00 received, $23,028.96 paid, $15,071.04 net. Ask the same question; make sure Personal figures are absent.
7. Try budget comparison with three months (should stop with a single-month explanation), then test with an approved one-month budget and one-month dataset.
8. Confirm opt-in OpenAI financial sharing remains off by default, and requests for secrets/falsified records are rejected.
9. Record the real 3–5 minute demonstration and update your GitHub README and final report after visual acceptance.
