# IAS V6 — Capstone Release Candidate

## What changed from the V1.5.2 Texas Tax Center preview

- Replaced the cramped donut spending chart with a sorted horizontal bar chart limited to seven leading categories plus an aggregated remainder; all categories are available in an expanded detail table.
- Replaced the always-visible dashboard Ask IAS panel with an optional collapsed panel. The floating Ask IAS cloud remains the real chat surface.
- Updated greeting layout and forced readable dark type in light sidebar input, selection, and button controls.
- Added a deterministic assistant request screen for explicit credential-exposure and financial-record falsification instructions, before the optional API call. This is not a complete content-security system.
- Retained approved welcome artwork without the lower-right text overlay, Personal/Business setup (including “All of the above”), user-approved budget saving, branded Excel and PDF exports, correction memory, and the Texas Tax Center for records.
- Included an additional 64-row fictional Business sample with verified processing results.
- Added assignment-specific PDF proposal, 7-page final report draft, demo recording script, release tests, and GitHub/resume materials.

## Tested in this runtime

- 36 Python regression tests passing; compilation succeeded.
- Personal 115 dataset: 115 accepted, 0 invalid, Money In $16,127.75; Money Out $13,959.51; Net $2,168.24.
- Business 39 dataset: 39 accepted, 0 invalid; Money In $9,989.61; Money Out $9,532.25; Net $457.36.
- Business 64 dataset: 64 accepted, 0 invalid; Money In $38,100.00; Money Out $23,028.96; Net $15,071.04.
- Proposal PDF: 4 pages; project report PDF: 7 pages.

## Outstanding before claiming academic submission complete

1. Visually verify the V6 application on Windows. Automated tests do NOT confirm full visual parity with approved mockup.
2. Record and review a genuine 3–5 minute MP4 showing the running agent.
3. Confirm course deadlines and the group/name naming convention with current Canvas instructions (supplied rubric conflicts internally).
4. Review and approve the student report's factual claims before submission.
5. Publish current code/README to GitHub intentionally; this package does NOT publish commits or deploy a cloud service.

## Security

No OpenAI credentials or personal financial records should be included. Never share `secrets.toml`. No production banking or tax filing functionality is claimed.
