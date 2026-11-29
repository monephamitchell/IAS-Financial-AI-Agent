# IAS V6.2 — Bounded Agent Upgrade

This release builds on the V6.1 pilot. It adds `IAS/src/agent_orchestrator.py` (supported-goal selection, explicit tool plan, real executions, independent financial reconciliation, exception handling, report approval), upgrades `agent_workflow.py` to record real tool stages, exposes `run_financial_workflow` to the optional OpenAI tool interface, and makes locally executed agent steps visible in Ask IAS's **Agent action log**.

It fixes the business question variant `How are my business finances looking?`, resets conversation history on workspace switch, and refuses misleading monthly budget comparisons across multi-month uploads. The financial-analysis engine and human approval controls remain in place. No key, private financial file, or cloud credentials are included.

Test command: `python -m pytest IAS/tests -q` — **62 passed**.

These updates do **not** grant IAS autonomous power to make payments, file taxes, or perform new external actions. General NLP accuracy, UI appearance in Windows, and public deployment remain unverified.
