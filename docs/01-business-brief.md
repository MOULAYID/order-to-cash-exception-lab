# Business brief & scope

**Status:** simulation / proposed solution · **Sponsor:** fictional COO · **Baseline:** 1 Jan–30 Sep 2026; snapshot 30 Sep 2026. EUR excluding VAT. No client engagement or realized savings.

## Executive summary and problem statement

Flowline Distribution is a fictional B2B distributor of industrial, electrical and maintenance supplies. The order desk receives orders, three warehouses dispatch them, billing issues credit invoices, and credit control reconciles remittances. Disconnected stage records, spreadsheet triage and inconsistent ownership make delivery, billing and collections delays difficult to distinguish. Management needs one operational view that identifies service failures, financial exposure and workload, then routes cases without treating duplicate billing as extra revenue. This MVP provides a snapshot-based exception control tower with auditable metrics and a simulated case lifecycle.

## Objectives and gates (proposed, not achieved)

| ID | Outcome / pilot gate | Owner |
|---|---|---|
| O1 | Improve due-order OTIF from 71.03% toward ≥95%; fill ≥98%; complete-delivery mean ≤6d | Logistics |
| O2 | Canonical invoice accuracy from 91.57% toward ≥99%; prevent candidate duplicate release; first-pass ≥98% | Billing |
| O3 | Reduce overdue receivables and 90-day DSO (81.51d baseline) toward ≤60d without write-offs | Credit control |
| O4 | 100% of simulated cases have type, age, severity, owner, evidence and next action; 100% changes recorded; reduce modeled handling cost ≥25% in matched pilot | Operations |
| O5 | Trusted measures: reproducible seed, reconciled values, weighted definitions, no failed critical UAT before pilot | Data lead |

## Scope, exclusions, constraints and assumptions

- In: order header/line, fulfillment, invoices/credits, payment allocation, disputes, detection and triage, delivery service KPIs, receivables, static snapshot, business case.
- Out: live ERP integration, automated payment collection, communication, inventory reservation engine, tax, shipping cost accounting, real credit notes, PII, prediction, production deployment. Resolving a case records work; it does not change commercial facts.
- Constraints: local laptop, open-source tools, one operator/server, ≤367-day cohort filter, single snapshot and currency.
- Assumptions: order line is contracted demand; canonical invoice credit sales; payment allocations are authoritative; source due date governs aging; one canonical invoice per order in seed (future multiple invoices need stronger matching rules); delivery null is unconfirmed; date-level events only; targets illustrative. Invoice before delivery is permitted in simulation.
- Dependencies: Finance signs off definitions; warehouse confirms milestone and stock-event semantics; owner accepts workflow; data steward supplies export contracts and cut-off.

## Stakeholder map and RACI

| Stakeholder | Influence / impact | Need / engagement |
|---|---|---|
| COO / sponsor | High / high | Weekly scorecard, approve pilot and trade-offs |
| Logistics lead | High / high | Daily delivery queue, warehouse insight |
| Billing lead | High / high | Prevent duplicate/incorrect invoices; approve controls |
| Credit control | High / high | Aging, remittance reconciliation, disputes |
| Order desk | Medium / high | Accurate promise dates and triage handoff |
| Warehouse staff | Medium / high | Practical event capture, workload feedback |
| Finance controller | High / high | AR/DSO and valuation definitions |
| Data/IT lead | High / medium | Export contract, permissions, quality |
| Customer service | Medium / high | Status visibility; no contact in MVP |
| BA/PO | High / high | Facilitate workshops, backlog, traceability, UAT |

R=responsible, A=accountable (one per activity), C=consulted, I=informed.

| Activity | COO | BA/PO | Logistics | Billing | Credit | Finance | Data/IT |
|---|---|---|---|---|---|---|---|
| Approve objectives & scope | A | R | C | C | C | C | I |
| Define process and rules | I | A/R | R | R | R | C | C |
| Approve financial definitions | I | R | C | C | R | A | C |
| Build & reconcile pipeline | I | C | C | C | C | C | A/R |
| Execute service UAT | I | R | A | C | I | I | C |
| Execute billing controls UAT | I | R | I | A | C | C | C |
| Validate collections | I | R | I | C | A | C | C |
| Pilot go/no-go | A | R | C | C | C | C | C |

**BA rationale:** the executive brief creates a shared problem boundary; scope prevents dashboard creep; targets create acceptance gates; stakeholder map and RACI avoid approval ambiguity. Sponsor can approve a limited pilot rather than assume production readiness.
