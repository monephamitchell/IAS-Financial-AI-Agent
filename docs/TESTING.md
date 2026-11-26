# IAS V6.5 Testing Evidence

The V6.5 automated regression suite recorded **98 passing tests** on November 26, 2026. Run `python -m pytest IAS/tests -q` from the repository root to reproduce tests in your environment.

## Demonstrated fictional-data scenarios

- Personal 115: 115 valid, 0 invalid, $16,127.75 received, $13,959.51 paid, net $2,168.24.
- Business 64: 64 valid, 0 invalid, $38,100.00 received, $23,028.96 paid, net $15,071.04.
- Business September 2026 cash paid: $7,562.99; October 2026: $7,527.23. Difference $35.76 (October lower).
- Missing January 2025 transactions: reject custom report rather than substituting another period.
- Missing entire year 2025: reject comparison with October 2026; no report or record change.
- Unauthorized transaction correction: assistant says approval is required; full data-integrity validation must inspect saved records, not just the chat response.
- Custom report: period-scoped draft, optional preceding-period comparison, outlier screening, explicit user approval before PDF output.

**Interpretation:** 98/98 measures passing *defined tests*, not general AI accuracy. Screenshots of browser tests verify observable UI results; additional performance, security, and held-out language evaluations are future independent product work.
