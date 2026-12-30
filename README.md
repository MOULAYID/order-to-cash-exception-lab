# Order-to-Cash Exception Lab

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE) [![Python](https://img.shields.io/badge/Python-3.12-blue.svg)](requirements.txt) [![CI](https://github.com/MOULAYID/order-to-cash-exception-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/MOULAYID/order-to-cash-exception-lab/actions/workflows/ci.yml)

**Portfolio project by [Moulay Idris DAOUADI](https://github.com/MOULAYID).**

**From operational symptoms to evidence, requirements, controlled action and verification.**

A recruiter-ready Business Analysis + Analytics Engineering portfolio project for a fictional B2B distributor, Flowline Distribution. This is a documented simulation — no client engagement, production operation, actual savings or real personal data.

**[Open the interactive public dashboard](https://moulayid.github.io/order-to-cash-exception-lab/demo/)** · No installation required.

[![Executive overview](screenshots/overview.png)](https://moulayid.github.io/order-to-cash-exception-lab/demo/)

The public demo uses the same fixed fictional snapshot and DuckDB-derived facts, with client-side cohort aggregation and browser-local case history. The local Python/DuckDB app remains the reference implementation and supports persistent server-side workflow testing. No user or client data is uploaded or transmitted.

## Business problem

Late or incomplete delivery, stockouts, incorrect/duplicate invoices, overdue receivables and manually handled exceptions make it hard to prioritize and determine ownership. The lab combines grain-safe SQL analytics, an interactive exception-control prototype, and the complete BA chain: discovery → process design → options → requirements → tests → proposed pilot.

### Baseline evidence (1 Jan–30 Sep 2026 order cohort, fixed 30 Sep snapshot)

| Metric | Synthetic observed baseline |
|---|---:|
| Orders / affected orders | 1,500 / 700 (46.67%) |
| Independently detected order/type cases | 1,136 |
| OTIF · due accepted orders | 71.03% (1,015 / 1,429) |
| Unit fill · due orders | 96.48% |
| Invoice accuracy · canonical | 91.57% (1,326 / 1,448) |
| Canonical net booked sales | €6,868,267.97 |
| Outstanding / overdue AR | €1,892,772.04 / €917,088.56 |
| DSO · trailing 90-day book | 81.51 days |
| Case handling cost (modeled, not observed) | €50,205 |

The default dashboard shows July–September, with 477 orders and 70.40% OTIF; use date filters for full baseline. The first four exception types account for 71.8% of cases. Tours West's stockout and delivery association is deliberately injected; no causal claim. Duplicate exposure is visible but excluded from canonical financial totals. Future pilot targets are not achieved results.

## Quickstart (Windows / macOS / Linux)

Python 3.12 recommended; no external API, DB server, credentials or paid service.

~~~sh
python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows PowerShell instead:
# .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m otc.db
python -m otc.server
~~~

Open **http://127.0.0.1:8765**. The first build generates synthetic CSVs under data/raw and a DuckDB file under data/lab.duckdb. Server will build automatically if DB absent. Stop server (Ctrl+C) before rebuilding. **Rebuild resets simulated case history**. To preserve it, copy DB with server stopped. Optional --port, --db for server and --db, --seed, --orders for generator (snapshot/year remains fixed). Seed and test fixture do not depend on clock.

### Tests

~~~sh
python -m unittest discover -s tests -v
# Optional real browser acceptance:
python -m pip install playwright
python -m playwright install chromium
python -m tests.browser_acceptance
# Existing compatible Chromium: set CHROMIUM_PATH to its absolute executable path.
~~~

[Verification report](docs/09-verification.md) contains exact executed results and limitations. The [public demo notes](docs/demo-verification.md) describe the hosted static adapter and parity checks.

~~~sh
# Optional static demo verification with Node.js
node tests/public_demo.test.cjs
# Rebuild the static export from a fresh synthetic database
python -m scripts.export_public_demo
~~~

Browser test generates screenshots and uses a temporary DB; it does not modify demo case history.

## Demo workflow

1. Filter order cohort by period, warehouse, customer or product; compare equal-length previous cohort (same snapshot, different maturity).
2. Explore process performance: OTIF, fill, backlog, stage elapsed time, exception Pareto, warehouse and customer/product rates.
3. Open Exception queue, select Critical, choose a duplicate candidate. Inspect underlying order lines, invoices and allocations. Assign Billing → Investigating → Escalated → Resolved with evidence notes. Review persisted history; source metrics stay unchanged.
4. Cash & revenue: canonical credit sales, AR aging, weighted invoice quality, DSO and margin proxy.
5. Improvement lab: choose prevention percentage and cost assumptions; inspect annualized projected net and payback. No actual savings asserted.
6. Data assurance: see seed and treatment of duplicate extracts, invalid dates/quantity and null confirmation.

![Exception queue](screenshots/queue.png)

![Case evidence and workflow](screenshots/case-detail.png)

![Scenario simulator](screenshots/scenario.png)

## Architecture

~~~mermaid
flowchart LR
 A[Seed generator] --> B[CSV raw exports]
 B --> C[Typed DuckDB raw]
 C --> D[Clean data + quality audit]
 D --> E[Line and invoice facts]
 E --> F[Order fact / exception rules]
 F --> G[KPI SQL + local HTTP API]
 G --> H[Responsive browser dashboard]
 H --> I[Workflow and append history]
 I --> G
 A --> J[Ground truth labels]
 J --> K[Tests only]
 F --> K
~~~

- Python 3.12, DuckDB and SQL: reproducible seed; raw/clean layers; child preaggregation; exception detectors; KPI queries; reconciliation.
- Stdlib HTTP service bound to localhost; zero external operations, no authentication claim.
- HTML/CSS/JavaScript responsive UI, filtered views and local history with optimistic versions.
- No AI or unnecessary microservices. No external assets or paid APIs; all data is synthetic.

## BA artifact map

| Artifact | Why it matters |
|---|---|
| [Business brief, objectives, RACI](docs/01-business-brief.md) | Agree scope and success |
| [Discovery, SIPOC, AS-IS/TO-BE](docs/02-discovery-process.md) | Identify handoffs, validate assumptions |
| [Pareto, hypotheses, options & business case](docs/03-analysis-business-case.md) | Prioritize intervention and articulate trade-offs |
| [Requirements, rules, stories/backlog](docs/04-requirements-backlog.md) | Translate business needs to testable behaviors |
| [RTM, UAT, defect log](docs/05-traceability-uat.md) | Demonstrate objective-to-test accountability |
| [Decisions, risk, rollout and change](docs/06-risk-decisions-rollout.md) | Manage delivery and adoption |
| [ERD, data dictionary](docs/07-data-model.md) | Resolve source semantics and grain |
| [KPI catalog](docs/08-kpi-catalog.md) | Document definitions, windows, owners and targets |
| [Verification](docs/09-verification.md) | Evidence, limits, executable tests |
| [2-minute demo and STAR narrative](docs/10-recruiter-demo.md) | Recruiter presentation |

## Project structure

~~~text
otc/           generator, ingestion, analytics, workflow, HTTP service
sql/           reusable snapshot fact views and KPI aggregation
web/           static browser interface
tests/         deterministic fixtures, integration, optional browser acceptance
docs/          business analysis, data, UAT, verification and demo artifacts
screenshots/   actual captured browser demo views
scripts/       reproducible evidence and public demo export
~~~

## Limitations and future work

Snapshot cohort comparison is descriptive because earlier orders have longer observed follow-up. Duplicate matching is an exact signature candidate, not confirmed error; production review must handle legitimate installments, near-duplicates and original promise history. Product cohort selection includes complete orders and overlap; case exposure not additive. No live ERP, tax/FX, opening AR, production auth/backups, actual labor time or causal effect. Workflow resolution changes case state only. The business case projects modeled cost avoidance under explicit assumptions. See pilot and change plan.

## Repository topics

business-analysis · order-to-cash · process-improvement · sql · data-analytics · business-intelligence · requirements-engineering · uat · bpmn · duckdb · analytics-engineering

## Résumé-ready concise summary

Designed a synthetic order-to-cash exception control tower with traceable requirements, BPMN-style process models, weighted operational/financial KPIs, deterministic defect detection, reproducible SQL reconciliation, and an auditable case workflow. Validated known-answer scenarios and end-to-end usage; documented scope and intervention sensitivity without claiming real client outcomes.

**Résumé FR :** Projet simulé d'analyse du cycle commande-encaissement : modélisation des processus, anomalies et règles métier, KPIs réconciliés, file de traitement traçable, exigences/UAT et évaluation prospective des améliorations.
