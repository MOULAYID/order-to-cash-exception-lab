# Discovery and process design

## Interview guide (to be used; no actual interviews)

| Audience | Discovery question | Decision informed |
|---|---|---|
| COO | What cost/service trade-off is unacceptable? How prioritize revenue/customer risk? | Severity, pilot scope |
| Order desk | How is promise date set or changed? Is cancellation distinguishable from backlog? | Cohort rules; audit needs |
| Warehouse | Can one line ship in parts? When is actual delivery confirmed? Is missing timestamp evidence of no delivery? | Grain, incomplete data |
| Inventory | Is ATP recorded at order entry? Are shortages from accuracy, replenishment or demand mix? | Stockout hypothesis |
| Billing | Is billing based on contract, shipment or acceptance? What distinguishes duplicate from installment? | Matching & duplicate review |
| Credit | Are payments split across documents? How are credits, disputes and remittances allocated? | AR settlement and aging |
| Controller | DSO period, credit-sales basis, treatment of credits, tax and write-offs? | KPI contract |
| IT/data steward | Business key changes, timezone, historical snapshots, latency, role requirements? | Data contract |
| Frontline agent | Which action is repeated? Which notes must survive handover? | Lifecycle, ownership |
| All | What would prove a fix worked, and what could get worse? | Pilot metrics, guardrails |

Workshop plan: 60m; 10 scope, 15 walk a fictional case, 15 map handoffs, 10 define measures, 10 prioritize decisions. Capture owner, evidence, definition and unresolved questions; validate minutes asynchronously.

### Labeled simulated workshop findings — not interviews
| Finding | Fictional finding | Evidence requested | Implication |
|---|---|---|---|
| F1 | Promise and availability checks inconsistent | ATP-at-entry log and original promise history | Inventory & order check |
| F2 | Carrier receipt confirmation delayed | Ship/delivery scan log and SLA contract | Separate physical delay from missing evidence |
| F3 | Price master changes and repeat invoice exports create billing errors | Contract revision, invoice lines, document signature | Pre-invoice validator and duplicate review |
| F4 | Remittances cover multiple invoices; manual dispute queue fragmented | Allocation and dispute ledger | Independent allocation grain |
| F5 | Triage spreadsheet loses owner and notes | Queue history, time study | Workflow with version and notes |
| F6 | Management uses different denominators | KPI sign-off from Finance/Logistics | Metric dictionary |

## SIPOC

| Supplier | Input | Process | Output | Customer |
|---|---|---|---|---|
| Sales/customer | PO, contract, promised date | Accept / validate order | Accepted order | Warehouse |
| Inventory/supplier | Stock signal, product | Allocate / pick / dispatch | Shipment lines | Customer |
| Carrier | Scan milestones | Confirm delivered quantities | Proof of delivery | Order desk, billing |
| Billing | Contract/order/fulfillment | Validate & issue invoice/credit | Canonical invoice | Customer, finance |
| Customer/bank | Remittance, dispute | Allocate payment, resolve | Receivables/status | Finance/credit |
| Data/operations | Events and ledger | Detect, prioritize, investigate | Case and history | Owners, COO |

## AS-IS BPMN-style map (simulated)

~~~mermaid
flowchart LR
 subgraph Desk[Order desk]
 A([Order received]) --> B[Enter order / promise]
 B --> C{Accepted?}
 C -- No --> X([Cancel])
 end
 subgraph WH[Warehouse and carrier]
 C -- Yes --> D[Allocate stock]
 D --> E{Available?}
 E -- No --> F[Manual chase / wait] --> D
 E -- Yes --> G[Pick and ship part/all]
 G --> H{Delivery confirmed?}
 H -- No --> J[Spreadsheet follow-up] --> H
 H -- Yes --> K[Confirm delivered]
 end
 subgraph Billing[Billing]
 C -- accepted --> L[Raise invoice]
 L --> M{Mismatch or duplicate?}
 M -- Yes --> N[Manual correction / dispute]
 M -- No --> O[Send invoice]
 N --> O
 end
 subgraph Cash[Credit control]
 O --> P[Wait for payment]
 P --> Q{Fully allocated?}
 Q -- No --> R[Chase or dispute] --> P
 Q -- Yes --> S([Settled])
 end
~~~

## TO-BE BPMN-style map (proposed)

~~~mermaid
flowchart LR
 subgraph Desk[Order desk]
 A([Order received]) --> B[Validate contract, promise, ATP]
 B --> C{Valid and available?}
 C -- No --> T[Create owned exception]
 C -- Yes --> D[Accept and allocate]
 end
 subgraph Ops[Warehouse / carrier]
 D --> E[Capture shipment + delivery line events]
 E --> F{OTIF / missing evidence?}
 F -- Exception --> T
 F -- Clear --> G[Confirm delivery]
 end
 subgraph Finance[Billing and credit]
 D --> H[Compare proposed invoice to contract]
 H --> I{Mismatch / duplicate?}
 I -- Yes --> T
 I -- No --> J[Release approved invoice]
 J --> K[Allocate remittance to invoices]
 K --> L{Overdue / dispute / partial?}
 L -- Yes --> T
 L -- Clear --> M([Settled])
 end
 subgraph Control[Exception control]
 T --> U[Assign] --> V[Investigate evidence]
 V --> W{Can resolve?}
 W -- Yes --> X[Record resolution]
 W -- No --> Y[Escalate] --> V
 X --> Z[Monitor outcome KPI]
 end
~~~

TO-BE control gates are proposals. Prototype detects existing issues and simulates handoff; it does not enforce ERP release gates. Preserve original promise in production. For shipment failure, capture missing status first; do not infer carrier fault.

**BA rationale:** questions expose missing definitions, findings are explicitly simulated, SIPOC clarifies boundaries, process maps expose handoffs and loops. They support selecting control points and ownership.
