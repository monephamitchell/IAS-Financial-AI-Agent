# Immaculate Automation Solutions (IAS)

### Human-supervised financial automation and AI agent

**IAS** is an independently developed Python and Streamlit application for organizing financial transactions, exploring cash movement, and preparing reviewable financial reports. It provides separate **Personal** and **Business** workspaces, with an assistant that uses bounded planning and local tools to complete supported multi-step tasks while retaining user control.

IAS V6.5 also served as a completed **ITAI 2376 AI-agent capstone implementation**. IAS itself remains a separate, evolving software project.

> **Status:** Working local prototype; not a hosted, production-ready financial or tax service. Example data shown here are fictional. Cash movements are not audited income, expenses, profit, or tax liabilities.

![IAS Business dashboard displaying fictional financial records](docs/screenshots/business-dashboard-fictional.png)

## What IAS does

- **Import and validate:** Process structured CSV and XLSX transactions; separate accepted, invalid, and review-required records.
- **Analyze:** Calculate signed cash inflows, outflows, net cash movement, and spending by category; visualize trends.
- **Assist:** Answer supported financial questions using local verified totals without an OpenAI API request. Optional OpenAI conversation requires a separately configured API key and explicit financial-data sharing consent.
- **Plan and execute bounded workflows:** Route supported requests through financial checks, category breakdown, review-detail retrieval, period comparisons, and user-approved custom report generation. An **Agent Action Log** shows completed, blocked, and pending actions.
- **Validate dates and missing data:** Recognize month/year reporting requests, reject missing periods rather than silently substituting data, and avoid misleading comparisons between incompatible reporting windows.
- **Produce reports:** Prepare a custom financial report for a requested period, identify potential unusual payments using a disclosed heuristic, and require approval before generating a tailored PDF. Standard branded PDF and Excel reports are also available.
- **Learn from approved corrections:** Store user-approved category corrections for later matching; this is a feedback-memory mechanism, **not** reinforcement-learning model training.
- **Plan budgets:** Use an interactive budget workspace with separate Personal and Business data.
- **Organize tax records:** A Texas-focused Tax Center supports tagging and record organization. It does not determine deductibility, calculate final tax liability, or file taxes.

## Agent architecture

| Component | Implementation |
| --- | --- |
| Input & validation | `IAS/app.py`, `IAS/src/core.py` |
| Planning / orchestration | `IAS/src/agent_orchestrator.py`, `IAS/src/agent_workflow.py` |
| Custom financial reports | `IAS/src/agent_custom_report.py` |
| Period comparison | `IAS/src/agent_period_comparison.py` |
| Local assistant / safety | `IAS/src/local_financial_assistant.py`, `IAS/src/assistant_safety.py` |
| Saved state & feedback | `IAS/src/storage.py` and approved correction memory |
| Output / exports | `IAS/src/branded_reports.py`, `IAS/src/xlsx_reports.py` |

The agent's tool selection is **bounded to supported tasks**. It is not an unrestricted autonomous system, and sensitive changes remain user-controlled.

## Run locally

**Windows (simplest):**

1. Download or clone the repository into a local folder.
2. Open the folder containing `START_IAS_WINDOWS.bat` and run it.
3. Follow its setup instructions, then open the Streamlit URL shown (usually `http://localhost:8501`).
4. Use the fictional test data in `IAS/sample_data/` to explore Personal or Business analysis.

**Python command line:**

```bash
python -m venv .venv
# Activate the environment for your operating system
python -m pip install -r requirements.txt
python -m streamlit run IAS/app.py
```

To optionally enable OpenAI-backed conversation, place a **private** `.streamlit/secrets.toml` file on your own computer, based on `.streamlit/secrets.toml.example`. **Never commit this file or paste your key into an issue or screenshot.** Local calculations and supported workflows do not require paid API calls.

## Testing and demonstrated results

V6.5's defined regression suite: **98 passing tests** (last recorded November 26, 2026). Run locally:

```bash
python -m pytest IAS/tests -q
```

These are defined test cases, **not** a 100% measurement of real-world AI or categorization accuracy. The agent's broader language understanding and financial judgment have not been independently benchmarked.

| Fictional demo | Accepted rows | Invalid rows | Cash received | Cash paid | Net cash movement |
| --- | ---: | ---: | ---: | ---: | ---: |
| Personal 115 | 115 | 0 | $16,127.75 | $13,959.51 | $2,168.24 |
| Business 64 | 64 | 0 | $38,100.00 | $23,028.96 | $15,071.04 |

Evidence: `IAS/tests/`, `IAS/sample_data/`, and [testing notes](docs/TESTING.md). The captured screenshot shows a fictional demonstration, not actual customer records.

## Boundaries and responsible operation

IAS does not move money, modify protected records without approval, or file taxes. Users should verify automated categorizations, cash-flow reports, flagged records, and tax-related information. Financial summaries distinguish cash movement from accounting profit. See [Security and privacy](docs/SECURITY.md).

## Project milestones

- **V6.5:** Bounded agent orchestration, custom report preparation, strict reporting-period rules, two-period comparisons, financial safeguards, local/opt-in AI assistant, and polished Personal/Business workspaces.
- **Next phase (independent IAS project):** Broader request understanding and empirical accuracy evaluation, improved production deployment and security, expanded integrations, and deeper planning capabilities. These are *future product goals*, not unfinished capstone requirements.

[Release notes](docs/RELEASE_NOTES.md) · [ITAI 2376 capstone milestone](docs/CAPSTONE_MILESTONE.md)

**Developer:** Monepha Mitchell
