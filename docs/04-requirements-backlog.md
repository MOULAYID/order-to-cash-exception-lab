# Requirements, rules and prioritized backlog

| ID | Requirement | MoSCoW | Decision / acceptance boundary |
|---|---|---|---|
| FR01 | Generate typed, repeatable synthetic exports, retain raw and quality audit. | Must | Preserve evidence; no conflicting key admitted. |
| FR02 | Calculate order/line and invoice facts without join multiplication. | Must | Reconcile canonical cash and sales; null delivery not delivered. |
| FR03 | Filter by cohort date, warehouse, customer, product; compare previous equal-length cohort; drill down. | Must | Product filter selects whole orders containing selected product. |
| FR04 | Detect nine order/type exceptions from observable records, provide severity, age, owner, next action and exposure. | Must | Ground truth excluded; duplicate candidates reviewed. |
| FR05 | Queue search/type/severity/status; assign, investigate, escalate, resolve/reopen; append history. | Must | No unauthorized stage jumps or stale versions; no production action. |
| FR06 | Show aging, canonical AR, sales, accuracy, DSO and valuation basis. | Must | Fixed snapshot DSO independent of order dates. |
| FR07 | Compare warehouse/product/customer rates and Pareto, stage timing. | Must | Evidence for hypotheses, never causation claim. |
| FR08 | Scenario inputs, annualized avoidance, net benefit, payback. | Should | Clearly labeled projections; 0% prevention shows negative cost. |
| FR09 | Capture original promise history and prospective control gates in ERP. | Could | Future integration only; not implemented. |
| NFR01 | Local install with pinned DB dependency, deterministic seed and documented reset. | Must | Rebuild with Python 3.12; no paid services. |
| NFR02 | Safe local processing, parameterized filters, input whitelist, escaped UI, synthetic data. | Must | HTTP loopback; no live email/bank operations. Not production security. |
| NFR03 | Responsive, keyboard focus, semantics and empty/error states. | Must | Desktop/mobile browser acceptance; accessibility not certified. |
| NFR04 | Traceable data/KPIs and automated testing. | Must | 100% label match for seed; test against hand-calculated fixture. |
| NFR05 | Performance target: dashboard response ≤3s for 1,500 orders on dev machine; queue pagination (12). | Should | Record benchmark; machine-specific, no load certification. |
| NFR06 | Multi-user access, role authorization, backup, formal privacy/security controls. | Won't (MVP) | Required before production; no exposure of local service. |

## Business rules

BR01 unique source record keys, exact duplicates removed, conflicting keys fail. BR02 shipment actual ≤cut-off, null excluded, invalid chronology/quantity quarantined, capped fill at line. BR03 order equals fully delivered if every line complete; cancellation excluded from service populations but kept in exception count. BR04 delivery SLA due promise ≤cut-off, on-time in full if all units delivered by promise. BR05 invoice amounts quantity × unit price, contracted net price rounded to 2 decimals; duplicate signature same order/date/due and identical line payload, canonical lexicographically first. Review candidates before real suppression. BR06 credited net sales, independently aggregated allocated payments, nonnegative AR, due equal cut-off current. BR07 no cross-case exposure total; risk is per-order maximum of remaining order value and open-dispute AR. BR08 date cohort uses order date, fixed snapshot for all observations; DSO uses fixed trailing 90 days credit sales independent of order date. BR09 queue case key order/type; age from observable stage proxy; workflow statuses separate from detector, note/team mandatory, optimistic version. BR10 case types co-exist, not mutually exclusive. BR11 booked margin proxy uses full planned order cost on canonical invoiced orders; not statutory accounting profit. BR12 null denominator yields undefined (—), not zero. BR13 scenario annualization = selected cost × 365 / days; no recovery benefit.

## Backlog (epics, stories and Given/When/Then)

| Story | Epic / priority | User story | Given / When / Then |
|---|---|---|---|
| US01 | E1 Data / Must | As steward I want deterministic exports. | Given seed 260930, when generated twice, then source CSV hashes match; duplicate key and invalid records audited. |
| US02 | E1 Data / Must | As analyst I want order and invoice grain. | Given split shipments and payments, when facts built, then each order counted once and allocation totals equal remittance. |
| US03 | E2 Service / Must | As logistics lead I want weighted OTIF and fill. | Given 3 due orders, one on time, when summarized, then OTIF 33.33%, fill 83.33%. |
| US04 | E2 Service / Must | As COO I want filters and comparison. | Given warehouse W2, when applied, then only W2 cohort shown; reset restores baseline; empty filters show no records. |
| US05 | E3 Billing / Must | As controller I want candidate duplicate excluded. | Given two identical invoice documents, when canonical facts aggregate, then duplicate exposure visible but revenue counts once. |
| US06 | E3 Cash / Must | As credit controller I want aging and DSO. | Given due-date equals cut-off, when aging, then Current; fixture AR €112, DSO 45.41d. |
| US07 | E4 Queue / Must | As case owner I want prioritized evidence. | Given rules, when queue opens, then severity, age, owner, next action, source detail shown; searchable. |
| US08 | E4 Queue / Must | As lead I want auditable resolution. | Given New issue, when assign → investigate → escalate → resolve, then 4 history entries survive reopening; stale writes rejected. |
| US09 | E5 Insight / Must | As BA I want hypothesis evidence. | Given warehouse cohorts, when compared, then counts and weighted rates shown; no causal claim. |
| US10 | E5 Scenario / Should | As sponsor I want sensitivity. | Given 0% prevention and €8k + €4k costs, when calculating, then net −€12k, no payback. |
| US11 | E6 Controls / Should | As billing lead I want a pre-release control design. | Given matched invoice signature, when proposed production control evaluates, then review required; ERP implementation deferred. |
| US12 | E6 Adoption / Must | As tester I want traceability and accessible demo. | Given quickstart, when tests run, then fixture and reproducibility tests show exact results; UI keyboard focus and mobile layout available. |

**BA rationale:** requirements convert needs to unambiguous behaviors and quality constraints; rules settle ambiguity; MoSCoW protects MVP; testable stories enable PO prioritization and UAT. FR09/NFR06 explicitly future.
