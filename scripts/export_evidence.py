"""Export exact aggregated synthetic evidence, not raw records."""

import json, time
from pathlib import Path
from otc.analytics import dashboard
from otc.db import connect, DEFAULT_DB
from otc.server import serialize


def main():
    with connect(DEFAULT_DB) as con:
        start = time.perf_counter()
        full = dashboard(con, "2026-01-01", "2026-09-30")
        duration = time.perf_counter() - start
        default = dashboard(con)
        proof = {
            "full_baseline": {k: v for k, v in full.items() if k != "queue"},
            "default_cohort": {k: v for k, v in default.items() if k != "queue"},
            "full_dashboard_query_seconds": round(duration, 3),
            "quality": con.execute(
                "SELECT source,rule,affected,action FROM quality_audit WHERE affected>0 ORDER BY source,rule"
            ).fetchall(),
        }
    out = Path("docs/evidence.json")
    out.write_text(
        json.dumps(proof, default=serialize, indent=2, ensure_ascii=False) + "\n"
    )
    print(out, proof["full_dashboard_query_seconds"])


if __name__ == "__main__":
    main()
