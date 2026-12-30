"""Optional browser test of the public, buildless dashboard served locally."""
import os
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

def main():
    directory = Path(__file__).resolve().parents[1] / "docs"
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=directory))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as pw:
            kwargs = {"headless":True, "args":["--no-sandbox"]}
            if os.environ.get("CHROMIUM_PATH"): kwargs["executable_path"]=os.environ["CHROMIUM_PATH"]
            browser=pw.chromium.launch(**kwargs)
            page=browser.new_page(viewport={"width":1440,"height":1000})
            errors=[];page.on("pageerror",lambda e: errors.append(str(e)))
            url=f"http://127.0.0.1:{server.server_port}/demo/"
            page.goto(url)
            expect(page.locator(".kpi .value").nth(1)).to_have_text("70.4%")
            page.locator("#start").fill("2026-01-01")
            page.get_by_role("button",name="Apply filters").click()
            expect(page.locator(".summary-strip")).to_contain_text("1,500")
            expect(page.locator(".kpi .value").nth(1)).to_have_text("71.0%")
            page.locator("#warehouse").select_option("W2")
            page.get_by_role("button",name="Apply filters").click()
            expect(page.locator(".summary-strip")).to_contain_text("471")
            page.get_by_role("button",name="Reset",exact=True).click()
            expect(page.locator(".summary-strip")).to_contain_text("477")
            page.get_by_role("button",name="Exception queue").click()
            page.locator("#severity").select_option("Critical")
            page.get_by_role("button",name="Open",exact=True).first.click()
            expect(page.locator("#case-form")).to_be_visible()
            title=page.locator("#detail h2").inner_text()
            order=title.split(" · ")[1]
            page.locator("#next-status").select_option("Assigned")
            page.locator("#note").fill("Browser-local simulated triage")
            page.get_by_role("button",name="Save case update").click()
            expect(page.locator("#feedback")).to_contain_text("Case update saved")
            page.reload()
            expect(page.locator(".kpi").first).to_be_visible()
            page.get_by_role("button",name="Exception queue").click()
            page.locator("#severity").select_option("Critical")
            page.locator("#search").fill(order)
            page.get_by_role("button",name="Open",exact=True).first.click()
            expect(page.locator(".history-item")).to_contain_text("Browser-local simulated triage")
            page.get_by_role("button",name="Close dialog").click()
            page.get_by_role("button",name="Improvement lab").click()
            page.locator("#reduction").fill("0")
            expect(page.locator("#scenario-results strong")).to_have_text("-€12,000")
            page.set_viewport_size({"width":390,"height":844})
            assert page.evaluate("document.documentElement.scrollWidth")<=390
            assert not errors,errors
            browser.close()
    finally:
        server.shutdown();server.server_close()
    print("Public demo browser: default/full/warehouse/reset, persistent case history after reload, zero-prevention scenario and mobile passed.")
if __name__=="__main__":main()
