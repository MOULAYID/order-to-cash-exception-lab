# Traceability, test design, UAT and defects

| Objective | Finding | Requirement / rule | Story | Verification method (test names abridged) | KPI / evidence |
|---|---|---|---|---|---|
| O5 | F6 | FR01, NFR01, BR01–02 | US01 | seed_reproducibility; dedup_quarantine_and_nulls | quality audit |
| O5 | F4/F6 | FR02, BR02/05/06, NFR04 | US02 | order_and_line_grain; many_to_many_allocations_conserve_cash; financial_reconciliation | orders, revenue, AR |
| O1 | F1/F2 | FR02/07, BR03–04 | US03/09 | service_metrics; weighted_totals_and_filter | OTIF, fill, backlog, lead, waiting |
| O1/O5 | F6 | FR03, BR08/12 | US04 | empty_and_invalid_filters, weighted_totals_and_filter, browser cohort | weighted metrics, empty |
| O2 | F3 | FR04/06, BR05 | US05 | finance_metrics; boundary_and_duplicate; ground_truth_exact_match | invoice accuracy, mismatch, exposure |
| O3 | F4 | FR06, BR06/08/11 | US06 | finance_metrics, dso_independent_of_order_cohort | DSO, aging, margin |
| O4 | F5 | FR04, BR07/09–10 | US07 | exception_metrics; ground_truth_exact_match; API/order | exception rate, case cost |
| O4 | F5 | FR05, NFR02, BR09 | US08 | workflow_history_and_stale_version, api_routes_and_validation, browser lifecycle | history coverage |
| O1/O4 | F1/F2 | FR07 | US09 | weighted_totals_and_filter; browser process tab | warehouse rate, Pareto |
| O4 | F5 | FR08, BR13 | US10 | scenario slider browser, sensitivity formula review | projected costs |
| O2 | F3 | FR09 (future) | US11 | future pilot UAT; not implemented | false positive block rate |
| O5 | F6 | NFR03/04/05 | US12 | browser/mobile, benchmark, verification | response time, quality gate |
| O5 | F5 | NFR06 (future) | US12 | production security review pending | role audit |

## UAT plan

Purpose: demonstrate MVP simulated usability and business rule correctness. Environment: local, deterministic data, throwaway test database. Roles: Logistics/Billing/Credit/Operations are fictional personas; acceptance execution is technical simulation, not actual stakeholder sign-off. Entry: seed built, results reconcile, prototype runs. Exit: repeatable tests, no open critical defects, evidence and limitations reviewed; pilot go/no-go requires real owner approval. Log defects with ID, severity, repro, expected/actual, owner, retest. UAT fixtures intentionally small and hand-checkable. Reset seed between acceptance runs.

| UAT | Persona | Steps / expected | Evidence |
|---|---|---|---|
| U01 | Logistics | Fixture A two parts delivered by promise, B late, C partially confirmed, D cancelled, E not mature. OTIF 1/3, fill 25/30, backlog 2. | test_service_metrics |
| U02 | Billing | IA and IAD same business signature; duplicate excluded. IB 11×12 vs order 10×10; canonical accuracy 1/2. | test_finance_metrics; boundary_and_duplicate |
| U03 | Credit | PA split IA/IB; PB finishes IA; credit €10; AR €112, due at cutoff current, DSO 45.41. | test_finance_metrics; allocation reconciliation |
| U04 | Analyst | Duplicate shipment raw row, bad date and outlier quarantine; null not counted delivered. | test_dedup_quarantine_and_nulls; boundary_and_duplicate |
| U05 | COO | Filter W2, reset, choose empty period; compare prior cohort. | browser and API acceptance |
| U06 | Operations | Open duplicate case; assign, investigate, escalate, resolve; review notes; stale request rejects; no source mutation. | test_workflow_history_and_stale_version, test_api_routes_and_validation, browser acceptance |
| U07 | Sponsor | Change prevention slider; projected net changes; model not measured savings. | browser acceptance, formula review |
| U08 | Analyst | Inspect warehouse and cash pages, audit; mobile; no uncaught JS errors. | browser acceptance |
| U09 | Controller | Invalid period rejected; no divided-by-zero percentages. | API, empty_and_invalid_filters |
| U10 | Controller | 1,136 labels detected; no false positives/negatives in exact injected pairs. | ground_truth_exact_match |
| U11 | Sponsor | Prospective ERP duplicate hold, matched control pilot, user permissions. | NOT EXECUTED — future scope |

## Defect log (actual development issues)

| ID | Severity | Observation / cause | Resolution / retest |
|---|---|---|---|
| D01 | High | Typed schema split on decimal precision comma. Build failed. | Regex separates field delimiters only; seed/rebuild tests. |
| D02 | High | History column named reserved SQL token. Build failed. | changed_at; lifecycle tests. |
| D03 | High | DSO join ambiguous outstanding column. Query failed. | qualify invoice amount; fixture + DSO tests. |
| D04 | Medium | System Chromium wrapper lacked binary, CDN download 403. | alternative package-registry Chromium used; see verification. |
| D05 | Medium | Initially used source duplicate link; risk of circular detection. | computed identical invoice signature and canonical ID; fixture and truth match rerun. |
| D06 | Medium | Source outlier not initially represented. | injected quantity outlier and quarantine rule; tests. |

| D07 | Medium | Browser test raced prior success message; decorative nav icon affected accessible name. | Clear feedback on open; await POST response; mark icon aria-hidden; browser retest. |

Defect resolution is code/technical verification, not production incident closure. See [verification](09-verification.md) for run results.

**BA rationale:** matrix connects why → what → how tested → metric, avoiding orphan features. UAT validates business intent rather than just code paths. Defects demonstrate transparent decisions and retest, not perfect-first-time claims.
