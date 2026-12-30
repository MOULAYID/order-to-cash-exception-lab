# Verification report — executed local evidence
**Execution date:** 30 Dec 2026 · **Seed:** 260930 · **Snapshot:** 30 Sep 2026 · **Status:** local technical acceptance; not real operational UAT or production certification.

## Commands and outcomes

| Test suite | Command | Result |
|---|---|---|
| Backend unit/integration/acceptance (stdlib unittest) | python -m unittest discover -s tests -v | **16 tests, 16 passed, 0 failures/errors** (16.246s) |
| Browser (Playwright, Chromium alternative binary) | CHROMIUM_PATH=/path/to/chromium python -m tests.browser_acceptance | **1 multi-step test, 1 passed, 0 failures/errors** (22.815s) |
| JavaScript syntax | node --check web/app.js | Passed |
| Seed label reconciliation | test_ground_truth_exact_match | **1,136 detected / 1,136 expected; 0 missing and 0 extra** |
| Source integrity | referential_integrity, grain, allocations, financial reconciliation | Passed |
| Quality audit | source duplicate, date, outlier, missing delivery | 1 exact row deduped; 2 rows quarantined; 28 null confirmations preserved |
| Full dashboard query (single local sample) | python -m scripts.export_evidence | 1.631s; indicative only, not a load test; JSON includes exact evidence |
| Desktop/mobile | browser screenshots at 1440 and 390px | Browser checks passed; no document horizontal overflow at 390px, table scrolling confined; no uncaught JS errors |
| Production deployment / security / actual stakeholder UAT | not executed | Deliberately outside MVP |
| Hosted GitHub CI | workflow included, not executed | No remote repository/publish authorization |

The exact suite logs are in [test-results](test-results/). Browser test verifies W2 filtering/reset, process and cash pages, scenario sensitivity and zero-benefit boundary, queue case detail and four transitions, history, empty queue/cohort and data assurance, mobile width and uncaught errors. Local Chromium wrapper had a missing binary and Playwright's browser CDN returned 403; a compatible browser from an available package registry was used instead. No browser binary is bundled. The normal quickstart needs only a user's existing browser; optional automated browser test needs Playwright + compatible Chromium.

## Known-answer test (5 orders, manually inserted)

| Fact | Expected |
|---|---:|
| Accepted / due / due full / due OTIF | 4 / 3 / 2 / 1 |
| OTIF / complete OTD / unit fill | 33.33% / 50.00% / 83.33% |
| Order→delivery / order→cash | 5d / 19d |
| Backlog / mean age / wait dispatch / delivery span | 2 / 5.5d / 3d / 3d |
| Canonical invoices / correct | 2 / 1 |
| Net sales / planned margin / outstanding / overdue | €222 / €102 / €112 / €0 |
| DSO | €112 / €222 × 90 = 45.41d |
| Case count / affected / modeled cost | 8 / 4 / €370 |

Fixture A paid €90 after €10 credit and exactly matches duplicate signature; source duplicate-of flag intentionally null, proving detection independent of it. B bills 11×12 instead of 10×10; partial €20 payment leaves €112 due on exact cutoff (Current). One remittance covers A/B, a second settles A; no fanout. C has 5 units confirmed and 5 shipped without actual delivery; due today, fails OTIF. D cancelled; E promised later. Tests verify all arithmetic plus gross margin, revenue at risk €100, first pass, dispute duration, type/severity/aging populations, date bounds, and empty denominator behavior.

## Reconciliation and interpretation

Full cohort computed from fixed seed: 1,500 orders, 3,014 order lines, 1,448 canonical invoices, 41 duplicate candidates, 700 affected orders. AR €1,892,772.04 equals canonical invoice-level AR and aging buckets; allocation sums match remittance amounts, revenue sums match canonical invoice net sales. Detection comparison is against explicit injected labels and does not demonstrate general predictive performance. The financial projections in analysis and scenario are assumptions, not measured benefits. See [evidence.json](evidence.json) for machine-readable aggregates and denominators.

## Residual limitations

Single cut-off and cohort censoring; no actual work-time measurement or production pilot, no ERP block, no auth, no load/security/accessibility certification (only focused responsive and semantic checks). Date-based filters only: DSO intentionally fixed trailing-90-day book. Duplicate signature can falsely identify legitimate equal invoice documents; real operation needs review. Source relationship tests establish fixture/seed integrity but not enforced physical FKs. Unknown true root causes, costs and economics require stakeholder data. Real UAT, acceptance sign-off, rollout and measured outcomes remain future work.

**BA rationale:** verification is evidence that requirements are correctly implemented on controlled data, not a claim that real operations improved. Executed tests and unexecuted scope are distinguished.
