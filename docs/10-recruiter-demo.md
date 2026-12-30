# Recruiter demo & interview narrative

## Two-minute script

**0–15s: Why.** “I built a simulated B2B order-to-cash control tower, not merely a dashboard. A COO cannot see whether service failures, billing defects or receivables are causing operational friction. I defined five business objectives and the responsible stakeholders before designing the solution.”

**15–35s: Evidence.** Open overview; choose Jan 1 to Sep 30; explain fixed cut-off vs order cohort. “The fictional dataset has 1,500 orders and 1,136 detected order/type cases across 700 orders. OTIF is 71.03% on due accepted orders, not shipped orders only. The first four exception types are 71.8% of workload cases.”

**35–50s: Hypothesis.** Process tab; Tours West stockout rate 19.3%, OTIF 63.1%, versus Lyon 7.8% and 74.9%. “That is an intentionally injected association. I would test ATP and carrier logs controlling for order and product mix; I don't claim causation.”

**50–80s: Workflow.** Queue → Critical → Open duplicate candidate; inspect order/line and invoice evidence. “Duplicates are detected via document signature. Canonical revenue excludes candidates; queue exposure is not additive. I assign Billing, investigate, escalate or resolve, and record a note. The audit history is persisted locally; commercial records remain immutable.”

**80–95s: Cash.** Cash & revenue; show AR €1.893m, overdue €917k, 90-day DSO 81.51d. “DSO uses the filtered book at a fixed cutoff divided by net credit sales during the trailing 90 days. Split remittances and credits are aggregated independently.”

**95–110s: Improvement.** Improvement lab; shift prevention slider 10→25→40%. “The assumed intervention is ATP check, billing validation and owned triage. The cost avoidance is projected, not measured; a pilot would test handling minutes, OTIF and false-positive holds.”

**110–120s: Assurance.** Open documentation links and test report. “I trace business objectives to requirements, acceptance criteria, tests, and KPIs. I validated hand-calculated examples and matched injected exception labels. The actual work was a reproducible simulation, not a deployed client solution.”

## STAR interview answer

**Situation.** I used a fictional distributor with order fulfillment, billing and cash exceptions. Teams didn't have a reliable common view of state, impact or ownership; spreadsheet triage could obscure the operational issue. I wanted to show the BA process end-to-end, including decisions and validation.

**Task.** Define the problem and scope, obtain a defensible simulation baseline, agree on definitions and prioritization, propose controls, deliver an interactive proof of concept and validate it. Define “on time” against promised date and all lines, “outstanding” against canonical invoices net of credits and allocated receipts, and DSO against trailing-90-day credit sales.

**Action.** I mapped stakeholders, elicitation questions, SIPOC, AS-IS/TO-BE and a traceable backlog. I separated observable sources from injected ground truth, chose order and invoice grain and handled many-to-many payments and partial shipments. I investigated Pareto and warehouse comparisons, separating association from cause. I assessed do-nothing, dashboard-only, control-tower and ERP options and chose an accountable workflow with conservative financial measures. I wrote reusable SQL in DuckDB, verified exact expected fixtures and source reconciliation, and built a locally persisted case lifecycle. I explored benefit sensitivity rather than claiming savings.

**Result.** In the generated 1,500-order baseline, 1,136 expected pairs were detected with no missing/extra pairs, 71.03% OTIF and 91.57% invoice accuracy. The four highest-volume types represent 71.8% of cases. Canonical AR reconciled to €1,892,772.04; candidate duplicate exposure was separately reported. The tested prototype demonstrates feasibility and reproducibility. It does not show real customer outcomes, measured savings or production readiness. A prospective matched pilot would be needed to evaluate causal effect and train users.

## Skills and portfolio summary

- Business analysis: stakeholder discovery, problem framing, process analysis, rules, RACI, prioritization, traceability, UAT.
- Data analysis: SQL grain design, weighted metrics, financial reconciliation, quality tests, sensitivity, evidence-driven hypotheses.
- Product ownership: MoSCoW, acceptance criteria, MVP scope, release gate, change plan.
- Solution architecture/QA: deterministic source pipelines, typed data, local API, responsive browser UX, versioned updates, backend tests and browser acceptance.

French summary: **Projet de portfolio simulé :** analyse du cycle commande-encaissement d'un distributeur B2B fictif, modélisation des processus et des données, identification des anomalies opérationnelles et financières, file de traitement traçable, indicateurs réconciliés, scénarios d'amélioration et tests d'acceptation. Les résultats décrivent exclusivement des données synthétiques ; aucun gain réel n'est revendiqué.
