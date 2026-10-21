# Risk Register

| ID | Risk | Probability | Impact | Current mitigation | Residual action |
| --- | --- | --- | --- | --- | --- |
| R-01 | Poor source quality | Medium | Medium | Synthetic curated samples and empty/no-text rejection | Add approved source-quality review |
| R-02 | Scanned PDF | Medium | Medium | No-text detection; OCR excluded | Add OCR only after approval |
| R-03 | Weak Arabic retrieval | Medium | High | Multilingual embeddings and bilingual evaluation | Expand Arabic benchmark |
| R-04 | Incorrect metadata | Medium | High | Validated upload fields and filtered retrieval | Add independent admin review |
| R-05 | Cross-tenant leakage | Low | Critical | SQL filters, RLS, and isolation tests | Production penetration test |
| R-06 | Prompt injection | Medium | High | Grounding rules, output checks, security tests | Expand adversarial corpus |
| R-07 | Local dependency outage | Medium | Medium | Readiness and safe failures | Production redundancy design |
| R-08 | Slow generation | Medium | Medium | Local timing measurement and bounded evidence | Hardware-specific tuning |
| R-09 | Incorrect citation | Medium | High | Citations built from retrieved records | Human evaluation expansion |
| R-10 | Secret exposure | Low | Critical | Ignored local files and CI checks | Approved secret manager |
| R-11 | Scope expansion | High | Medium | Optional features explicitly excluded | Supervisor change control |
| R-12 | Incomplete external sign-off | Medium | Medium | Honest acceptance checklist | Reviewer signatures required |
