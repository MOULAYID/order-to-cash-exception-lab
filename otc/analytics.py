"""Parameterized cohort selection and weighted KPI results."""

from datetime import date, timedelta
from .db import ROOT

SNAPSHOT = date(2026, 9, 30)


def rows(con, q, params=None):
    cur = con.execute(q, params or [])
    names = [x[0] for x in cur.description]
    return [dict(zip(names, x)) for x in cur.fetchall()]


def choose(con, start, end, warehouse="", customer="", product=""):
    start = date.fromisoformat(start)
    end = date.fromisoformat(end)
    if start > end or end > SNAPSHOT or (end - start).days > 366:
        raise ValueError(
            "Choose a valid period ending on or before 2026-09-30 (max 367 days)."
        )
    # Parameter bindings (not user SQL); temp table allows fixed reusable view SQL.
    con.execute(
        "CREATE OR REPLACE TEMP TABLE selection(start_date DATE,end_date DATE,warehouse VARCHAR,customer VARCHAR,product VARCHAR)"
    )
    con.execute(
        "INSERT INTO selection VALUES (?,?,?,?,?)",
        [start, end, warehouse, customer, product],
    )
    con.execute("""CREATE OR REPLACE TEMP VIEW universe AS SELECT o.* FROM order_fact o,selection s WHERE
    (s.warehouse='' OR o.warehouse_id=s.warehouse) AND (s.customer='' OR o.customer_id=s.customer)
    AND (s.product='' OR EXISTS(SELECT 1 FROM order_lines l WHERE l.order_id=o.order_id AND l.product_id=s.product));
    CREATE OR REPLACE TEMP VIEW cohort AS SELECT u.* FROM universe u,selection s WHERE u.order_date BETWEEN s.start_date AND s.end_date;
    CREATE OR REPLACE TEMP VIEW cohort_exceptions AS SELECT e.* FROM exceptions e JOIN cohort c USING(order_id);""")
    return start, end


def ratio(n, d, mult=100):
    return round(float(n) * mult / float(d), 2) if d and n is not None else None


def metrics(con):
    k = rows(con, (ROOT / "sql/kpis.sql").read_text())[0]
    e = rows(
        con,
        "SELECT count(*) AS cases,count(DISTINCT order_id) AS affected,coalesce(sum(cost),0) AS exception_cost FROM cohort_exceptions",
    )[0]
    k.update(e)
    k.update(
        otif=ratio(k["due_ontime"], k["due_orders"]),
        on_time=ratio(k["due_ontime"], k["due_full"]),
        fill_rate=ratio(k["delivered_due_units"], k["due_units"]),
        exception_rate=ratio(k["affected"], k["orders"]),
        invoice_accuracy=ratio(k["invoices"] - k["mismatch_invoices"], k["invoices"]),
        mismatch_rate=ratio(k["mismatch_invoices"], k["invoices"]),
        first_pass=ratio(k["first_pass_orders"], k["invoiced_orders"]),
        dispute_resolution=ratio(k["resolution_days"], k["resolved_disputes"], 1),
        margin_pct=ratio(k["gross_margin_proxy"], k["revenue"]),
    )
    dso = rows(
        con,
        """SELECT coalesce(sum(invoice_fact.outstanding),0) AS dso_ar,coalesce(sum(net_sales) FILTER(WHERE invoice_date BETWEEN DATE '2026-07-03' AND DATE '2026-09-30'),0) AS dso_sales
    FROM invoice_fact JOIN universe USING(order_id) WHERE duplicate_of IS NULL""",
    )[0]
    k.update(dso)
    k["dso"] = ratio(k["dso_ar"], k["dso_sales"], 90)
    return k


def dashboard(
    con, start="2026-07-01", end="2026-09-30", warehouse="", customer="", product=""
):
    a, b = choose(con, start, end, warehouse, customer, product)
    current = metrics(con)
    duration = (b - a).days + 1
    choose(
        con,
        str(a - timedelta(days=duration)),
        str(a - timedelta(days=1)),
        warehouse,
        customer,
        product,
    )
    previous = metrics(con)
    choose(con, start, end, warehouse, customer, product)
    result = {
        "current": current,
        "previous": previous,
        "period": {
            "start": start,
            "end": end,
            "previous_start": str(a - timedelta(days=duration)),
            "previous_end": str(a - timedelta(days=1)),
            "snapshot": str(SNAPSHOT),
        },
    }
    result["pareto"] = rows(
        con,
        "SELECT type,count(*) AS cases,sum(cost) AS estimated_cost,sum(impact) AS exposure FROM cohort_exceptions GROUP BY type ORDER BY cases DESC,type",
    )
    result["severity"] = rows(
        con,
        "SELECT severity,count(*) AS cases,count(DISTINCT order_id) AS affected,sum(cost) AS estimated_cost FROM cohort_exceptions GROUP BY severity ORDER BY CASE severity WHEN 'Critical' THEN 0 WHEN 'High' THEN 1 ELSE 2 END",
    )
    result["warehouses"] = rows(
        con,
        """SELECT warehouse,count(*) AS orders,count(*) FILTER(WHERE stockout_count>0) AS stockouts,count(*) FILTER(WHERE matured) AS due,count(*) FILTER(WHERE matured AND otif) AS success,avg(delivery_days) AS delivery_days FROM cohort GROUP BY warehouse ORDER BY warehouse""",
    )
    result["aging"] = rows(
        con,
        "SELECT aging_bucket,sum(i.outstanding) AS amount,count(*) AS invoices FROM invoice_fact i JOIN cohort c USING(order_id) WHERE duplicate_of IS NULL AND i.outstanding>0 GROUP BY aging_bucket ORDER BY CASE aging_bucket WHEN 'Current' THEN 0 WHEN '1–30' THEN 1 WHEN '31–60' THEN 2 WHEN '61–90' THEN 3 ELSE 4 END",
    )
    result["monthly"] = rows(
        con,
        """SELECT strftime(order_date,'%Y-%m') AS month,count(*) AS orders,sum(revenue) AS revenue,sum(overdue) AS overdue,count(*) FILTER(WHERE matured) AS due,count(*) FILTER(WHERE matured AND otif) AS success FROM cohort GROUP BY month ORDER BY month""",
    )
    result["backlog_buckets"] = rows(
        con,
        """SELECT CASE WHEN backlog_days<=7 THEN '0–7' WHEN backlog_days<=30 THEN '8–30' ELSE '31+' END AS bucket,count(*) AS orders FROM cohort WHERE backlog_days IS NOT NULL GROUP BY bucket ORDER BY min(backlog_days)""",
    )
    result["products"] = rows(
        con,
        """SELECT p.name AS product,count(DISTINCT c.order_id) AS orders,count(DISTINCT e.order_id) AS affected FROM cohort c JOIN order_lines l USING(order_id) JOIN products p USING(product_id) LEFT JOIN cohort_exceptions e ON e.order_id=c.order_id GROUP BY p.name ORDER BY affected DESC,product LIMIT 12""",
    )
    result["customers"] = rows(
        con,
        """SELECT customer,count(*) AS orders,count(*) FILTER(WHERE EXISTS(SELECT 1 FROM cohort_exceptions e WHERE e.order_id=c.order_id)) AS affected,sum(overdue) AS overdue FROM cohort c GROUP BY customer ORDER BY overdue DESC LIMIT 12""",
    )
    result["queue"] = rows(
        con,
        """SELECT e.*,coalesce(w.status,'New') AS status,coalesce(w.assignee,e.owner) AS assignee,coalesce(w.version,0) AS version,w.note FROM cohort_exceptions e LEFT JOIN workflow w USING(exception_id) ORDER BY CASE severity WHEN 'Critical' THEN 0 WHEN 'High' THEN 1 ELSE 2 END,impact DESC,exception_id""",
    )
    return result


def options(con):
    return {
        "warehouses": rows(
            con, "SELECT warehouse_id AS id,name FROM warehouses ORDER BY name"
        ),
        "customers": rows(
            con, "SELECT customer_id AS id,name FROM customers ORDER BY name"
        ),
        "products": rows(
            con, "SELECT product_id AS id,name FROM products ORDER BY name"
        ),
        "quality": rows(
            con, "SELECT * FROM quality_audit WHERE affected>0 ORDER BY source,rule"
        ),
        "metadata": rows(con, "SELECT * FROM metadata")[0],
    }
