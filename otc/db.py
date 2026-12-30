"""Typed ingestion, quality audit and independent snapshot views."""

from pathlib import Path
import duckdb
from .seed import SCHEMA, columns, schema_fields, generate

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / "data/lab.duckdb"


def connect(path=DEFAULT_DB):
    return duckdb.connect(str(path))


def build(path=DEFAULT_DB, raw=None, seed=260930, n=1500):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = Path(raw or path.parent / "raw")
    counts = generate(raw, seed, n)
    # Explicit rebuild; never append or silently carry workflow state.
    if path.exists():
        path.unlink()
    with connect(path) as con:
        con.execute(
            "CREATE TABLE quality_audit(source VARCHAR,rule VARCHAR,affected BIGINT,action VARCHAR)"
        )
        con.execute(
            "CREATE TABLE quarantine_shipments AS SELECT CAST(NULL AS VARCHAR) shipment_id, CAST(NULL AS VARCHAR) line_id, CAST(NULL AS INTEGER) quantity, CAST(NULL AS DATE) shipped_date, CAST(NULL AS DATE) delivered_date WHERE false"
        )
        for table, spec in SCHEMA.items():
            cols = schema_fields(table)
            types = (
                "{" + ",".join("'" + k + "':'" + v + "'" for k, v in cols.items()) + "}"
            )
            file = str(raw / f"{table}.csv").replace("'", "''")
            con.execute(
                f"CREATE TABLE raw_{table} AS SELECT * FROM read_csv('{file}',header=true,columns={types},nullstr='')"
            )
            pk = columns(table)[0]
            dupe = con.execute(
                f"SELECT count(*)-count(DISTINCT {pk}) FROM raw_{table}"
            ).fetchone()[0]
            # Exact duplicates only; conflicting keys fail closed.
            conflicts = con.execute(
                f"SELECT count(*) FROM (SELECT {pk} FROM (SELECT DISTINCT * FROM raw_{table}) GROUP BY {pk} HAVING count(*)>1)"
            ).fetchone()[0]
            if conflicts:
                raise ValueError(f"Conflicting key in {table}")
            con.execute(
                "INSERT INTO quality_audit VALUES (?,?,?,?)",
                [
                    table,
                    "duplicate source key",
                    dupe,
                    "exact duplicate removed; conflicting keys rejected",
                ],
            )
            if table == "shipments":
                bad = "delivered_date<shipped_date OR quantity<=0 OR quantity>10000 OR shipped_date IS NULL"
                con.execute(
                    f"INSERT INTO quarantine_shipments SELECT DISTINCT * FROM raw_shipments WHERE {bad}"
                )
                con.execute(
                    f"CREATE TABLE shipments AS SELECT DISTINCT * FROM raw_shipments WHERE NOT coalesce(({bad}),false)"
                )
                con.execute(
                    "INSERT INTO quality_audit SELECT 'shipments','invalid chronology / quantity outlier',count(*),'quarantine' FROM quarantine_shipments"
                )
                con.execute(
                    "INSERT INTO quality_audit SELECT 'shipments','missing actual delivery',count(*),'keep null; never assume delivered' FROM shipments WHERE delivered_date IS NULL"
                )
            else:
                con.execute(
                    f"CREATE TABLE {table} AS SELECT DISTINCT * FROM raw_{table}"
                )
            con.execute(f"CREATE UNIQUE INDEX idx_{table} ON {table}({pk})")
        con.execute((ROOT / "sql/model.sql").read_text())
        con.execute("""CREATE TABLE workflow(exception_id VARCHAR PRIMARY KEY, status VARCHAR NOT NULL, assignee VARCHAR NOT NULL, note VARCHAR, version INTEGER NOT NULL);
        CREATE TABLE resolution_history(history_id VARCHAR PRIMARY KEY,exception_id VARCHAR, changed_at TIMESTAMP, old_status VARCHAR,new_status VARCHAR,assignee VARCHAR,note VARCHAR,version INTEGER);""")
        con.execute(
            "CREATE TABLE metadata(seed INTEGER, snapshot DATE, source_orders INTEGER); INSERT INTO metadata VALUES (?,?,?)",
            [seed, "2026-09-30", n],
        )
    return counts


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--db", type=Path, default=DEFAULT_DB)
    p.add_argument("--orders", type=int, default=1500)
    p.add_argument("--seed", type=int, default=260930)
    a = p.parse_args()
    print(build(a.db, seed=a.seed, n=a.orders))
