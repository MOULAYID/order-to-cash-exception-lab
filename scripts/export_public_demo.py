"""Export a static, browser-local demo from a fresh deterministic synthetic database."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from datetime import timedelta
from otc.analytics import choose, metrics, options
from otc.db import ROOT, build, connect
from otc.server import serialize

DEST = ROOT / "docs" / "demo"

def write(name, obj):
    (DEST / name).write_text(
        json.dumps(obj, default=serialize, ensure_ascii=False, separators=(",", ":"), allow_nan=False),
        encoding="utf-8"
    )

def packed(con, sql):
    cur = con.execute(sql)
    return {"columns": [c[0] for c in cur.description], "rows": cur.fetchall()}

def main():
    DEST.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "demo.duckdb"
        build(path)
        with connect(path) as con:
            con.execute("SET threads=2")
            write("options.json", options(con))
            write("orders.json", packed(con, """SELECT order_id,customer_id,warehouse_id,order_date,status,customer,warehouse,units,delivered_units,full_delivery,otif,last_delivery,first_ship,planned_cost,invoice_count,duplicate_count,wrong_count,revenue,outstanding,overdue,open_disputes,disputes,resolution_days,resolved_count,stockout_count,matured,delivery_days,cash_days,unfulfilled_value,backlog_days FROM order_fact ORDER BY order_id"""))
            write("cases.json", packed(con, "SELECT * FROM exceptions ORDER BY exception_id"))
            write("lines.json", packed(con, "SELECT l.order_id,l.product_id,p.name AS product,l.quantity,l.shipped_qty,l.delivered_qty FROM line_delivery l JOIN products p USING(product_id) ORDER BY line_id"))
            write("invoices.json", packed(con, "SELECT order_id,invoice_id,invoice_date,duplicate_of,net_sales,outstanding,aging_bucket FROM invoice_fact ORDER BY invoice_id"))
            write("allocations.json", packed(con, "SELECT i.order_id,a.payment_id,a.invoice_id,a.amount,p.payment_date FROM allocations a JOIN payments p USING(payment_id) JOIN invoices i USING(invoice_id) ORDER BY allocation_id"))
            fixtures = [
                {},
                {"start":"2026-01-01","end":"2026-09-30"},
                {"warehouse":"W2"},
                {"customer":"C001"},
                {"product":"P001"},
                {"warehouse":"W1","product":"P002","start":"2026-03-01","end":"2026-06-30"},
                {"start":"2025-01-01","end":"2025-01-31"}
            ]
            proof=[]
            for x in fixtures:
                a=x.get("start","2026-07-01");b=x.get("end","2026-09-30")
                dims={k:v for k,v in x.items() if k not in {"start","end"}}
                first,last=choose(con,a,b,**dims)
                current=metrics(con)
                choose(con,str(first-timedelta(days=(last-first).days+1)),str(first-timedelta(days=1)),**dims)
                proof.append({"filter":x,"current":current,"previous":metrics(con)})
                print("Verified SQL fixture",x,flush=True)
            (ROOT/"tests"/"public_demo_fixtures.json").write_text(json.dumps(proof,default=serialize,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")
    index=(ROOT/"web"/"index.html").read_text()
    index=index.replace('href="/style.css"', 'href="./style.css"').replace('src="/app.js"', 'src="./app.js"')
    index=index.replace('<script src="./app.js"></script>', '<script src="./adapter.js"></script>\n    <script src="./app.js"></script>')
    index=index.replace("Fictional data · Local only", "Fictional data · Browser-local")
    index=index.replace("◇ SYNTHETIC DATA", "◇ PUBLIC SYNTHETIC DEMO")
    index=index.replace("From order intake to collection — identify where value gets stuck.", "From order intake to collection — identify where value gets stuck.")
    index=index.replace('<form id="filters"', '<p class="demo-info" style="margin:0 0 16px;font-size:13px;color:#516b76">Public demonstration · All metrics derive from the fictional snapshot. Case changes stay in this browser; no live orders or payments. <a href="https://github.com/MOULAYID/order-to-cash-exception-lab" style="color:#0a6d66;font-weight:700">View source and BA documentation</a>.</p>\n        <form id="filters"')
    (DEST/"index.html").write_text(index,encoding="utf-8")
    app=(ROOT/"web"/"app.js").read_text()
    start=app.index('async function api(url, body) {')
    end=app.index('function selectOptions',start)
    app=app[:start]+"async function api(url, body) { return OtcStatic.api(url, body); }\n"+app[end:]
    (DEST/"app.js").write_text(app,encoding="utf-8")
    (DEST/"style.css").write_bytes((ROOT/"web"/"style.css").read_bytes())
    print("Exported static demo:", DEST)
if __name__=="__main__":
    main()
