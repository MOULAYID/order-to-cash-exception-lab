# Public dashboard: static deployment and verification

The public GitHub Pages demo uses the identical responsive dashboard, but replaces HTTP API requests with a browser-local adapter over compact JSON exports of DuckDB facts. It has no production backend, no external data, no network writes, and no credentials. It supports arbitrary valid date ranges, warehouse/customer/product filters, previous cohorts and the fixed 30 September 2026 snapshot. All records are fictional.

The canonical Python/DuckDB pipeline remains the source of truth. The static export uses a fresh temporary database (seed 260930) and includes only required order, invoice, line, allocation and exception fields and source-quality metadata. No raw personal data or local workflow history is copied. Simulated case updates are stored in the user's browser localStorage (or memory when unavailable). They do not update any financial or operational facts and are not shared across visitors or devices. Browser storage is not a production audit system or access-control boundary.

## Reproduce

~~~sh
python -m pip install -r requirements.txt
python -m scripts.export_public_demo
node tests/public_demo.test.cjs
# Optional browser acceptance:
python -m pip install playwright
python -m playwright install chromium
python -m tests.public_demo_browser
~~~

GitHub Pages serves the main branch's /docs directory, with a landing redirect to the demo. To preview locally without using the Python API, run:

~~~sh
python -m http.server 8765 --bind 127.0.0.1 --directory docs
~~~

Then visit http://127.0.0.1:8765/demo/. For the original persistent database-backed workflow use the README quickstart instead.

## Executed verification

| Verification | Result |
|---|---|
| SQL-derived fixture export | 7 filter selections, each with current/prior cohort, exported from DuckDB |
| Node parity and reconciliation | 595 assertions passed across 14 cohorts; workflow lifecycle, stale updates and invalid period passed |
| Static browser acceptance (Chromium, 30 Dec 2026) | Passed: default/full/warehouse/reset, persistent simulated case history after reload, zero-prevention scenario and mobile width |
| Core GitHub Actions analytics verification (first publish commit) | Completed successfully; includes the 16 original backend tests |

Coverage includes filtered and unfiltered operational and financial metrics, a mixed warehouse/product cohort and an empty cohort. Case-history changes do not affect source fact totals. The public demo is deliberately a simulation. It verifies parity on a known deterministic snapshot, not generalized correctness for new source data, real-world causality or production security.

The original local application and complete BA artifacts remain in this repository.
