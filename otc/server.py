"""Loopback-only HTTP service; local simulation, not production authentication."""

import argparse, json, logging
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
from pathlib import Path
from .db import connect, DEFAULT_DB, ROOT, build
from .analytics import dashboard, options, rows
from .workflow import update, history
from decimal import Decimal
from datetime import date, datetime


def serialize(v):
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, (date, datetime)):
        return v.isoformat()
    raise TypeError(type(v))


def handler(db):
    class Handler(BaseHTTPRequestHandler):
        def send_json(self, obj, status=200):
            body = json.dumps(obj, default=serialize, allow_nan=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            u = urlparse(self.path)
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            try:
                if u.path in ("/", "/style.css", "/app.js"):
                    f = {
                        "/": "index.html",
                        "/style.css": "style.css",
                        "/app.js": "app.js",
                    }[u.path]
                    body = (ROOT / "web" / f).read_bytes()
                    self.send_response(200)
                    self.send_header(
                        "Content-Type",
                        {
                            "index.html": "text/html; charset=utf-8",
                            "style.css": "text/css",
                            "app.js": "application/javascript",
                        }[f],
                    )
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                with connect(db) as con:
                    if u.path == "/api/options":
                        self.send_json(options(con))
                    elif u.path == "/api/dashboard":
                        self.send_json(
                            dashboard(
                                con,
                                **{
                                    k: v
                                    for k, v in q.items()
                                    if k
                                    in {
                                        "start",
                                        "end",
                                        "warehouse",
                                        "customer",
                                        "product",
                                    }
                                },
                            )
                        )
                    elif u.path == "/api/history":
                        self.send_json(history(con, q.get("id", "")))
                    elif u.path == "/api/order":
                        oid = q.get("id", "")
                        orders = rows(
                            con, "SELECT * FROM order_fact WHERE order_id=?", [oid]
                        )
                        if not orders:
                            self.send_json({"error": "Order not found"}, 404)
                            return
                        self.send_json(
                            {
                                "order": orders[0],
                                "lines": rows(
                                    con,
                                    "SELECT l.*,p.name AS product FROM line_delivery l JOIN products p USING(product_id) WHERE order_id=?",
                                    [oid],
                                ),
                                "invoices": rows(
                                    con,
                                    "SELECT * FROM invoice_fact WHERE order_id=?",
                                    [oid],
                                ),
                                "allocations": rows(
                                    con,
                                    "SELECT a.*,p.payment_date FROM allocations a JOIN payments p USING(payment_id) JOIN invoices i USING(invoice_id) WHERE i.order_id=?",
                                    [oid],
                                ),
                            }
                        )
                    else:
                        self.send_json({"error": "Not found"}, 404)
            except ValueError as e:
                self.send_json({"error": str(e)}, 400)
            except Exception:
                logging.exception("GET failed")
                self.send_json(
                    {"error": "Demo data unavailable; check the server log."}, 500
                )

        def do_POST(self):
            if self.path != "/api/workflow":
                self.send_json({"error": "Not found"}, 404)
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if size < 1 or size > 10000:
                    raise ValueError("Invalid request size.")
                data = json.loads(self.rfile.read(size))
                if not isinstance(data, dict) or set(data) != {
                    "exception_id",
                    "status",
                    "assignee",
                    "note",
                    "version",
                }:
                    raise ValueError("Invalid workflow fields.")
                with connect(db) as con:
                    result = update(con, **data)
                self.send_json(result)
            except (ValueError, TypeError) as e:
                self.send_json({"error": str(e)}, 400)
            except Exception:
                logging.exception("POST failed")
                self.send_json({"error": "Unable to save case."}, 500)

    return Handler


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--db", type=Path, default=DEFAULT_DB)
    p.add_argument("--port", type=int, default=8765)
    a = p.parse_args()
    if not a.db.exists():
        build(a.db)
    print(f"Order-to-Cash Exception Lab: http://127.0.0.1:{a.port}", flush=True)
    HTTPServer(("127.0.0.1", a.port), handler(a.db)).serve_forever()


if __name__ == "__main__":
    main()
