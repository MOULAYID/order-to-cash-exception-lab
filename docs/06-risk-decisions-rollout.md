# Decision log, risks, change & rollout

| Decision | Rationale | Alternatives | Owner/status |
|---|---|---|---|
| DEC01 DuckDB + stdlib HTTP + browser JS | Simple local stack | PostgreSQL, Power BI, hosted platform | Architect / implemented |
| DEC02 Synthetic-only data + separate labels; fixed date | Reproducible privacy-safe case | public dataset lacking O2C grain | BA / implemented |
| DEC03 Aggregate facts before joining, whole-order product membership | Prevent fanout | join raw child records | Data lead / implemented |
| DEC04 Candidate duplicate exact signature and deterministic first ID | Independent detector | source flag only; arbitrary delete | Billing / implemented; manual confirmation in reality |
| DEC05 Cohort dates and fixed snapshot decoupled; DSO separate 90-day book | Clarity | ambiguous period | Finance / implemented |
| DEC06 Case version/notes append; source immutable | No commercial mutation | fake posting/corrections | PO / implemented |
| DEC07 Avoid ML/AI | Deterministic evidence sufficient | paid black-box triage | PO / implemented |
| DEC08 Projected cost only | No actual realized saving | exposure-as-recovery | Sponsor / proposed |
| DEC09 Pilot-first | Limit rollout risk | immediate ERP changes | COO / proposed |

## Risk register

Probability and impact Low/Medium/High; fictional owners.
| Risk | P/I | Mitigation / trigger | Owner |
|---|---|---|---|
| Duplicate signature suppresses legitimate installment | M/H | review candidate, include contract/period/currency in production; false positives >0 triggers hold | Billing |
| Missing POD mistaken for actual delay | H/H | label unconfirmed; completeness KPI; investigate evidence, not blame | Logistics |
| Age/cohort censoring misleads comparisons | H/M | same snapshot, matured denominator; pilot comparable windows | BA |
| Product membership overlap | M/M | display whole order, never sum product cuts | Data |
| Payment allocation/source drift | M/H | conservation and source ledger tie-out; investigate credit timing | Finance |
| Modeled cost overstated, seasonality | H/H | actual time study; sensitivity; no presumed recovered cash | Sponsor |
| Staff bypass workflow | M/M | co-design, training, owner leads, weekly audit | Operations |
| Local single operator, no auth/backups | H/H | loopback only; no sharing; security design before pilot | IT |
| ERP stale event/keys | M/H | source contracts, idempotency, watermark and quarantine | Data |
| Resolution status misread as actual correction | M/H | case status separate, confirm commercial source updates | PO |

## Rollout and change plan (future)

| Phase | Deliverable, owner | Entry / exit | Rollback or stop |
|---|---|---|---|
| 0 Discover (week 0) | BA: real stakeholder validation, source contract, baseline/time study | Sponsor scope & owners; approved definitions | no integration |
| 1 Shadow (weeks 1–2) | Data/Finance: read-only daily extract & reconciliation | permission review, key quality, reconciled ledger; no operational actions | disable feed, retain logs |
| 2 Pilot (weeks 3–6) | Logistics/Billing: W2 matched cohort; duplicate review in shadow; case ownership | training; sample UAT; compare maturity/volume and product mix; no critical missed invoice | revert to manual queue |
| 3 Evaluate (week 7) | COO + BA: evidence review | prevention, actual handling time, false positives, OTIF/accuracy/DSO, guardrails and cost | extend pilot or stop |
| 4 Expand (after approval) | IT + Ops: RBAC, backup, privacy/security, load/performance and integration acceptance | real sign-off, escalation SLA, support contract | disable new control, restore prior process |

Training: 30-min role-based guide (find, inspect, assign, note, escalate, close); practice on fictional queue; leads champion adoption, operations runs daily 10-min stand-up; weekly review; feedback channel, issue log, owners and deadlines. Adoption measures: proportion assigned within 1 business day, note completeness, stale cases, weekly active users, spreadsheet usage. These require real data/clock; NOT measured in static seed.

Pilot evaluation: use prospective original promise and same follow-up horizon, matched customer/product/warehouse/volume or staggered comparison; report denominator, pre/post difference with uncertainty, distinguish changes in case capture from genuine prevention. Targets aspirational; check false-positive block rate, canceled order rate, complaint rate, finance reconciliation. No rollout without approved evidence and security review.

**BA rationale:** decision log records trade-offs; risk register gives escalation triggers; change and rollout plan protects operations and creates ownership, adoption and measurement gates. Prototype is not permission to change operational systems.
