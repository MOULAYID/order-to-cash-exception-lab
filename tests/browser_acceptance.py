"""Optional actual browser acceptance: python -m tests.browser_acceptance.
Set CHROMIUM_PATH to an installed compatible binary, or use Playwright default."""

import os, tempfile, threading, unittest
from pathlib import Path
from http.server import HTTPServer
from playwright.sync_api import sync_playwright, expect
from otc.db import build
from otc.server import handler


class BrowserAcceptance(unittest.TestCase):
    def test_dashboard_and_case_lifecycle(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "demo.duckdb"
            build(db)
            server = HTTPServer(("127.0.0.1", 0), handler(db))
            th = threading.Thread(target=server.serve_forever, daemon=True)
            th.start()
            base = f"http://127.0.0.1:{server.server_port}"
            try:
                with sync_playwright() as pw:
                    kwargs = {"headless": True, "args": ["--no-sandbox"]}
                    if os.environ.get("CHROMIUM_PATH"):
                        kwargs["executable_path"] = os.environ["CHROMIUM_PATH"]
                    browser = pw.chromium.launch(**kwargs)
                    page = browser.new_page(viewport={"width": 1440, "height": 1000})
                    errors = []
                    page.on("pageerror", lambda e: errors.append(str(e)))
                    page.goto(base)
                    expect(page.locator(".kpi .value").nth(1)).to_have_text("70.4%")
                    images = Path("screenshots")
                    images.mkdir(exist_ok=True)
                    page.screenshot(path=str(images / "overview.png"), full_page=True)
                    page.locator("#warehouse").select_option("W2")
                    page.get_by_role("button", name="Apply filters").click()
                    expect(page.locator(".summary-strip")).to_contain_text("150")
                    page.get_by_role("button", name="Reset", exact=True).click()
                    expect(page.locator(".summary-strip")).to_contain_text("477")
                    page.get_by_role("button", name="Process performance").click()
                    expect(
                        page.get_by_role("heading", name="Warehouse hypothesis")
                    ).to_be_visible()
                    page.screenshot(path=str(images / "process.png"), full_page=True)
                    page.get_by_role("button", name="Cash & revenue").click()
                    expect(
                        page.get_by_role("heading", name="Receivables aging")
                    ).to_be_visible()
                    page.screenshot(path=str(images / "cash.png"), full_page=True)
                    page.get_by_role("button", name="Improvement lab").click()
                    expect(page.locator("#scenario-results")).to_contain_text(
                        "Projected first-year net benefit"
                    )
                    original = page.locator("#scenario-results strong").inner_text()
                    page.locator("#reduction").fill("40")
                    assert (
                        page.locator("#scenario-results strong").inner_text()
                        != original
                    )
                    page.screenshot(path=str(images / "scenario.png"), full_page=True)
                    page.locator("#reduction").fill("0")
                    expect(page.locator("#scenario-results strong")).to_have_text(
                        "-€12,000"
                    )
                    expect(page.locator("#scenario-results")).to_contain_text(
                        "Not achieved"
                    )
                    page.get_by_role("button", name="Exception queue").click()
                    expect(
                        page.get_by_role("button", name="Open", exact=True).first
                    ).to_be_visible()
                    page.screenshot(path=str(images / "queue.png"), full_page=True)
                    page.locator("#severity").select_option("Critical")
                    page.get_by_role("button", name="Open", exact=True).first.click()
                    expect(page.locator("#case-form")).to_be_visible()
                    page.screenshot(path=str(images / "case-detail.png"))
                    case_heading = page.locator("#detail h2").inner_text()
                    order = case_heading.split(" · ")[1]
                    for status, note in [
                        ("Assigned", "Assigned in browser acceptance"),
                        ("Investigating", "Verified source evidence"),
                        ("Escalated", "Simulated escalation"),
                        ("Resolved", "Simulated closure verified"),
                    ]:
                        page.locator("#next-status").select_option(status)
                        page.locator("#note").fill(note)
                        with page.expect_response(
                            lambda r: "/api/workflow" in r.url
                        ) as reply:
                            page.get_by_role("button", name="Save case update").click()
                        self.assertEqual(reply.value.status, 200, reply.value.text())
                        expect(page.locator("#detail")).not_to_be_visible()
                        expect(page.locator("#feedback")).to_contain_text(
                            "Case update saved"
                        )
                        page.locator("#search").fill(order)
                        page.get_by_role(
                            "button", name="Open", exact=True
                        ).first.click()
                        expect(page.locator("#case-form")).to_be_visible()
                        expect(page.locator(".history-item").last).to_contain_text(note)
                    expect(page.locator(".history-item")).to_have_count(4)
                    page.get_by_role("button", name="Close dialog").click()
                    page.locator("#search").fill("no such case")
                    expect(page.locator("#queue-table")).to_contain_text(
                        "No matching cases"
                    )
                    page.get_by_role("button", name="Data assurance").click()
                    expect(
                        page.get_by_role("heading", name="Source validation")
                    ).to_be_visible()
                    page.get_by_role("button", name="Overview", exact=True).click()
                    page.locator("#start").fill("2025-01-01")
                    page.locator("#end").fill("2025-02-01")
                    page.get_by_role("button", name="Apply filters").click()
                    expect(page.locator("#content")).to_contain_text("No orders match")
                    page.get_by_role("button", name="Reset", exact=True).click()
                    expect(page.locator(".kpi").first).to_be_visible()
                    page.set_viewport_size({"width": 390, "height": 844})
                    page.screenshot(path=str(images / "mobile.png"), full_page=True)
                    self.assertLessEqual(
                        page.evaluate("document.documentElement.scrollWidth"), 390
                    )
                    self.assertEqual(errors, [])
                    browser.close()
            finally:
                server.shutdown()
                server.server_close()
                th.join()


if __name__ == "__main__":
    unittest.main(verbosity=2)
