# Evidence, bottlenecks, root causes & business case

## Baseline (executed seed 260930, full Jan–Sep 2026 cohort)

1,500 orders; 1,469 accepted; 1,429 promised/due; 1,015 OTIF (71.03%); 1,296 complete due orders; 96.48% due-unit fill. 166 open backlog orders (mean age 106.10d). 700 affected orders (46.67%); 1,136 detected order/type cases. Canonical net sales €6,868,267.97; outstanding €1,892,772.04; overdue €917,088.56; gross margin proxy €2,318,454.97. 41 matched duplicate candidates worth €207,105.13 (excluded from booked totals). Estimated case handling cost €50,205, not observed labor expense. DSO = €1,892,772.04 / €2,089,905.91 × 90 = 81.51d. Mean settled lead 52.53d; complete delivery mean 7.50d. These are computed synthetic observations, not real outcomes.

### Pareto — case counts, not unique orders

| Type | Cases | Cumulative share | Modeled cost (€) | Suggested control |
|---|---:|---:|---:|---|
| Late delivery | 281 | 24.7% | 9,835 | Dispatch and carrier milestones |
| Overdue invoice | 233 | 45.2% | 9,320 | Aging & dispute ownership |
| Stockout | 169 | 60.1% | 9,295 | Availability check at entry |
| Delivery shortfall | 133 | 71.8% | 9,310 | Split-shipment reconciliation |
| Partial payment | 123 | 82.7% | 3,075 | Remittance matching |
| Price mismatch | 80 | 89.7% | 3,600 | Contract price validation |
| Quantity mismatch | 45 | 93.7% | 2,025 | Line quantity validation |
| Duplicate invoice | 41 | 97.3% | 3,280 | Duplicate candidate block/review |
| Cancellation | 31 | 100% | 465 | Cancellation confirmation |

First four = 816/1,136 = 71.8% case volume, €37,760 modeled workload (75.2%). Critical duplicate exposure is smaller in count but high in control risk; prioritize alongside inventory intervention. Exposure across case types overlaps and is not additive.

## Bottleneck evidence and hypotheses (association, not causation)

| Evidence from simulation | Hypothesis | Alternative / test needed | Proposed metric |
|---|---|---|---|
| Tours West stockout 91/471 (19.3%), OTIF 282/447 (63.1%) vs Lyon 55/708 (7.8%), 509/680 (74.9%) | ATP not verified or replenishment lag | Injected warehouse bias, order/product mix; stratify, review ATP time series | OTIF, stockout |
| 133 due orders not full, missing delivered dates retained | Partial shipment and late carrier scan | Null may be missing evidence; request POD, scan completeness | Fill, completeness |
| Mean first dispatch 3.87d, first dispatch to full delivery 3.62d | Picking and transfer waits | Different populations; not time-and-motion; collect timestamps and queue time | Stage elapsed days |
| 122/1,448 canonical invoices have quantity or price mismatch; 41 repeats | No pre-release checks | Legitimate partial invoice risk; review currency, price version, credit handling | Accuracy, first-pass |
| €917k overdue; 123 partial cases | Unallocated remittance or open dispute | Terms, customer mix, credit policy; inspect allocations before escalation | DSO, overdue, resolution |

5 Whys for a Tours late order (missed promise → unavailable quantity → manual replenishment → no reliable ATP snapshot → no owner for promise validation). Each link after observed stock signal is a hypothesis; production validate via workshop, inventory logs and matched cohort. Alternative billing fishbone branches: master data/versioning, transaction duplication, manual review capacity, ambiguous contract, integration idempotency.

## Gap and options assessment

| AS-IS gap | TO-BE | Priority / dependency |
|---|---|---|
| Unclear stage and owner | Single order/type queue, accountable lifecycle | Must; export keys |
| Different counts across joins | Aggregate at line/invoice/order before joining | Must; treasury sign-off |
| Late discovery after invoice | Pre-release candidate matching & contract check | Must design; ERP connector deferred |
| Manual delay chase | ATP and milestone reconciliation | Should; event coverage |
| No outcome proof | Matched comparison + quality gate | Must; snapshot retention |

Score 1–5, 5 favorable. Weights: impact 40%, affordability 25%, speed 20%, maintainability 15%. Scores judgment, not empirical.
| Option | Impact | Affordability | Speed | Maintainability | Weighted |
|---|---:|---:|---:|---:|---:|
| A Do nothing | 1 | 5 | 5 | 1 | 2.80 |
| B Dashboard only | 2 | 4 | 4 | 3 | 3.05 |
| C Exception control tower + pilot controls | 5 | 4 | 4 | 4 | 4.40 |
| D Full ERP replacement | 5 | 1 | 1 | 2 | 2.75 |

Recommend C: prototype provides evidence and accountable workflow, validate control changes before integration. A is counterfactual, B lacks ownership and audit, D high delivery risk. Sponsor approves pilot, not automated execution.

## Business case (fictional inputs, annualized projection)

Modeled per-case handling costs: cancellation €15, stockout €55, shortfall €70, late €35, price/quantity mismatch €45, duplicate €80, partial payment €25, overdue €40. Costs include hypothetical staff time + rework at blended rate; overlapping staff activity may overstate. No actual time study, savings or profit claims. Exclude cash recovery and gross exposure from benefits.

Annualized baseline €50,205 × 365/273 ≈ €67,124. One-time assumed design/training/build €8,000 (40 BA hours × €60=2,400; 70 engineering hours × €65=4,550; training/change €1,050). Annual run €4,000 (support €2,400, control reviews €1,600). No discounting, tax, integration, or fixed/variable labor realization; pilot validate.

| Avoided modeled cost | Annual gross benefit | First-year net (gross − €12k) | Simple payback (setup / monthly net recurring) |
|---:|---:|---:|---:|
| 0% | €0 | −€12,000 | None |
| 10% | €6,712 | −€5,288 | 35.4 months |
| 25% | €16,781 | €4,781 | 7.5 months |
| 40% | €26,850 | €14,850 | 4.2 months |

Break-even first year ≈17.9% avoided cost. If cost estimates half assumed value, 25% prevention produces negative first-year net (~−€3.6k). Sensitivity controls on dashboard use selected order-date cohort and day count; extrapolation assumes steady volume/seasonality. Proposed savings **not measured**. Evaluate matched pilot, measure actual handling minutes and avoided cases, validate unit cost assumptions, monitor complaints, incorrect blocks, cancellation.

**BA rationale:** Pareto prioritizes case load while exposure protects critical controls; gap/options justify bounded MVP; sensitivity supports an investment/pilot decision without misleading claims. Root-cause hypotheses define what additional evidence is needed.
