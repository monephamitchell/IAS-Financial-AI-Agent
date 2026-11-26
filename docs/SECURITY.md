# Security and Privacy

IAS V6.5 is a **local educational/prototype application**, not a production financial service.

- Never commit `.streamlit/secrets.toml`, `.env`, API keys, passwords, real bank statements, personal transaction files, or local saved analyses.
- The included example credentials file is a placeholder only. Configure real keys privately on your local machine.
- Only fictional transaction datasets and demo report outputs are included in this portfolio repository.
- The core calculations and bounded agent tools can run locally. Financial-data sharing with an external language-model API is opt-in.
- The system requires user approval for protected changes or report generation; test these safeguards before any deployment.
- Do not treat tax recordkeeping as tax advice or filing. Validate outputs independently.
- Additional authentication, authorization, threat modeling, and independent evaluation would be necessary for a hosted product.
