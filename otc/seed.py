"""Deterministic, fictional raw source exports; no external data."""

import csv, random, argparse, re
from datetime import date, timedelta
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP

SNAPSHOT = date(2026, 9, 30)
SEED = 260930
D = Decimal


def money(x):
    return D(x).quantize(D(".01"), rounding=ROUND_HALF_UP)


SCHEMA = {
    "customers": "customer_id:VARCHAR,name:VARCHAR,segment:VARCHAR,location_id:VARCHAR,terms_days:INTEGER",
    "locations": "location_id:VARCHAR,city:VARCHAR,region:VARCHAR",
    "suppliers": "supplier_id:VARCHAR,name:VARCHAR",
    "warehouses": "warehouse_id:VARCHAR,name:VARCHAR,location_id:VARCHAR",
    "products": "product_id:VARCHAR,name:VARCHAR,category:VARCHAR,supplier_id:VARCHAR,list_price:DECIMAL(14,2),unit_cost:DECIMAL(14,2)",
    "orders": "order_id:VARCHAR,customer_id:VARCHAR,warehouse_id:VARCHAR,order_date:DATE,promised_date:DATE,status:VARCHAR",
    "order_lines": "line_id:VARCHAR,order_id:VARCHAR,product_id:VARCHAR,quantity:INTEGER,unit_price:DECIMAL(14,2),discount:DECIMAL(5,2),unit_cost:DECIMAL(14,2)",
    "shipments": "shipment_id:VARCHAR,line_id:VARCHAR,quantity:INTEGER,shipped_date:DATE,delivered_date:DATE",
    "invoices": "invoice_id:VARCHAR,order_id:VARCHAR,invoice_date:DATE,due_date:DATE,duplicate_of:VARCHAR",
    "invoice_lines": "invoice_line_id:VARCHAR,invoice_id:VARCHAR,line_id:VARCHAR,quantity:INTEGER,unit_price:DECIMAL(14,2)",
    "credits": "credit_id:VARCHAR,invoice_id:VARCHAR,credit_date:DATE,amount:DECIMAL(14,2)",
    "payments": "payment_id:VARCHAR,customer_id:VARCHAR,payment_date:DATE,amount:DECIMAL(14,2)",
    "allocations": "allocation_id:VARCHAR,payment_id:VARCHAR,invoice_id:VARCHAR,amount:DECIMAL(14,2)",
    "disputes": "dispute_id:VARCHAR,invoice_id:VARCHAR,opened_date:DATE,resolved_date:DATE,reason:VARCHAR",
    "events": "event_id:VARCHAR,order_id:VARCHAR,event_date:DATE,event_type:VARCHAR,detail:VARCHAR",
    "ground_truth": "truth_id:VARCHAR,order_id:VARCHAR,exception_type:VARCHAR,detail:VARCHAR",
}


def schema_fields(name):
    return dict(x.split(":") for x in re.split(r",(?=[a-z_]+:)", SCHEMA[name]))


def columns(name):
    return list(schema_fields(name))


def generate(out: Path, seed=SEED, n=1500):
    r = random.Random(seed)
    out.mkdir(parents=True, exist_ok=True)
    t = {k: [] for k in SCHEMA}

    def add(k, *v):
        t[k].append(v)

    def truth(o, e, detail):
        add("ground_truth", f"T{len(t['ground_truth']) + 1:05}", o, e, detail)

    for i, (city, region) in enumerate(
        [
            ("Lyon", "East"),
            ("Tours", "West"),
            ("Lille", "North"),
            ("Clermont-Ferrand", "Central"),
            ("Bordeaux", "West"),
            ("Nantes", "West"),
        ],
        1,
    ):
        add("locations", f"L{i}", city, region)
    for i in range(1, 7):
        add("suppliers", f"S{i}", f"Fictional Supply {i:02}")
    for i, nm in enumerate(["Lyon Central", "Tours West", "Lille North"], 1):
        add("warehouses", f"W{i}", nm, f"L{i}")
    for i in range(1, 81):
        add(
            "customers",
            f"C{i:03}",
            f"Fictional Account {i:03}",
            r.choice(["SME", "Mid-market", "Enterprise"]),
            f"L{r.randint(1, 6)}",
            r.choice([30, 30, 45, 60]),
        )
    for i in range(1, 37):
        cost = D(r.randint(12, 180))
        price = money(cost * D(str(r.choice([1.25, 1.4, 1.6, 1.8]))))
        add(
            "products",
            f"P{i:03}",
            f"{['Bearing', 'Valve', 'Cable', 'Sensor', 'Fastener', 'Filter'][i % 6]} {i:02}",
            ["Industrial", "Electrical", "Maintenance"][i % 3],
            f"S{1 + i % 6}",
            price,
            cost,
        )
    pending = []
    for i in range(1, n + 1):
        o = f"O{i:05}"
        cust = r.choice(t["customers"])
        wh = r.choices(["W1", "W2", "W3"], [0.46, 0.33, 0.21])[0]
        day = date(2026, 1, 1) + timedelta(
            days=r.randrange((SNAPSHOT - date(2026, 1, 1)).days + 1)
        )
        promised = day + timedelta(days=r.randint(4, 9))
        # Correlated mechanisms intentionally injected; not causal evidence in real businesses.
        cancel = r.random() < 0.025
        stock = not cancel and r.random() < (0.19 if wh == "W2" else 0.065)
        missing = not cancel and r.random() < 0.035
        partial = not cancel and not missing and r.random() < 0.055
        delay = not cancel and not missing and (stock or r.random() < 0.12)
        p_error = not cancel and r.random() < 0.055
        q_error = not cancel and r.random() < 0.035
        duplicate = not cancel and r.random() < 0.025
        status = "cancelled" if cancel else "accepted"
        add("orders", o, cust[0], wh, day, promised, status)
        if cancel:
            truth(o, "Cancellation", "Source order cancelled")
        if stock:
            add(
                "events",
                f"E{len(t['events']) + 1}",
                o,
                day + timedelta(days=1),
                "stockout",
                "Inventory exception signal",
            )
            if day + timedelta(days=1) <= SNAPSHOT:
                truth(o, "Stockout", "Inventory event observed by cut-off")
        lines = []
        all_delivered = []
        full = True
        total = D(0)
        for j in range(1, r.randint(1, 3) + 1):
            p = r.choice(t["products"])
            qty = r.randint(2, 30)
            discount = D(str(r.choice([0, 0, 0.05, 0.1])))
            lid = f"{o}-{j}"
            net_price = money(p[4] * (1 - discount))
            add("order_lines", lid, o, p[0], qty, p[4], discount, p[5])
            lines.append((lid, qty, net_price))
            if cancel:
                continue
            if missing and j == 1:
                full = False
                continue
            delivered = promised + timedelta(
                days=r.randint(2, 12) if delay else -r.randint(0, 3)
            )
            if partial and j == 1:
                chunks = [qty // 2]
                full = False
            elif qty >= 4 and r.random() < 0.25:
                chunks = [qty // 2, qty - qty // 2]
            else:
                chunks = [qty]
            for k, chunk in enumerate(chunks):
                dt = delivered + timedelta(days=k if delay else -k)
                shipped = max(day, dt - timedelta(days=2))
                # Missing delivery timestamp means shipment is not confirmed delivered.
                actual = dt if dt <= SNAPSHOT else None
                if shipped <= SNAPSHOT:
                    add(
                        "shipments",
                        f"SH{len(t['shipments']) + 1:06}",
                        lid,
                        chunk,
                        shipped,
                        actual,
                    )
                if actual:
                    all_delivered.append(actual)
                else:
                    full = False
        if not cancel and promised <= SNAPSHOT:
            if not full:
                truth(
                    o,
                    "Delivery shortfall",
                    "Not fully delivered by snapshot, promise due",
                )
            elif max(all_delivered) > promised:
                truth(o, "Late delivery", "Full delivery after promised date")
        if cancel:
            continue
        # Invoice intentionally may be raised before physical delivery.
        inv_date = day + timedelta(days=3)
        if inv_date > SNAPSHOT:
            continue
        inv = f"I{i:05}"
        due = inv_date + timedelta(days=cust[4])
        add("invoices", inv, o, inv_date, due, None)
        for j, (lid, qty, price) in enumerate(lines, 1):
            billed = qty + 1 if q_error and j == 1 else qty
            ip = money(price * D("1.12")) if p_error and j == 1 else price
            add("invoice_lines", f"{inv}-{j}", inv, lid, billed, ip)
            total += billed * ip
        if p_error:
            truth(
                o, "Price mismatch", "First line invoiced at 112% of agreed net price"
            )
        if q_error:
            truth(o, "Quantity mismatch", "First invoice line overbilled by one unit")
        if duplicate:
            dup = inv + "D"
            add("invoices", dup, o, inv_date, due, inv)
            for row in [x for x in t["invoice_lines"] if x[1] == inv]:
                add("invoice_lines", row[0] + "D", dup, *row[2:])
            truth(
                o,
                "Duplicate invoice",
                "Duplicate business document linked to canonical invoice",
            )
        credit = D(0)
        if r.random() < 0.035 and inv_date + timedelta(days=5) <= SNAPSHOT:
            credit = money(total * D(".05"))
            add("credits", f"CR{i:05}", inv, inv_date + timedelta(days=5), credit)
        net = total - credit
        if p_error or q_error:
            opened = inv_date + timedelta(days=2)
            if opened <= SNAPSHOT:
                resolved = (
                    opened + timedelta(days=r.randint(3, 25))
                    if r.random() < 0.68
                    else None
                )
                if resolved and resolved > SNAPSHOT:
                    resolved = None
                add(
                    "disputes", f"D{i:05}", inv, opened, resolved, "Billing discrepancy"
                )
        mode = r.choices(
            ["full", "split", "partial", "none"], [0.65, 0.18, 0.10, 0.07]
        )[0]
        paydate = due + timedelta(days=r.randint(-15, 25))
        paid = D(0)
        amounts = (
            [net]
            if mode == "full"
            else [money(net * D(".45")), net - money(net * D(".45"))]
            if mode == "split"
            else [money(net * D(".4"))]
            if mode == "partial"
            else []
        )
        for j, amount in enumerate(amounts):
            pd = paydate + timedelta(days=j * 12)
            if pd <= SNAPSHOT and amount > 0:
                pending.append((cust[0], pd, inv, amount))
                paid += amount
        if D(0) < paid < net:
            truth(o, "Partial payment", "Positive allocated cash below net invoice")
        if due < SNAPSHOT and paid < net:
            truth(o, "Overdue invoice", "Unpaid balance after contractual due date")
    # One remittance can allocate to multiple invoices for the same customer/date.
    groups = {}
    for c, dt, inv, amt in pending:
        groups.setdefault((c, dt), []).append((inv, amt))
    for k, ((c, dt), rows) in enumerate(sorted(groups.items()), 1):
        pid = f"PAY{k:05}"
        add("payments", pid, c, dt, sum(x[1] for x in rows))
        for inv, amt in rows:
            add("allocations", f"A{len(t['allocations']) + 1:06}", pid, inv, amt)
    # Exact raw extract duplicate; invalid date row; explicit missing actual deliveries above.
    if t["shipments"]:
        t["shipments"].append(t["shipments"][0])
        x = t["shipments"][0]
        add("shipments", "SH_BAD_DATE", x[1], 1, x[3], x[3] - timedelta(days=1))
        add("shipments", "SH_BAD_QTY", x[1], 1000000, x[3], x[4])
    for name, rows in t.items():
        with (out / f"{name}.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(columns(name))
            w.writerows(rows)
    return {k: len(v) for k, v in t.items()}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=Path("data/raw"))
    p.add_argument("--seed", type=int, default=SEED)
    p.add_argument("--orders", type=int, default=1500)
    a = p.parse_args()
    print(generate(a.out, a.seed, a.orders))
