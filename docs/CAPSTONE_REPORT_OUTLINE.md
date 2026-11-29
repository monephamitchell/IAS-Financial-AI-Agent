# ITAI 2376 Capstone Report Outline — IAS

**Author:** Monepha Mitchell  
**Team:** Individual Project  
**Project type:** Process Automation Agent

## 1. Problem and objectives

Everyday and small-business spreadsheets are often inconsistent and require manual categorization, validation and financial summaries. IAS aims to help users organize records without automating sensitive financial actions.

## 2. Architecture

Input (CSV/XLSX + optional natural language) → planned processing workflow (`agent_workflow.py`) → validation/categorization (`core.py`) → memory (`storage.py`) → output (dashboard, PDF/XLSX/CSV) → human review and correction. OpenAI tool-calling is optional and is separate from financial calculations. Do not equate feedback rules with neural-network retraining.

## 3. Tools and safety

Document pandas for spreadsheet processing, Python functions for calculations, OpenAI Responses API for read-only questions and proposed actions, SQLite for local state, and PDF/Excel generators for reporting. Only explicitly approved category corrections and budgets persist. No payments or bank connections. Financial-data disclosure to the API is opt-in.

## 4. Evaluation results

Automated tests: 23 passed in developer environment. Personal fictional demo: 115 accepted, 0 invalid, 0 duplicates, $16,127.75 in, $13,959.51 out, $2,168.24 net. Business fictional demo: 39 accepted, $9,989.61 in, $9,532.25 out, $457.36 net. Capture Windows visual and user acceptance tests before publishing final conclusions.

## 5. Challenges and solutions

Excel datetime parsing, category ambiguity, API-credit exhaustion, Streamlit profile widget state management, and preserving separate profile data were practical implementation issues. Discuss the mitigation and limitations honestly.

## 6. Lessons learned and limitations

Distinguish cash movement from accounting income/profit. Feedback memory is not deep RL. A local prototype does not provide production-grade authentication, bank security or encrypted storage. The AI agent must not autonomously change financial data.

## 7. Future work

Multi-user secure storage, more advanced planning/agent tools, robust budget comparisons by accounting period, accessible browser UI testing, and verified external data connectors if authorized.

*This is a report outline, not a finished 5–7-page submitted PDF.*
