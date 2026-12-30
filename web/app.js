"use strict";
const $ = (id) => document.getElementById(id);
const esc = (v) =>
  String(v ?? "—").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const nf = new Intl.NumberFormat("en-GB", { maximumFractionDigits: 0 });
const money = new Intl.NumberFormat("en-GB", {
  style: "currency",
  currency: "EUR",
  maximumFractionDigits: 0,
});
const fmt = (v, kind = "number") =>
  v == null
    ? "—"
    : kind === "money"
      ? money.format(v)
      : kind === "pct"
        ? Number(v).toFixed(1) + "%"
        : kind === "days"
          ? Number(v).toFixed(1) + " d"
          : nf.format(v);
const rate = (a, b) => (b ? (100 * a) / b : null);
const headers = {
  overview: [
    "Executive overview",
    "From order intake to collection — identify where value gets stuck.",
  ],
  process: [
    "Process performance",
    "Understand service failures, cycle time and bottleneck hypotheses.",
  ],
  queue: [
    "Exception queue",
    "Prioritize cases by exposure, severity and age; manage a local resolution trail.",
  ],
  finance: [
    "Cash & revenue",
    "Separate booked sales, exposure and collections at the reporting cut-off.",
  ],
  scenario: [
    "Improvement lab",
    "Compare explicit assumptions before committing to a process change.",
  ],
  quality: [
    "Data assurance",
    "Inspect reproducible source quality checks and scope limitations.",
  ],
};
let data,
  opts,
  tab = "overview",
  page = 0,
  qState = { search: "", severity: "", status: "", type: "" };
async function api(url, body) {
  let r = await fetch(
    url,
    body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }
      : {},
  );
  let j = await r.json();
  if (!r.ok) throw Error(j.error || "Request failed");
  return j;
}
function selectOptions(id, items) {
  $(id).innerHTML =
    '<option value="">All ' +
    id +
    "s</option>" +
    items
      .map(
        (x) => '<option value="' + esc(x.id) + '">' + esc(x.name) + "</option>",
      )
      .join("");
}
function params() {
  return Object.fromEntries(
    ["start", "end", "warehouse", "customer", "product"].map((x) => [
      x,
      $(x).value,
    ]),
  );
}
async function load() {
  let btn = document.querySelector("#filters .primary");
  btn.disabled = true;
  $("content").setAttribute("aria-busy", "true");
  $("feedback").textContent = "";
  try {
    data = await api("/api/dashboard?" + new URLSearchParams(params()));
    page = 0;
    render();
  } catch (e) {
    $("feedback").textContent = e.message;
    $("content").innerHTML =
      '<div class="empty">Unable to load the selected cohort. Adjust filters and retry.</div>';
    data = null;
  } finally {
    btn.disabled = false;
    $("content").setAttribute("aria-busy", "false");
  }
}
function panel(title, desc, body, extra = "") {
  return (
    '<section class="panel ' +
    extra +
    '"><div class="panel-head"><div><h2>' +
    esc(title) +
    "</h2><p>" +
    esc(desc) +
    "</p></div></div>" +
    body +
    "</section>"
  );
}
function kpi(label, key, kind, goal, better) {
  let c = data.current[key],
    p = data.previous[key],
    d = c == null || p == null || !data.previous.orders ? null : c - p;
  return (
    '<article class="kpi"><div class="label">' +
    esc(label) +
    '</div><div class="value">' +
    fmt(c, kind) +
    "</div><small>" +
    (d === null
      ? "No comparable period"
      : '<span class="delta ' +
        (better && d * better < 0 ? "bad" : "") +
        '">' +
        (d >= 0 ? "+" : "−") +
        (kind === "pct"
          ? Math.abs(d).toFixed(1) + " pp"
          : fmt(Math.abs(d), kind)) +
        "</span> vs prior cohort") +
    "</small><small>" +
    esc(goal) +
    "</small></article>"
  );
}
function metric(label, v, kind) {
  return (
    '<div class="metric"><span>' +
    esc(label) +
    "</span><strong>" +
    fmt(v, kind) +
    "</strong></div>"
  );
}
function bars(items, max, format = "number") {
  return items.length
    ? items
        .map(
          (x) =>
            '<div class="bar-row"><span>' +
            esc(x[0]) +
            '</span><div class="bar-track" aria-hidden="true"><div class="bar-fill" style="width:' +
            Math.max(0, Math.min(100, (x[1] * 100) / (max || 1))) +
            '%"></div></div><strong>' +
            fmt(x[1], format) +
            "</strong></div>",
        )
        .join("")
    : '<div class="empty">No records in this selection.</div>';
}
function table(headers, body) {
  return (
    '<div class="table-wrap"><table><thead><tr>' +
    headers.map((h) => '<th scope="col">' + esc(h) + "</th>").join("") +
    "</tr></thead><tbody>" +
    body.join("") +
    "</tbody></table></div>"
  );
}
const td = (v, cls = "") => '<td class="' + cls + '">' + esc(v) + "</td>";
function trend() {
  let m = Math.max(...data.monthly.map((x) => x.revenue), 1);
  return (
    '<div class="legend"><span><i class="swatch"></i>Booked revenue</span><span><i class="swatch amber"></i>Overdue balance</span></div><div class="trend">' +
    data.monthly
      .map(
        (x) =>
          '<div class="trend-group"><div class="trend-bar" role="img" aria-label="' +
          esc(x.month + " revenue " + fmt(x.revenue, "money")) +
          '" title="' +
          fmt(x.revenue, "money") +
          '" style="height:' +
          (x.revenue / m) * 95 +
          '%"></div><div class="trend-bar overdue" role="img" aria-label="' +
          esc(x.month + " overdue " + fmt(x.overdue, "money")) +
          '" title="' +
          fmt(x.overdue, "money") +
          '" style="height:' +
          (x.overdue / m) * 95 +
          '%"></div><span class="trend-label">' +
          esc(x.month) +
          "</span></div>",
      )
      .join("") +
    "</div>"
  );
}
function flow() {
  let c = data.current;
  return (
    '<div class="flowline">' +
    [
      ["Orders", c.accepted],
      ["Delivered", c.throughput],
      ["Invoiced", c.invoiced_orders],
      ["Fully settled", null],
    ]
      .map(
        ([l, v]) =>
          '<div class="stage"><span>' +
          l +
          "</span><strong>" +
          fmt(v === null ? c.settled_orders : v) +
          "</strong></div>",
      )
      .join("") +
    '</div><p class="sub">Progress counts at snapshot; not a strictly nested funnel because invoices can precede delivery.</p>'
  );
}
function overview() {
  let c = data.current,
    p = data.pareto,
    top = p[0];
  return (
    '<div class="grid4">' +
    kpi("Order-to-delivery", "delivery_lead", "days", "Target ≤ 6 days", -1) +
    kpi("OTIF · due orders", "otif", "pct", "Target ≥ 95%", 1) +
    kpi(
      "Exception-affected orders",
      "exception_rate",
      "pct",
      "Target ≤ 10%",
      -1,
    ) +
    kpi("Overdue receivables", "overdue", "money", "Due date passed", -1) +
    '</div><div class="summary-strip"><span><strong>' +
    fmt(c.orders) +
    "</strong> orders in cohort</span><span>•</span><span><strong>" +
    fmt(c.cases) +
    "</strong> exception events</span><span>•</span><span><strong>" +
    fmt(c.exception_cost, "money") +
    "</strong> modeled handling cost</span><span>•</span><span>Prior period: " +
    esc(data.period.previous_start) +
    " – " +
    esc(data.period.previous_end) +
    '</span></div><div class="layout">' +
    panel(
      "Exception concentration",
      "Case counts · sorted descending",
      bars(
        p.map((x) => [x.type, x.cases]),
        p[0]?.cases || 1,
      ) +
        (top
          ? '<div class="callout"><strong>Investigate first:</strong> ' +
            esc(top.type) +
            " represents " +
            fmt(rate(top.cases, c.cases), "pct") +
            " of detected cases. Validate the mechanism before selecting a fix.</div>"
          : ""),
    ) +
    panel(
      "Cash and service exposure",
      "Order cohort · snapshot balance",
      '<div class="metric-grid">' +
        metric("Booked sales", c.revenue, "money") +
        metric("Outstanding", c.outstanding, "money") +
        metric("Revenue at risk", c.revenue_at_risk, "money") +
        "</div>" +
        trend(),
    ) +
    "</div>" +
    panel(
      "Order-to-cash progress",
      "Current cohort · stage counts",
      flow(),
      "wide-panel",
    ) +
    panel(
      "Warehouse performance",
      "Weighted OTIF uses due orders in each facility",
      warehouseTable(),
      "wide-panel",
    )
  );
}
function warehouseTable() {
  return table(
    ["Warehouse", "Orders", "Stockout rate", "OTIF", "Delivery lead"],
    data.warehouses.map(
      (x) =>
        "<tr>" +
        td(x.warehouse) +
        td(fmt(x.orders), "num") +
        td(fmt(rate(x.stockouts, x.orders), "pct"), "num") +
        td(fmt(rate(x.success, x.due), "pct"), "num") +
        td(fmt(x.delivery_days, "days"), "num") +
        "</tr>",
    ),
  );
}
function process() {
  let c = data.current;
  let cum = 0;
  return (
    '<div class="grid4">' +
    kpi("On-time complete deliveries", "on_time", "pct", "Target ≥ 95%", 1) +
    kpi("Unit fill rate · due", "fill_rate", "pct", "Target ≥ 98%", 1) +
    kpi(
      "Open backlog",
      "backlog",
      "number",
      "Accepted, not fully delivered",
      -1,
    ) +
    kpi("Throughput", "throughput", "number", "Completed order count", 1) +
    '</div><div class="layout">' +
    panel(
      "Where elapsed time accumulates",
      "Average elapsed days · different eligible populations",
      bars(
        [
          ["Order → dispatch", c.wait_dispatch || 0],
          ["Dispatch → fully delivered", c.transit_span || 0],
          ["Order → cash", c.cash_lead || 0],
        ],
        Math.max(c.cash_lead || 1, c.wait_dispatch || 0, c.transit_span || 0),
        "days",
      ) +
        '<p class="notes">Elapsed intervals include transit and waiting; not measured labor time.</p>',
    ) +
    panel(
      "Backlog aging",
      "Age from order date at snapshot",
      bars(
        data.backlog_buckets.map((x) => [x.bucket, x.orders]),
        Math.max(...data.backlog_buckets.map((x) => x.orders), 1),
      ) + metric("Mean backlog age", c.backlog_age, "days"),
    ) +
    "</div>" +
    panel(
      "Exception Pareto",
      "Cumulative share of detected cases; one order may contribute multiple types",
      table(
        ["Type", "Cases", "Rate per order", "Cumulative share", "Modeled cost"],
        data.pareto.map((x) => {
          cum += x.cases;
          return (
            "<tr>" +
            td(x.type) +
            td(x.cases) +
            td(fmt(rate(x.cases, c.orders), "pct")) +
            td(fmt(rate(cum, c.cases), "pct")) +
            td(fmt(x.estimated_cost, "money")) +
            "</tr>"
          );
        }),
      ),
      "wide-panel",
    ) +
    panel(
      "Warehouse hypothesis",
      "Compare stockout signals and OTIF; association is not causal evidence",
      warehouseTable() +
        '<div class="callout">Test inventory availability at order entry and carrier milestone completeness; compare matched product and customer cohorts.</div>',
      "wide-panel",
    ) +
    panel(
      "Severity profile",
      "Case rates and affected-order rates; severity groups may overlap",
      table(
        [
          "Severity",
          "Cases",
          "Affected orders",
          "Affected rate",
          "Modeled cost",
        ],
        data.severity.map(
          (x) =>
            "<tr>" +
            td(x.severity) +
            td(x.cases) +
            td(x.affected) +
            td(fmt(rate(x.affected, c.orders), "pct")) +
            td(fmt(x.estimated_cost, "money")) +
            "</tr>",
        ),
      ),
      "wide-panel",
    ) +
    '<div class="layout">' +
    panel(
      "Product cohorts",
      "Top 12 by affected orders; multi-product membership overlaps",
      table(
        ["Product", "Orders", "Affected rate"],
        data.products.map(
          (x) =>
            "<tr>" +
            td(x.product) +
            td(x.orders, "num") +
            td(fmt(rate(x.affected, x.orders), "pct"), "num") +
            "</tr>",
        ),
      ),
    ) +
    panel(
      "Customer cohorts",
      "Top 12 accounts by overdue balance",
      table(
        ["Customer", "Affected rate", "Overdue"],
        data.customers.map(
          (x) =>
            "<tr>" +
            td(x.customer) +
            td(fmt(rate(x.affected, x.orders), "pct"), "num") +
            td(fmt(x.overdue, "money"), "num") +
            "</tr>",
        ),
      ),
    ) +
    "</div>"
  );
}
function finance() {
  let c = data.current;
  return (
    '<div class="grid4">' +
    kpi("Net booked sales", "revenue", "money", "Canonical invoices only", 1) +
    kpi(
      "Outstanding AR",
      "outstanding",
      "money",
      "Net of credits and allocations",
      -1,
    ) +
    kpi("Invoice accuracy", "invoice_accuracy", "pct", "Target ≥ 99%", 1) +
    kpi("Order-to-cash lead", "cash_lead", "days", "Settled orders only", -1) +
    '</div><div class="layout">' +
    panel(
      "Receivables aging",
      "Outstanding canonical invoices; due date equals snapshot is current",
      bars(
        data.aging.map((x) => [x.aging_bucket, x.amount]),
        Math.max(...data.aging.map((x) => x.amount), 1),
        "money",
      ) +
        table(
          ["Bucket", "Invoices", "Balance"],
          data.aging.map(
            (x) =>
              "<tr>" +
              td(x.aging_bucket) +
              td(x.invoices, "num") +
              td(fmt(x.amount, "money"), "num") +
              "</tr>",
          ),
        ),
    ) +
    panel(
      "Collection & billing quality",
      "Point-in-time cash and controls",
      '<div class="metric-grid">' +
        metric("DSO · 90 days", c.dso, "days") +
        metric("Gross margin proxy", c.margin_pct, "pct") +
        metric("First-pass orders", c.first_pass, "pct") +
        metric("Mismatch rate", c.mismatch_rate, "pct") +
        metric("Dispute resolution", c.dispute_resolution, "days") +
        metric("Overdue", c.overdue, "money") +
        '</div><p class="notes">DSO = total filtered-book AR ÷ canonical net credit sales (3 Jul–30 Sep) × 90; independent of date-cohort filters. Margin is booked sales less planned costs, not recognized accounting profit.</p>',
    ) +
    "</div>" +
    panel(
      "Revenue by order month",
      "Same observation cut-off across cohorts",
      trend(),
      "wide-panel",
    )
  );
}
function queue() {
  let types = [...new Set(data.queue.map((e) => e.type))].sort();
  return panel(
    "Case worklist",
    "Estimated exposure is non-additive across cases. Resolve a case without changing underlying source facts.",
    '<div class="queue-tools"><input id="search" aria-label="Search order, customer or type" placeholder="Search order, customer or type" value="' +
      esc(qState.search) +
      '"><select id="severity" aria-label="Severity"><option value="">All severities</option>' +
      ["Critical", "High", "Medium"]
        .map(
          (x) =>
            "<option " +
            (qState.severity === x ? "selected" : "") +
            ">" +
            x +
            "</option>",
        )
        .join("") +
      '</select><select id="status" aria-label="Status"><option value="">All statuses</option>' +
      ["New", "Assigned", "Investigating", "Escalated", "Resolved"]
        .map(
          (x) =>
            "<option " +
            (qState.status === x ? "selected" : "") +
            ">" +
            x +
            "</option>",
        )
        .join("") +
      '</select><select id="type" aria-label="Exception type"><option value="">All types</option>' +
      types
        .map(
          (x) =>
            "<option " +
            (qState.type === x ? "selected" : "") +
            ">" +
            esc(x) +
            "</option>",
        )
        .join("") +
      '</select></div><div id="queue-table"></div>',
    "wide-panel",
  );
}
function queueTable() {
  let x = data.queue.filter(
    (e) =>
      (!qState.severity || e.severity === qState.severity) &&
      (!qState.status || e.status === qState.status) &&
      (!qState.type || e.type === qState.type) &&
      (!qState.search ||
        [e.order_id, e.customer, e.type, e.warehouse]
          .join(" ")
          .toLowerCase()
          .includes(qState.search.toLowerCase())),
  );
  let pages = Math.max(1, Math.ceil(x.length / 12));
  page = Math.min(page, pages - 1);
  $("queue-table").innerHTML =
    (x.length
      ? table(
          [
            "Case / order",
            "Severity",
            "Exposure",
            "Age",
            "Owner",
            "Status",
            "Action",
          ],
          x
            .slice(page * 12, page * 12 + 12)
            .map(
              (e) =>
                "<tr><td><strong>" +
                esc(e.type) +
                '</strong><div class="sub">' +
                esc(e.order_id) +
                " · " +
                esc(e.warehouse) +
                '</div></td><td><span class="severity ' +
                esc(e.severity) +
                '">' +
                esc(e.severity) +
                "</span></td>" +
                td(fmt(e.impact, "money"), "num") +
                td(e.age + " d", "num") +
                td(e.assignee) +
                '<td><span class="status ' +
                esc(e.status) +
                '">' +
                esc(e.status) +
                '</span></td><td><button class="smallbtn" data-case="' +
                esc(e.exception_id) +
                '">Open</button></td></tr>',
            ),
        )
      : '<div class="empty">No matching cases. Try clearing filters.</div>') +
    '<div class="pagination"><span class="sub">' +
    x.length +
    " cases · page " +
    (page + 1) +
    " of " +
    pages +
    '</span><div><button class="quiet" id="prev" ' +
    (page === 0 ? "disabled" : "") +
    '>Previous</button> <button class="quiet" id="next" ' +
    (page + 1 >= pages ? "disabled" : "") +
    ">Next</button></div></div>";
  $("prev").onclick = () => {
    page--;
    queueTable();
  };
  $("next").onclick = () => {
    page++;
    queueTable();
  };
  document
    .querySelectorAll("[data-case]")
    .forEach((b) => (b.onclick = () => openCase(b.dataset.case)));
}
function scenario() {
  return (
    '<div class="layout">' +
    panel(
      "Intervention assumptions",
      "Modeled prevention of exception handling effort; not measured savings",
      '<div class="scenario-controls"><label>Reduction in selected-cohort exception cost <strong id="reduction-v">25%</strong><input id="reduction" type="range" min="0" max="70" value="25"></label><label>One-time implementation (€) <strong id="setup-v">8k</strong><input id="setup" type="range" min="0" max="30000" step="1000" value="8000"></label><label>Annual recurring cost (€) <strong id="run-v">4k</strong><input id="run" type="range" min="0" max="20000" step="1000" value="4000"></label></div><p class="notes">Intervention: pre-invoice validation, inventory checks and standard triage. Assumptions only; no cash recovery included.</p>',
    ) +
    panel(
      "Projected economics",
      "Annualized from selected period; assumes steady volume",
      '<div id="scenario-results" aria-live="polite"></div>',
    ) +
    "</div>" +
    panel(
      "Pilot scorecard",
      "Compare like-for-like cohorts; thresholds are decision gates",
      table(
        ["KPI", "Observed simulation", "Pilot target", "Owner"],
        [
          ["OTIF", fmt(data.current.otif, "pct"), "≥ 95%", "Logistics"],
          [
            "Invoice accuracy",
            fmt(data.current.invoice_accuracy, "pct"),
            "≥ 99%",
            "Billing",
          ],
          [
            "Exception rate",
            fmt(data.current.exception_rate, "pct"),
            "≤ 10%",
            "Operations",
          ],
          [
            "Modeled cost",
            fmt(data.current.exception_cost, "money"),
            "−25% vs comparable baseline",
            "Operations",
          ],
        ].map((x) => "<tr>" + x.map((y) => td(y)).join("") + "</tr>"),
      ),
      "wide-panel",
    )
  );
}
function scenarioCalc() {
  let r = +$("reduction").value,
    s = +$("setup").value,
    run = +$("run").value,
    days =
      (new Date(data.period.end) - new Date(data.period.start)) / 864e5 + 1,
    base = (data.current.exception_cost * 365) / days,
    benefit = (base * r) / 100,
    net = benefit - run;
  $("reduction-v").textContent = r + "%";
  $("setup-v").textContent = fmt(s, "money");
  $("run-v").textContent = fmt(run, "money");
  $("scenario-results").innerHTML =
    '<div class="scenario-output"><span>Projected first-year net benefit</span><strong>' +
    fmt(net - s, "money") +
    "</strong><p>Annualized baseline " +
    fmt(base, "money") +
    " · Gross avoided cost " +
    fmt(benefit, "money") +
    "</p><p>Payback: " +
    (net > 0 ? ((s / net) * 12).toFixed(1) + " months" : "Not achieved") +
    '</p></div><p class="notes">At 0% prevention: ' +
    fmt(-run - s, "money") +
    " first-year net. No assumption of recovered revenue; not a verified outcome.</p>";
}
function quality() {
  return panel(
    "Source validation",
    "Quality audit from the last deterministic build",
    table(
      ["Source", "Rule", "Affected", "Treatment"],
      opts.quality.map(
        (x) =>
          "<tr>" +
          td(x.source) +
          td(x.rule) +
          td(x.affected, "num") +
          td(x.action) +
          "</tr>",
      ),
    ) +
      '<div class="callout">Fixed observation cut-off: ' +
      esc(opts.metadata.snapshot) +
      " · Seed " +
      esc(opts.metadata.seed) +
      " · " +
      fmt(opts.metadata.source_orders) +
      " fictional orders. Duplicate business invoices are flagged and excluded from canonical financial totals. Ground truth is separate from detectors.</div>",
    "wide-panel",
  );
}
function render() {
  if (!data) return;
  $("page-title").textContent = headers[tab][0];
  $("subtitle").textContent = headers[tab][1];
  $("crumb").textContent = headers[tab][0];
  $("nav-count").textContent = data.queue.filter(
    (x) => x.status !== "Resolved",
  ).length;
  document.querySelectorAll("[data-tab]").forEach((b) => {
    b.classList.toggle("selected", b.dataset.tab === tab);
    b.setAttribute("aria-current", b.dataset.tab === tab ? "page" : "false");
  });
  $("content").innerHTML =
    data.current.orders === 0 && tab !== "quality"
      ? '<div class="empty">No orders match the chosen cohort. Clear filters or choose a different period.</div>'
      : { overview, process, queue, finance, scenario, quality }[tab]();
  if (tab === "queue" && $("queue-table")) {
    for (let k of ["search", "severity", "status", "type"])
      $(k).addEventListener(k === "search" ? "input" : "change", () => {
        qState[k] = $(k).value;
        page = 0;
        queueTable();
      });
    queueTable();
  }
  if (tab === "scenario" && $("reduction")) {
    ["reduction", "setup", "run"].forEach((x) => ($(x).oninput = scenarioCalc));
    scenarioCalc();
  }
}
const transitions = {
  New: ["Assigned"],
  Assigned: ["Investigating", "Escalated"],
  Investigating: ["Resolved", "Escalated", "Assigned"],
  Escalated: ["Investigating", "Resolved"],
  Resolved: ["Investigating"],
};
async function openCase(id) {
  $("feedback").textContent = "";
  let e = data.queue.find((x) => x.exception_id === id);
  $("detail-content").innerHTML =
    '<div class="dialog-top"><h2>Loading case…</h2><button class="close" aria-label="Close dialog">×</button></div>';
  $("detail").showModal();
  $("detail-content").querySelector(".close").onclick = () =>
    $("detail").close();
  try {
    let [h, o] = await Promise.all([
      api("/api/history?" + new URLSearchParams({ id })),
      api("/api/order?" + new URLSearchParams({ id: e.order_id })),
    ]);
    $("detail-content").innerHTML =
      '<div class="dialog-top"><div><span class="severity ' +
      esc(e.severity) +
      '">' +
      esc(e.severity) +
      "</span><h2>" +
      esc(e.type) +
      " · " +
      esc(e.order_id) +
      "</h2><p>" +
      esc(e.customer) +
      " · " +
      esc(e.warehouse) +
      " · " +
      esc(e.age) +
      ' days old</p></div><button class="close" aria-label="Close dialog">×</button></div><div class="callout"><strong>Recommended next action:</strong> ' +
      esc(e.action) +
      '</div><div class="metric-grid">' +
      metric("Estimated exposure", e.impact, "money") +
      metric("Modeled case cost", e.cost, "money") +
      metric("Outstanding AR", o.order.outstanding, "money") +
      '</div><h3 style="margin-top:18px">Order evidence</h3>' +
      table(
        ["Product", "Ordered", "Shipped", "Delivered"],
        o.lines.map(
          (x) =>
            "<tr>" +
            td(x.product) +
            td(x.quantity) +
            td(x.shipped_qty) +
            td(x.delivered_qty) +
            "</tr>",
        ),
      ) +
      table(
        ["Invoice", "Net sales", "Outstanding", "Duplicate of"],
        o.invoices.map(
          (x) =>
            "<tr>" +
            td(x.invoice_id) +
            td(fmt(x.net_sales, "money")) +
            td(fmt(x.outstanding, "money")) +
            td(x.duplicate_of) +
            "</tr>",
        ),
      ) +
      table(
        ["Remittance", "Invoice", "Allocated amount", "Payment date"],
        o.allocations.map(
          (x) =>
            "<tr>" +
            td(x.payment_id) +
            td(x.invoice_id) +
            td(fmt(x.amount, "money")) +
            td(x.payment_date) +
            "</tr>",
        ),
      ) +
      '<form id="case-form"><div class="detail-grid"><label>Next status<select id="next-status">' +
      transitions[e.status].map((x) => "<option>" + x + "</option>").join("") +
      '</select></label><label>Assign team<select id="assignee">' +
      [
        "Order desk",
        "Inventory",
        "Logistics",
        "Billing",
        "Credit control",
        "Operations lead",
      ]
        .map(
          (x) =>
            "<option " +
            (x === e.assignee ? "selected" : "") +
            ">" +
            x +
            "</option>",
        )
        .join("") +
      '</select></label><label class="wide">Investigation / resolution note<textarea id="note" required minlength="3" maxlength="500" placeholder="Record the evidence and next step"></textarea></label></div><button class="primary" type="submit">Save case update</button><p id="case-error" role="alert"></p></form><h3 style="margin-top:20px">Resolution history</h3>' +
      (h.length
        ? h
            .map(
              (x) =>
                '<div class="history-item"><strong>' +
                esc(x.old_status) +
                " → " +
                esc(x.new_status) +
                " · " +
                esc(x.assignee) +
                "</strong>" +
                esc(x.note) +
                '<div class="sub">' +
                esc(x.changed_at) +
                "</div></div>",
            )
            .join("")
        : '<p class="notes">No case updates yet.</p>');
    $("detail-content").querySelector(".close").onclick = () =>
      $("detail").close();
    $("case-form").onsubmit = async (ev) => {
      ev.preventDefault();
      try {
        await api("/api/workflow", {
          exception_id: id,
          status: $("next-status").value,
          assignee: $("assignee").value,
          note: $("note").value,
          version: e.version,
        });
        $("detail").close();
        await load();
        $("feedback").textContent =
          "Case update saved to the local resolution history.";
      } catch (err) {
        $("case-error").textContent = err.message;
      }
    };
  } catch (err) {
    $("detail-content").innerHTML =
      '<div class="dialog-top"><h2>Unable to load case</h2><button class="close" aria-label="Close dialog">×</button></div><p>' +
      esc(err.message) +
      "</p>";
    $("detail-content").querySelector(".close").onclick = () =>
      $("detail").close();
  }
}
document.querySelectorAll("[data-tab]").forEach(
  (b) =>
    (b.onclick = () => {
      tab = b.dataset.tab;
      render();
    }),
);
$("filters").onsubmit = (e) => {
  e.preventDefault();
  load();
};
$("reset").onclick = () => {
  $("start").value = "2026-07-01";
  $("end").value = "2026-09-30";
  ["warehouse", "customer", "product"].forEach((x) => ($(x).value = ""));
  load();
};
(async () => {
  try {
    opts = await api("/api/options");
    selectOptions("warehouse", opts.warehouses);
    selectOptions("customer", opts.customers);
    selectOptions("product", opts.products);
    await load();
  } catch (e) {
    $("feedback").textContent = e.message;
    $("content").innerHTML =
      '<div class="empty">Start the local demo server and rebuild the seed if needed.</div>';
  }
})();
