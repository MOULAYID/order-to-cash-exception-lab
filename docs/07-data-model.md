# Data model & dictionary

## Reproducible source design

All names, identifiers, amounts, dates and events are original fictional data (no public dataset). Seed 260930, 1,500 orders across Jan–Sep 2026; snapshot 2026-09-30; 80 fictional accounts, 36 products, 6 suppliers, 3 warehouses, 6 locations. Order quantities 2–30 per line; 1–3 lines, EUR price/cost, discounts 0–10%, terms 30/45/60 days, promised 4–9 days after order. Stockout is intentionally more likely at W2 (19% vs 6.5% before exclusions); delay conditional on stockout or independent 12%; cancel 2.5%, missing first shipment 3.5%, partial first shipment 5.5%, independent price/qty/duplicate injection 5.5%/3.5%/2.5% (conditional on acceptance, invoice exists before cut-off). Payment modes: full 65%, split 18%, partial 10%, none 7%; actual allocations only before cut-off. Frequencies are generation probabilities, not observed percentages; exceptions can overlap and cut-off censors recent orders. Dates in future are planned/unconfirmed, not future facts.

Ground truth is generated at injection from intended exception mechanism and cut-off, with order/type expected pairs. Detectors use observable clean business records (including inventory events), not truth. Truth is synthetic validation, not a guarantee of sensitivity/specificity in real data; exact repeated invoice signature is candidate, not confirmed fraud. Source duplicate_of is provenance only; matching derives its own candidate link. Delivery null means missing confirmation, not necessarily physically undelivered.

Raw CSV → typed raw tables → clean tables (exact row dedup; conflicting key rejects build) + quarantine → independent views → KPI/queue API. Invalid shipment date / quantity (nonpositive or >10,000) quarantined; quantity upper bound is fictional domain guard, not universal. Missing actual preserved; outlier valid commercial prices retained, no silent imputation. Grain-specific FK relationships validated in tests; no database-enforced FK constraints in demo. Dates are calendar dates with no timezone, durations elapsed days, not labor hours. No tax/FX or opening AR. Invoice credits are post-issued corrections; credit/revenue timing simplified. No payments allocated to duplicate documents in seed; future need manual reconciliation. Credit net cannot be negative in seed; overpayments not modeled. Static snapshot means no historical as-of reconstruction or after-cutoff future actuals.

~~~mermaid
erDiagram
 LOCATIONS ||--o{ CUSTOMERS : hosts
 LOCATIONS ||--o{ WAREHOUSES : hosts
 SUPPLIERS ||--o{ PRODUCTS : supplies
 CUSTOMERS ||--o{ ORDERS : places
 WAREHOUSES ||--o{ ORDERS : fulfills
 ORDERS ||--|{ ORDER_LINES : contains
 PRODUCTS ||--o{ ORDER_LINES : ordered
 ORDER_LINES ||--o{ SHIPMENTS : fulfilled_in
 ORDERS ||--o{ INVOICES : billed
 INVOICES ||--|{ INVOICE_LINES : contains
 ORDER_LINES ||--o{ INVOICE_LINES : refers_to
 INVOICES ||--o{ CREDITS : adjusted
 CUSTOMERS ||--o{ PAYMENTS : remits
 PAYMENTS ||--o{ ALLOCATIONS : splits
 INVOICES ||--o{ ALLOCATIONS : applied_to
 INVOICES ||--o{ DISPUTES : contested
 ORDERS ||--o{ EVENTS : emits
 ORDERS ||--o{ GROUND_TRUTH : injected
~~~

## Source dictionary

Types: IDs/text VARCHAR, date DATE (ISO 8601), quantity/terms INTEGER, prices/cost/amount DECIMAL(14,2), discount DECIMAL(5,2) fraction. ID first column PK, non-null in seed; arrows reference FK. All monetary values EUR. Detailed physical schema is the single source in [seed.py](../otc/seed.py); raw filenames match table name.

| Table / grain | Fields and semantics |
|---|---|
| customers / account | customer_id PK; name fictional display; segment size class; location_id → locations; terms_days contractual days |
| locations / city region | location_id PK; city, region geographic dimensions |
| suppliers / supplier | supplier_id PK; name fictional supplier |
| warehouses / site | warehouse_id PK; name site display; location_id → locations |
| products / SKU | product_id PK; name SKU display; category product family; supplier_id → suppliers; list_price quoted EUR/unit; unit_cost planned cost EUR/unit |
| orders / order | order_id PK; customer_id → customers; warehouse_id → warehouses; order_date entry; promised_date original commitment; status accepted/cancelled |
| order_lines / ordered item | line_id PK; order_id → orders; product_id → products; quantity contracted units; unit_price list EUR/unit; discount fraction; unit_cost planned cost/unit at entry |
| shipments / split line dispatch | shipment_id PK; line_id → order_lines; quantity shipped units; shipped_date dispatch; delivered_date actual POD, nullable if unconfirmed |
| invoices / billing document | invoice_id PK; order_id → orders; invoice_date issue; due_date credit term; duplicate_of → invoices (nullable source reference, not detector) |
| invoice_lines / billed item | invoice_line_id PK; invoice_id → invoices; line_id → order_lines; quantity billed units; unit_price billed net EUR/unit |
| credits / credit note | credit_id PK; invoice_id → invoices; credit_date issue; amount positive EUR reduction |
| payments / remittance | payment_id PK; customer_id → customers; payment_date receipt; amount positive EUR remitted |
| allocations / remittance × invoice | allocation_id PK; payment_id → payments; invoice_id → invoices; amount positive EUR applied; many-to-many bridge |
| disputes / dispute | dispute_id PK; invoice_id → invoices; opened_date; resolved_date nullable; reason source discrepancy |
| events / observed event | event_id PK; order_id → orders; event_date; event_type inventory stockout signal; detail descriptive |
| ground_truth / injected order/type pair | truth_id PK; order_id → orders; exception_type expected detection; detail injection reason; testing only |
| metadata / one build | seed integer, snapshot date, source_orders count |
| quality_audit / rule × source | source, rule, affected count, action; no personal data |
| quarantine_shipments / rejected source row | same fields as shipments, includes invalid rows |
| workflow / case | exception_id PK stable order/type; status enumerated, assignee team, note, version integer; absent = New |
| resolution_history / transition | history_id PK UUID; exception_id case key, changed_at actual local timestamp, old_status, new_status, assignee, note, version; append only through app |

## Analytical grain and joins

- line_delivery: one line after shipments GROUP BY line, sum confirmed/ontime cap in order rollup, original value/cost, first dispatch and last delivery.
- invoice_base: one document, amount/line mismatches, candidate canonical ID via same order/date/due/signature with sorted line payload. Lexicographic first used only in simulation.
- invoice_fact: one document, credits and allocation independently summed before joining, disputes summarized, AR and aging; duplicate candidates still visible but excluded from financial totals.
- order_fact: one order joining rolled-up line/invoice/event aggregates; maturity, full delivery, OTIF, date intervals, open demand, valuation, status.
- exceptions: one order/type, severity and modeled cost/exposure, assigned team/action, proxy opened date. Shortfall differentiates no shipment, unconfirmed shipment or partial confirmed delivery via action. Age: cancellation/order date, stockout event modeled order+1, delivery at promise, billing invoice issue, partial last payment, overdue due+1. History status separate; does not change commercial counts.
- cohort: whole-order membership; product can occur across orders and orders can belong to several product cohorts, never sum product rows.
- quality checks: raw exact duplicates, invalid chronology, outlier guard, nulls; tests for orphan relationships, cash allocation conservation, line/order unique grain, financial reconciliation and exact labels.
- Limitations: no versioned promise, actual labor time, VAT, inventory transaction quantities, opening balance, returns or actual measured rework costs. Noncanonical duplicate candidate recognition can miss near-duplicates or mistakenly mark legitimate identical documents. Real production requires exception-aware review.

**BA rationale:** model is a source contract, dictionary resolves grain/meaning disputes, data quality decisions protect interpretation and reconciliation. The diagram makes many-to-many relationships visible before joining.
