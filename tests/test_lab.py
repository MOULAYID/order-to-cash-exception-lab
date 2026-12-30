import unittest, tempfile, hashlib, threading, json
from pathlib import Path
from urllib.request import build_opener, ProxyHandler, Request
from urllib.error import HTTPError
from http.server import HTTPServer
from otc.db import build, connect
from otc.seed import generate
from otc.analytics import dashboard
from otc.workflow import update, history
from otc.server import handler


class SeedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.tmp.name) / "lab.duckdb"
        build(cls.path)
        cls.c = connect(cls.path)

    @classmethod
    def tearDownClass(cls):
        cls.c.close()
        cls.tmp.cleanup()

    def scalar(self, q):
        return self.c.execute(q).fetchone()[0]

    def test_seed_reproducibility(self):
        a, b = Path(self.tmp.name) / "a", Path(self.tmp.name) / "b"
        generate(a, n=30)
        generate(b, n=30)
        self.assertEqual(
            {
                p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in a.glob("*.csv")
            },
            {
                p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in b.glob("*.csv")
            },
        )

    def test_ground_truth_exact_match(self):
        self.assertEqual(
            self.scalar(
                "SELECT count(*) FROM (SELECT order_id,type FROM exceptions EXCEPT SELECT order_id,exception_type FROM ground_truth)"
            ),
            0,
        )
        self.assertEqual(
            self.scalar(
                "SELECT count(*) FROM (SELECT order_id,exception_type FROM ground_truth EXCEPT SELECT order_id,type FROM exceptions)"
            ),
            0,
        )
        self.assertEqual(self.scalar("SELECT count(*) FROM exceptions"), 1136)

    def test_dedup_quarantine_and_nulls(self):
        self.assertEqual(
            self.scalar(
                "SELECT affected FROM quality_audit WHERE source='shipments' AND rule='duplicate source key'"
            ),
            1,
        )
        self.assertEqual(self.scalar("SELECT count(*) FROM quarantine_shipments"), 2)
        self.assertGreater(
            self.scalar("SELECT count(*) FROM shipments WHERE delivered_date IS NULL"),
            0,
        )
        self.assertEqual(
            self.scalar(
                "SELECT count(*) FROM shipments WHERE delivered_date<shipped_date"
            ),
            0,
        )
        self.assertEqual(
            self.scalar("SELECT count(*)-count(distinct shipment_id) FROM shipments"), 0
        )

    def test_referential_integrity(self):
        links = [
            ("customers", "location_id", "locations", "location_id"),
            ("warehouses", "location_id", "locations", "location_id"),
            ("products", "supplier_id", "suppliers", "supplier_id"),
            ("orders", "customer_id", "customers", "customer_id"),
            ("orders", "warehouse_id", "warehouses", "warehouse_id"),
            ("order_lines", "order_id", "orders", "order_id"),
            ("order_lines", "product_id", "products", "product_id"),
            ("shipments", "line_id", "order_lines", "line_id"),
            ("invoices", "order_id", "orders", "order_id"),
            ("invoice_lines", "invoice_id", "invoices", "invoice_id"),
            ("invoice_lines", "line_id", "order_lines", "line_id"),
            ("credits", "invoice_id", "invoices", "invoice_id"),
            ("allocations", "payment_id", "payments", "payment_id"),
            ("allocations", "invoice_id", "invoices", "invoice_id"),
            ("payments", "customer_id", "customers", "customer_id"),
            ("disputes", "invoice_id", "invoices", "invoice_id"),
            ("events", "order_id", "orders", "order_id"),
        ]
        for child, fk, parent, pk in links:
            with self.subTest(child=child, fk=fk):
                self.assertEqual(
                    self.scalar(
                        f"SELECT count(*) FROM {child} c LEFT JOIN {parent} p ON c.{fk}=p.{pk} WHERE p.{pk} IS NULL"
                    ),
                    0,
                )

    def test_many_to_many_allocations_conserve_cash(self):
        self.assertEqual(
            self.scalar(
                "SELECT count(*) FROM (SELECT p.payment_id,p.amount,sum(a.amount) allocated FROM payments p JOIN allocations a USING(payment_id) GROUP BY p.payment_id,p.amount HAVING p.amount<>sum(a.amount))"
            ),
            0,
        )
        self.assertGreater(
            self.scalar(
                "SELECT count(*) FROM (SELECT payment_id FROM allocations GROUP BY payment_id HAVING count(distinct invoice_id)>1)"
            ),
            0,
        )
        self.assertGreater(
            self.scalar(
                "SELECT count(*) FROM (SELECT invoice_id FROM allocations GROUP BY invoice_id HAVING count(distinct payment_id)>1)"
            ),
            0,
        )

    def test_financial_reconciliation(self):
        self.assertEqual(
            self.scalar(
                "SELECT sum(net_sales-paid-outstanding) FROM invoice_fact WHERE duplicate_of IS NULL"
            ),
            0,
        )
        self.assertEqual(
            self.scalar("SELECT sum(revenue) FROM order_fact"),
            self.scalar(
                "SELECT sum(net_sales) FROM invoice_fact WHERE duplicate_of IS NULL"
            ),
        )
        self.assertEqual(
            self.scalar("SELECT sum(outstanding) FROM order_fact"),
            self.scalar(
                "SELECT sum(outstanding) FROM invoice_fact WHERE duplicate_of IS NULL"
            ),
        )

    def test_order_and_line_grain(self):
        self.assertEqual(self.scalar("SELECT count(*) FROM order_fact"), 1500)
        self.assertEqual(
            self.scalar("SELECT count(*) FROM line_delivery"),
            self.scalar("SELECT count(*) FROM order_lines"),
        )
        self.assertEqual(
            self.scalar(
                "SELECT count(*) FROM line_delivery WHERE delivered_qty>quantity OR ontime_qty>delivered_qty"
            ),
            0,
        )

    def test_weighted_totals_and_filter(self):
        d = dashboard(self.c, "2026-01-01", "2026-09-30")
        k = d["current"]
        self.assertAlmostEqual(
            k["otif"],
            100
            * sum(x["success"] for x in d["warehouses"])
            / sum(x["due"] for x in d["warehouses"]),
            2,
        )
        self.assertEqual(k["cases"], sum(x["cases"] for x in d["pareto"]))
        self.assertAlmostEqual(
            float(k["outstanding"]), sum(float(x["amount"]) for x in d["aging"]), 2
        )
        self.assertEqual(
            dashboard(self.c, warehouse="W1")["current"]["orders"],
            self.scalar(
                "SELECT count(*) FROM order_fact WHERE warehouse_id='W1' AND order_date>='2026-07-01'"
            ),
        )

    def test_empty_and_invalid_filters(self):
        k = dashboard(self.c, warehouse="no such facility")["current"]
        self.assertEqual(k["orders"], 0)
        self.assertIsNone(k["otif"])
        self.assertIsNone(k["dso"])
        with self.assertRaises(ValueError):
            dashboard(self.c, "2026-10-01", "2026-09-30")
        with self.assertRaises(ValueError):
            dashboard(self.c, "2026-01-01", "2026-10-01")

    def test_workflow_history_and_stale_version(self):
        e = self.scalar(
            "SELECT exception_id FROM exceptions ORDER BY exception_id LIMIT 1"
        )
        update(self.c, e, "Assigned", "Billing", "Assigned for review", 0)
        with self.assertRaises(ValueError):
            update(self.c, e, "Investigating", "Billing", "Old version", 0)
        with self.assertRaises(ValueError):
            update(self.c, e, "Resolved", "Billing", "Jump not permitted", 1)
        update(self.c, e, "Investigating", "Billing", "Checked canonical line", 1)
        update(self.c, e, "Escalated", "Operations lead", "Requires review", 2)
        update(self.c, e, "Resolved", "Billing", "Simulated correction verified", 3)
        self.assertEqual(
            [x["new_status"] for x in history(self.c, e)],
            ["Assigned", "Investigating", "Escalated", "Resolved"],
        )
        self.assertEqual(self.scalar("SELECT count(*) FROM exceptions"), 1136)

    def test_dso_independent_of_order_cohort(self):
        self.assertEqual(
            dashboard(self.c, "2026-01-01", "2026-03-31")["current"]["dso"],
            dashboard(self.c)["current"]["dso"],
        )

    def test_api_routes_and_validation(self):
        # API server uses separate connection; close main connection while testing.
        self.c.close()
        srv = HTTPServer(("127.0.0.1", 0), handler(self.path))
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        opener = build_opener(ProxyHandler({}))
        base = f"http://127.0.0.1:{srv.server_port}"
        try:

            def get(path):
                return json.load(opener.open(base + path))

            self.assertEqual(get("/api/options")["metadata"]["seed"], 260930)
            d = get("/api/dashboard")
            self.assertEqual(d["current"]["orders"], 477)
            e = d["queue"][0]
            self.assertEqual(
                get("/api/order?id=" + e["order_id"])["order"]["order_id"],
                e["order_id"],
            )
            self.assertIsInstance(
                get("/api/history?id=" + e["exception_id"].replace(" ", "%20")), list
            )
            req = Request(
                base + "/api/workflow",
                data=json.dumps(
                    dict(
                        exception_id=e["exception_id"],
                        status="Assigned",
                        assignee="Billing",
                        note="API acceptance",
                        version=e["version"],
                    )
                ).encode(),
                headers={"Content-Type": "application/json"},
            )
            self.assertEqual(json.load(opener.open(req))["status"], "Assigned")
            with self.assertRaises(HTTPError) as err:
                opener.open(req)
            self.assertEqual(err.exception.code, 400)
            with self.assertRaises(HTTPError):
                get("/api/dashboard?end=2026-10-01")
        finally:
            srv.shutdown()
            srv.server_close()
            th.join()
            type(self).c = connect(self.path)
            self.c = type(self).c


class KnownAnswerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.tmp.name) / "fixture.duckdb"
        build(cls.path, n=10)
        cls.c = connect(cls.path)
        c = cls.c
        for t in [
            "orders",
            "order_lines",
            "shipments",
            "invoices",
            "invoice_lines",
            "credits",
            "payments",
            "allocations",
            "disputes",
            "events",
            "ground_truth",
        ]:
            c.execute("DELETE FROM " + t)
        c.execute("""INSERT INTO orders VALUES
        ('A','C001','W1','2026-09-01','2026-09-05','accepted'),
        ('B','C001','W1','2026-09-01','2026-09-05','accepted'),
        ('C','C002','W2','2026-09-20','2026-09-30','accepted'),
        ('D','C002','W2','2026-09-20','2026-09-25','cancelled'),
        ('E','C002','W2','2026-09-29','2026-10-05','accepted');
        INSERT INTO order_lines VALUES ('LA','A','P001',10,10,0,6),('LB','B','P002',10,10,0,6),('LC','C','P003',10,10,0,6),('LD','D','P001',5,10,0,6),('LE','E','P001',5,10,0,6);
        INSERT INTO shipments VALUES ('SA1','LA',4,'2026-09-02','2026-09-04'),('SA2','LA',6,'2026-09-03','2026-09-05'),('SB','LB',10,'2026-09-04','2026-09-07'),('SC1','LC',5,'2026-09-25','2026-09-28'),('SC2','LC',5,'2026-09-30',NULL);
        INSERT INTO invoices VALUES ('IA','A','2026-09-03','2026-09-25',NULL),('IAD','A','2026-09-03','2026-09-25',NULL),('IB','B','2026-09-03','2026-09-30',NULL);
        INSERT INTO invoice_lines VALUES ('ILA','IA','LA',10,10),('ILAD','IAD','LA',10,10),('ILB','IB','LB',11,12);
        INSERT INTO credits VALUES ('CR','IA','2026-09-06',10);
        INSERT INTO payments VALUES ('PA','C001','2026-09-10',60),('PB','C001','2026-09-20',50);
        INSERT INTO allocations VALUES ('A1','PA','IA',40),('A2','PA','IB',20),('A3','PB','IA',50);
        INSERT INTO disputes VALUES ('DIS','IB','2026-09-05','2026-09-15','billing');
        INSERT INTO events VALUES ('EV','C','2026-09-21','stockout','inventory');""")
        cls.d = dashboard(c, "2026-09-01", "2026-09-30")

    @classmethod
    def tearDownClass(cls):
        cls.c.close()
        cls.tmp.cleanup()

    def test_service_metrics(self):
        k = self.d["current"]
        expect = {
            "orders": 5,
            "accepted": 4,
            "due_orders": 3,
            "due_full": 2,
            "due_ontime": 1,
            "throughput": 2,
            "backlog": 2,
            "due_units": 30,
            "delivered_due_units": 25,
            "otif": 33.33,
            "on_time": 50,
            "fill_rate": 83.33,
            "delivery_lead": 5,
            "cash_lead": 19,
            "backlog_age": 5.5,
            "wait_dispatch": 3,
            "transit_span": 3,
            "settled_orders": 1,
        }
        for key, val in expect.items():
            with self.subTest(key=key):
                self.assertAlmostEqual(k[key], val, 2)

    def test_finance_metrics(self):
        k = self.d["current"]
        expect = {
            "invoices": 2,
            "mismatch_invoices": 1,
            "invoiced_orders": 2,
            "first_pass_orders": 0,
            "revenue": 222,
            "gross_margin_proxy": 102,
            "outstanding": 112,
            "overdue": 0,
            "revenue_at_risk": 100,
            "resolution_days": 10,
            "resolved_disputes": 1,
            "invoice_accuracy": 50,
            "mismatch_rate": 50,
            "first_pass": 0,
            "dispute_resolution": 10,
            "margin_pct": 45.95,
            "dso_ar": 112,
            "dso_sales": 222,
            "dso": 45.41,
        }
        for key, val in expect.items():
            with self.subTest(key=key):
                self.assertAlmostEqual(float(k[key]), val, 2)

    def test_exception_metrics(self):
        k = self.d["current"]
        expect = {
            "cases": 8,
            "affected": 4,
            "exception_cost": 370,
            "exception_rate": 80,
        }
        for key, val in expect.items():
            with self.subTest(key=key):
                self.assertAlmostEqual(k[key], val, 2)
        types = {x["type"] for x in self.d["pareto"]}
        self.assertEqual(sum(x["cases"] for x in self.d["severity"]), 8)
        self.assertEqual(sum(x["orders"] for x in self.d["backlog_buckets"]), 2)
        self.assertEqual(len(self.d["aging"]), 1)
        self.assertEqual(self.d["aging"][0]["aging_bucket"], "Current")
        self.assertEqual(self.d["aging"][0]["amount"], 112)
        self.assertNotIn("Overdue invoice", types)
        self.assertIn("Delivery shortfall", types)
        self.assertIn("Partial payment", types)

    def test_boundary_and_duplicate(self):
        c = self.c
        self.assertEqual(
            c.execute(
                "SELECT aging_bucket FROM invoice_fact WHERE invoice_id='IB'"
            ).fetchone()[0],
            "Current",
        )
        self.assertEqual(
            c.execute(
                "SELECT duplicate_exposure FROM order_fact WHERE order_id='A'"
            ).fetchone()[0],
            100,
        )
        self.assertEqual(
            c.execute(
                "SELECT delivered_qty FROM line_delivery WHERE line_id='LC'"
            ).fetchone()[0],
            5,
        )
        self.assertFalse(
            c.execute("SELECT matured FROM order_fact WHERE order_id='E'").fetchone()[0]
        )


if __name__ == "__main__":
    unittest.main()
