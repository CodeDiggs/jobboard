"""Exercise the same guest visa journey before and after deployment.

--local uses the branch's built frontend and a fresh, isolated Flask database.
The default mode reads production only, except for anonymous consent/language
choices. It never creates accounts, injects notices or fetches official sources.
"""
import argparse
import json
import os
import sys
import tempfile
import time
from uuid import uuid4
from pathlib import Path
from threading import Thread
from unittest.mock import patch
from xml.etree import ElementTree as ET

from playwright.sync_api import expect, sync_playwright, TimeoutError as BrowserTimeout

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from utils.visa_release import release_edition

EXPECTED_EDITION = release_edition()
ORIGIN = "https://ijoboard.com"
NS = {"a": "http://www.w3.org/2005/Atom"}
GUIDES = json.loads((ROOT / "backend/data/visa_guides.json").read_text(encoding="utf-8"))
TRANSIENT = {502, 503, 504}


# A Render replacement can return gateway errors for about 50 s while the new
# process takes over (Reliability, December 23 #251 smoke). Retry transients
# over a window that covers that switchover, never assertion errors.
TRANSIENT_WINDOW = 150


def request_with_retry(call, *, window=TRANSIENT_WINDOW, interval=5, clock=time.monotonic, sleep=time.sleep):
    """Bounded, time-based retries for deployment/gateway transients only."""
    deadline = clock() + window
    while True:
        try:
            response = call()
        except BrowserTimeout:
            if clock() >= deadline:
                raise
            print("Transient request timeout", flush=True)
        else:
            if response.status not in TRANSIENT or clock() >= deadline:
                return response
            print(f"Transient HTTP {response.status}: {response.url}", flush=True)
        sleep(interval)


def wait_for_fresh_process(context, origin, since, *, limit=420, interval=10, clock=time.time, sleep=time.sleep):
    """Wait until /health reports a process started after `since` (Unix time).

    A release that leaves the visa edition unchanged already matches on the old
    process, so the edition probe alone cannot tell when the switchover ends.
    If no fresh process appears within `limit`, continue with a warning: some
    pushes do not redeploy, and the retry window still covers gateway errors.
    """
    deadline = clock() + limit
    while True:
        try:
            response = context.request.get(origin + "/health", timeout=10000,
                                           headers={"Cache-Control": "no-cache"})
            uptime = response.json().get("uptime_seconds") if response.ok else None
        except (BrowserTimeout, ValueError, AttributeError):
            uptime = None
        if isinstance(uptime, (int, float)) and clock() - uptime >= since:
            print(f"FRESH PROCESS: started {clock() - uptime - since:.0f}s after the pushed commit", flush=True)
            return True
        if clock() >= deadline:
            print("FRESH PROCESS WARNING: no restart observed; continuing with transient retries", flush=True)
            return False
        sleep(interval)


def smoke_since():
    """Commit time of the push that triggered the smoke, if the workflow provides it."""
    value = os.environ.get("VISA_SMOKE_SINCE", "").strip()
    if not value:
        return None
    from datetime import datetime
    return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()


def open_page(page, url):
    response = request_with_retry(
        lambda: page.goto(url, wait_until="domcontentloaded", timeout=60000))
    assert response is not None and response.ok, f"Navigation failed: {url}: {response.status if response else 'no response'}"
    return response


def follow(page, control):
    # Wait for DOMContentLoaded, not the whole page's load event. The main
    # board has independent listing requests and may maintain event streams.
    with page.expect_navigation(wait_until="domcontentloaded", timeout=60000) as navigation:
        control.click(no_wait_after=True, timeout=60000)
    response = navigation.value
    assert response is not None and response.ok, f"Link/form navigation failed: {page.url}: {response.status if response else 'no response'}"


def coverage(context, origin):
    response = request_with_retry(
        lambda: context.request.get(origin + "/api/visa-directory", timeout=20000))
    assert response.ok, f"Coverage endpoint: HTTP {response.status}"
    return response.json()


def expected_edition(data):
    by_code = {d["code"]: d for d in data["destinations"]}
    if not set(GUIDES) <= set(by_code):
        return False
    for code, guide in GUIDES.items():
        destination = by_code[code]
        if not destination["verified"]:
            return False
        received = {s["id"]: s for s in destination["sources"]}
        for source in guide["sources"]:
            item = received.get(source["id"])
            if not item or item["url"] != source["url"] or item.get("monitoring") != source.get("monitoring"):
                return False
    return True


def parse_atom(response):
    assert response.ok, f"Atom: HTTP {response.status}"
    assert "application/atom+xml" in response.headers.get("content-type", ""), "Invalid Atom content type"
    feed = ET.fromstring(response.body())
    assert feed.tag == "{http://www.w3.org/2005/Atom}feed", "Invalid Atom root"
    return feed


def wait_for_deployment(context, origin, *, attempts=31, interval=10, consecutive=2):
    """Wait for the actual visa edition, not just the first HTTP 200.

    Read-only, cache-busted public probes precede consent/navigation. Handle
    expected gateway transients and older valid editions within a bounded
    readiness window. Do not retry broken XML or an unexpected HTTP status.
    The final browser assertions and monitoring checks remain mandatory.
    """
    stable = 0
    last = "no probe completed"
    for attempt in range(attempts):
        url = origin + "/visa-updates.atom?__visa_probe=" + uuid4().hex
        try:
            response = context.request.get(url, timeout=10000, headers={"Cache-Control": "no-cache"})
        except BrowserTimeout:
            stable = 0
            last = "request timed out"
        else:
            if response.status in TRANSIENT:
                stable = 0
                last = f"HTTP {response.status}"
            else:
                # An incorrect feed or non-transient error is a real failure.
                parse_atom(response)
                current = response.headers.get("x-visa-edition")
                if current == EXPECTED_EDITION:
                    assert "no-store" in response.headers.get("cache-control", ""), "Probe response can be cached"
                    stable += 1
                    if stable >= consecutive:
                        print(f"VISA RELEASE READY: {EXPECTED_EDITION} ({stable} consecutive probes)", flush=True)
                        return
                    last = f"expected edition, {stable}/{consecutive} successful probes"
                else:
                    stable = 0
                    last = "older or different visa edition"
        print(f"VISA RELEASE WAIT {attempt + 1}/{attempts}: {last}", flush=True)
        if attempt + 1 < attempts:
            time.sleep(interval)
    raise AssertionError(f"Visa release readiness deadline exceeded: {last}; expected {EXPECTED_EDITION}")


def atom(context, origin, query=""):
    response = request_with_retry(
        lambda: context.request.get(origin + "/visa-updates.atom" + query, timeout=20000))
    return parse_atom(response)


def exercise_iceland(page, context, origin, data, *, local):
    """Verify translated claims separately from the surrounding interface."""
    labels = json.loads((ROOT / "jobboard-frontend/src/i18n/visa_ui.json").read_text(encoding="utf-8"))
    country = next(d for d in data["destinations"] if d["code"] == "IS")
    assert country["status"] == "manual" and country["last_success"] is None
    assert len(country["sources"]) == 20 and all(s["status"] == "manual" for s in country["sources"])
    open_page(page, origin + "/boards/visas/IS")
    # End in Vietnamese to preserve the preceding guest's language choice.
    languages = ["en", "fr", "vi"]
    if local:
        languages = ["en", *(lang for lang in labels if lang not in {"en", "vi"}), "vi"]
    for lang in languages:
        page.locator('select[name="lang"]').select_option(lang)
        follow(page, page.locator(".visa-language button"))
        expect(page.locator("html")).to_have_attribute("lang", lang)
        expect(page.locator(".visa-guest")).to_contain_text(labels[lang]["guest"])
        expect(page.locator("main section li")).to_have_count(20)
        expect(page.locator("main section li").filter(has_text=labels[lang]["manual"])).to_have_count(20)
        content = lang if lang in {"en", "vi"} else "en"
        expect(page.get_by_text(labels[lang]["fallback"], exact=True)).to_have_count(int(content != lang))
        paragraphs = page.locator(f'article > p[lang="{content}"]')
        expect(paragraphs).to_have_count(7)
        if local:
            expect(paragraphs).to_have_text([claim["text"][content] for claim in sorted(GUIDES["IS"]["claims"], key=lambda c: c["topic"] != "work")])
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"IS overflow in {lang}"

    follow(page, page.locator('a[href="/boards/visas/updates?country=IS"]'))
    expect(page.locator("html")).to_have_attribute("lang", "vi")
    expect(page.locator('select[name="country"]')).to_have_value("IS")
    expect(page.locator('a[href="/visa-updates.atom?country=IS"]')).to_be_visible()
    feed = atom(context, origin, "?country=IS")
    assert feed.findtext("a:id", namespaces=NS) == ORIGIN + "/visa-updates.atom?country=IS"
    entries = feed.findall("a:entry", NS)
    assert all(entry.find("a:category", NS).get("term") == "IS" for entry in entries)
    if local:
        assert not entries, "A new guide must not create a historical change notice"
        expect(page.get_by_text(labels["vi"]["empty"], exact=True)).to_be_visible()
    print(f"ICELAND PASSED: {len(languages)} locales, EN/VI, English fallback, manual labels, updates and Atom", flush=True)


def exercise_applicant(browser, origin, *, local=False):
    context = browser.new_context(locale="en-US", viewport={"width": 390, "height": 844})
    try:
        if local:
            wait_for_deployment(context, origin, attempts=1, interval=0, consecutive=1)
        else:
            since = smoke_since()
            if since is not None:
                wait_for_fresh_process(context, origin, since)
            wait_for_deployment(context, origin)
        page = context.new_page()
        atom(context, origin)
        open_page(page, origin + "/boards/visas")
        if "/agreement" in page.url:
            page.locator('input[name="agree"]').check()
            follow(page, page.locator('button[value="accept"]'))
        expect(page.locator(".visa-grid")).to_be_visible(timeout=60000)

        # On production an older release can serve the same route during a
        # deployment. Confirm actual source metadata before asserting features.
        for attempt in range(30 if not local else 1):
            data = coverage(context, origin)
            if expected_edition(data):
                break
            if not local:
                time.sleep(10)
        else:
            raise AssertionError("Expected visa content edition is not deployed")
        open_page(page, origin + "/boards/visas")
        expect(page.locator(".visa-guest")).to_be_visible()
        assert page.locator('input[type="password"]').count() == 0
        assert data["total"] == 250, data["total"]
        expect(page.locator(".visa-grid li")).to_have_count(data["total"])
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "Mobile visa directory overflows"

        page.locator('.visa-filter input[name="q"]').fill("Hong Kong")
        follow(page, page.locator('.visa-filter button[type="submit"]'))
        expect(page.locator(".visa-grid a[href='/boards/visas/HK']")).to_be_visible()
        follow(page, page.locator(".visa-grid a[href='/boards/visas/HK']"))
        expect(page.locator('a[href*="immd.gov.hk"]').first).to_be_visible()
        expect(page.locator('a[href*="/eng/services/fee-tables/"]').first).to_be_visible()

        page.locator('select[name="lang"]').select_option("vi")
        follow(page, page.locator(".visa-language button"))
        expect(page.locator("html")).to_have_attribute("lang", "vi")
        expect(page.get_by_role("heading", level=1)).to_contain_text("Hướng dẫn thị thực")
        expect(page.locator(".visa-guest")).to_contain_text("Không cần tài khoản")

        follow(page, page.locator('a[href="/?country=HK"]'))
        expect(page.locator('header a[href="/boards/visas"]')).to_be_visible(timeout=60000)
        expect(page.locator('a[href="/boards/visas/HK"]')).to_be_visible(timeout=60000)
        follow(page, page.locator('a[href="/boards/visas/HK"]'))
        expect(page.locator("html")).to_have_attribute("lang", "vi")
        follow(page, page.locator('a[href="/boards/visas/updates?country=HK"]'))
        expect(page.get_by_role("heading", level=1)).to_contain_text("Cập nhật thị thực")
        atom(context, origin, "?country=HK")

        for code, guide in GUIDES.items():
            open_page(page, origin + "/boards/visas/" + code)
            expect(page.locator("html")).to_have_attribute("lang", "vi")
            expect(page.locator(".visa-guest")).to_contain_text("Không cần tài khoản")
            expect(page.locator('a[href="/terms"]').first).to_be_visible()
            assert page.locator("input[type=password]").count() == 0
            links = page.locator("a[href]").evaluate_all("(anchors) => anchors.map(a => a.getAttribute('href'))")
            assert guide["checker"] in links, f"{code}: official eligibility checker missing"
            for source in guide["sources"]:
                assert source["url"] in links, f"{code}: source missing: {source['id']}"
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"{code}: mobile guide overflows"
        exercise_iceland(page, context, origin, data, local=local)
        print("APPLICANT PATH PASSED: mobile guest directory, agreement, search, all guides, source links, language persistence, header/vacancy links and filtered Atom", flush=True)

        if local:
            assert data["published"] == 0, "Local fixture must not contain public notices"
        else:
            report_monitoring(context, origin)
    finally:
        context.close()


def requires_manual_check(source):
    if source.get("monitoring") == "manual":
        return True
    if "origin_hold" not in source:
        return False
    hold = source["origin_hold"]
    reason, until = hold["reason"], hold["until"]
    assert source["status"] == "manual" and reason in source["monitoring_reason"]
    if reason in ("HTTP 401", "HTTP 403"):
        assert until is None
    else:
        assert reason in ("HTTP 429", "HTTP 503") and type(until) in (int, float) and until > 0
    return True


def report_monitoring(context, origin):
    # The public app and upstream monitoring coverage are different outcomes.
    # Check real persisted attempts; never count a failed or manually reviewed
    # source as monitored. Keep external failure details in the CI report.
    for attempt in range(36):
        data = coverage(context, origin)
        rows = [(d["code"], s) for d in data["destinations"] if d["verified"] for s in d["sources"]]
        outstanding = [(code, s["id"]) for code, s in rows
                       if not requires_manual_check(s) and not s.get("last_attempt")]
        if not outstanding:
            break
        time.sleep(10)
    for code, source in rows:
        status = source.get("status", "never")
        if requires_manual_check(source):
            assert status == "manual", f"{source['id']}: manual source reported as automatic"
        elif source.get("last_attempt"):
            assert status in {"ok", "failed", "review"}, f"{source['id']}: invalid attempt status"
            if status in {"ok", "review"}:
                assert source.get("last_success"), f"{source['id']}: successful status missing timestamp"

    successful = sum(s.get("status") == "ok" and bool(s.get("last_success")) for _, s in rows)
    fully_monitored = sum(d["status"] == "checking" and bool(d["last_success"])
                          for d in data["destinations"] if d["verified"])
    print("PRODUCTION VISA COVERAGE", json.dumps({
        "total": data["total"], "verified": data["verified"], "published": data["published"],
        "fully_monitored_destinations": fully_monitored, "successful_sources": successful,
        "source_count": len(rows),
        "sources": [{"code": code, "id": s["id"], "status": s.get("status", "never"),
                     "last_success": s.get("last_success"), "last_attempt": s.get("last_attempt"),
                     "error": s.get("error"), "monitoring_reason": s.get("monitoring_reason"),
                     "origin_hold": s.get("origin_hold")}
                    for code, s in rows]}, ensure_ascii=False), flush=True)

    issues = [(code, s) for code, s in rows if s.get("status") != "ok"]
    lines = [
        "## Visa monitoring coverage (separate from application regression)",
        f"- Verified guides: {data['verified']}/{data['total']}",
        f"- Fully monitored destinations: {fully_monitored}/{data['total']}",
        f"- Successful sources: {successful}/{len(rows)}",
        f"- Published notices: {data['published']}",
    ]
    if issues:
        lines.append("\n**Monitoring coverage incomplete:**")
        for code, source in issues:
            line = f"- {code} / {source['id']}: {source.get('status', 'never')}"
            lines.append(line)
            print("::warning::" + line, flush=True)
    else:
        lines.append("\nAll configured sources completed successfully.")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as handle:
            handle.write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)
    assert not outstanding, f"Scheduled checker did not attempt active sources: {outstanding}"


def run_local():
    # Same isolated application setup used by the existing translation browser
    # regressions. Do not use production secrets, state, database or network.
    sys.path.insert(0, str(ROOT / "backend"))
    from cryptography.fernet import Fernet
    from werkzeug.serving import make_server
    from render_app import create_web_app
    with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {
        "DATABASE_URL": "sqlite:///" + str(Path(folder) / "visa-browser.db"),
        "JOBBOARD_ENV": "production",
        "JOBBOARD_PUBLIC_PREVIEW": "false",
        "JWT_SECRET_KEY": Fernet.generate_key().decode(),
        "RESUME_ENCRYPTION_KEY": Fernet.generate_key().decode(),
        "PUBLIC_APP_URL": "",
        "RENDER_EXTERNAL_URL": "",
    }):
        app = create_web_app()
        app.config.update(LOCAL_TRANSLATION_ENABLED=False, TRANSLATOR_KEY="",
                          VISA_STATE_PATH=str(Path(folder) / "visa-state.json"))
        with patch("requests.Session.request", side_effect=AssertionError("Local visa browser must not contact an external authority")), sync_playwright() as playwright:
            server = make_server("127.0.0.1", 0, app, threaded=True)
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                browser = playwright.chromium.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE"))
                try:
                    exercise_applicant(browser, f"http://127.0.0.1:{server.server_port}", local=True)
                finally:
                    browser.close()
            finally:
                server.shutdown()
                server.server_close()
                thread.join()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--local", action="store_true")
    args = parser.parse_args()
    if args.local:
        run_local()
    else:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            try:
                exercise_applicant(browser, ORIGIN)
            finally:
                browser.close()


if __name__ == "__main__":
    main()
