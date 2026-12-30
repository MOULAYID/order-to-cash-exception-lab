# KPI catalog and reporting contract

Default cohort: orders entered 1 Jul–30 Sep 2026, comparison immediately preceding equal-length cohort; both use fixed 30 Sep snapshot. Filter by warehouse/customer and product membership at order level. Earlier cohorts have longer follow-up, so differences are descriptive, not improvement estimates. Full baseline in [analysis](03-analysis-business-case.md). All observed KPIs are **computed synthetic observations** except modeled handling cost, exposure proxies and scenario projections. Amounts EUR excl. VAT. Ratios use summed numerator/summed denominator (never average percentages). Empty denominator shown as —. Days calendar, not business hours.

| ID / KPI | Numerator / definition | Denominator, granularity and time window | Unit | Illustrative target / owner | Assumptions |
|---|---|---|---|---|---|
| K01 Order count | # orders entered | none; order cohort | orders | monitor / COO | includes cancelled |
| K02 Accepted | noncancelled orders | none; order cohort | orders | monitor / Order desk | accepted status |
| K03 Order→delivery | Sum last confirmed delivery − order date on fully delivered | complete noncancelled order count; snapshot | d | ≤6 / Logistics | right-censored excluded |
| K04 OTIF / delivery SLA | # due orders whose every line full by promise | # accepted orders promised ≤ cutoff; cohort order | % | ≥95 / Logistics | open due orders fail; on-time-in-full definition |
| K05 On-time delivery | # OTIF due orders | complete due orders; cohort order | % | ≥95 / Logistics | excludes open due; different from OTIF |
| K06 Unit fill | sum min(delivered by cut-off,ordered) per due line | sum ordered units on due accepted orders; cohort line | % | ≥98 / Logistics | capped at line; not first-shipment fill |
| K07 Backlog | count accepted not fully delivered | none; order cohort at cut-off | orders | reduce / Order desk | includes not-yet-due |
| K08 Backlog age | sum cutoff − order date | backlog count; order cohort | d | ≤7 / Logistics | buckets 0–7, 8–30, 31+ |
| K09 Throughput | count fully delivered accepted orders as of cutoff | none; order cohort | orders | ↑ matched / Logistics | not deliveries occurring strictly within date range |
| K10 Dispatch wait | sum first ship − order date | orders with first ship; cohort | d | ≤2 / Warehouse | elapsed, not active/wait-labor split |
| K11 Delivery span | sum last delivery − first ship | fully delivered with dispatch; order cohort | d | ≤4 / Logistics | includes processing, transit and waits |
| K12 Exception rate | count distinct orders with ≥1 case | all cohort orders; order | % | ≤10 / Ops | cancellations included; status independent |
| K13 Exception rate by type | count orders with type | all cohort orders; order/type | % | reduce / Type owner | each type counted once/order, sum may >100% |
| K14 Severity exposure | cases by severity and modeled impact; affected orders by filter | order/type; count / cohort orders for case rate | count, EUR, % | prioritize Critical / Ops | multiple case exposures overlap |
| K15 Invoice accuracy | canonical invoices without price or quantity mismatch | canonical invoices in cohort; invoice | % | ≥99 / Billing | exact contracted net price, ordered qty; excludes duplicates |
| K16 Mismatch | canonical invoice wrong either price or qty | canonical invoices in cohort | % | ≤1 / Billing | union, not sum both flags |
| K17 First-pass accuracy | invoiced orders with no mismatch, duplicate or dispute | invoiced orders in cohort | % | ≥98 / Billing | proxy from source, not audited rework |
| K18 Canonical sales | sum billed qty × unit price − credits | none; canonical invoices, cohort | EUR | monitor / Finance | booked credit sales, not GAAP recognition |
| K19 Gross margin proxy | canonical net sales − planned order cost on invoiced orders | none (EUR); sales for margin %; order cohort | EUR, % | monitor / Finance | planned cost, timing mismatch possible |
| K20 AR | sum max(net invoice − allocated cash,0) | none; canonical invoice, cut-off | EUR | monitor / Credit | no opening balance, no unapplied cash |
| K21 Overdue AR | sum AR where due < cutoff | none; canonical invoice, cut-off | EUR | ↓ / Credit | due= cutoff Current |
| K22 Aging | sum AR partitioned current, 1–30, 31–60, 61–90, 90+ | none; invoice age days past due | EUR | reduce oldest / Credit | sum buckets = AR |
| K23 DSO | AR for all dates at cutoff ×90 | canonical net credit sales invoice dates 3 Jul–30 Sep inclusive; dimensions applied, cohort date ignored | d | ≤60 / Finance | end-balance proxy, no opening AR, seasonal and credit timing effects |
| K24 Order→cash | sum last payment − order date | fully settled canonical invoiced orders with payment; order cohort | d | ≤60 / Credit | net-zero owing, last allocation date; no-cash credit-only settlements excluded |
| K25 Dispute resolution | sum resolved − opened | resolved disputes cutoff; dispute in cohort | d | ≤7 / Billing | unresolved excluded, censoring; first pass distinct |
| K26 Revenue at risk | sum per accepted order max(unfulfilled order value, open-dispute AR) | none; unique order cohort | EUR | ↓ / Ops | proxy conservative max avoids addition, not expected loss |
| K27 Modeled case cost | sum fixed type costs from rule catalog | none; order/type rows in cohort | EUR | −25% matched / Ops | hypothetical cost, may overlap labor |
| K28 Duplicate exposure | sum gross noncanonical candidate invoice | none; invoice candidates in cohort | EUR | 0 confirmed / Billing | exposure not booked revenue |
| K29 Settled order count | invoiced orders with AR=0 | none; order cohort at cutoff | orders | monitor / Credit | includes fully credited orders |
| K30 Stage counts | accepted, shipped/full, invoiced, settled | order cohort | orders | monitor / COO | not nested funnel; invoice before delivery possible |

Dimensional analysis: customer/product/warehouse selection and process tables; use same order cohort for type/severity counts. Product membership overlaps; percentages by different products are not additive. Case age is event proxy as described in dictionary; category severity based on operational judgment. Raw duplicate source row removed separately from business-document duplicate. A nonzero overdue balance and partial payment may coincide, never sum exposure to estimate loss. All dashboard money rounded for readability; exact values in SQL/API.

## Proposed measures requiring future source data

SLA for case assignment within 1 business day, stage *actual* waiting time (requires event transitions and work calendar), first-time correction success, real time per case, true realized savings, customer complaints and false-positive holds. Future pilot compare matched populations and maturity. No false claim of measuring these in static simulation.

**BA rationale:** metric contract makes owner, denominator, window and target explicit; enables sponsor to compare apples to apples and prevents double counting. Proposed targets are decision gates, not achievements.
