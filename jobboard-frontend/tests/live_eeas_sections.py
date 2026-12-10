"""Source-matched, read-only checks of two institutional EEAS job titles."""
import argparse
import hashlib
import json
import re
from time import sleep
from urllib.parse import parse_qs, urlencode, urlparse

from playwright.sync_api import expect, sync_playwright
from live_reading_language import ORIGIN, open_page, open_detail, read_public
from live_exact_translation import BACKEND, expected_revision, title_of

REGION = "Washington, D.C."
CASES = {
    "Policy Officer (Energy), Global Issues & Innovation (GIN) Section": {
        "id": 162672,
        "url": "https://www.eeas.europa.eu/delegations/united-states-america/policy-officer-energy-global-issues-innovation-gin-section_en",
        "vi": "Chuyên viên chính sách năng lượng, Ban Các vấn đề toàn cầu và Đổi mới (GIN)",
    },
    "Secretary in the Trade & Agriculture Section": {
        "url": "https://www.eeas.europa.eu/delegations/united-states-america/secretary-trade-agriculture-section_en",
        "vi": "Thư ký tại Ban Thương mại và Nông nghiệp",
    },
}


def canonical(url):
    p = urlparse(url or "")
    return p.scheme, p.netloc, p.path.rstrip("/")


def prepare(page):
    for attempt in range(4):
        try:
            open_page(page, ORIGIN)
            break
        except AssertionError as error:
            if attempt == 3 or not re.search(r"HTTP (502|503|504)$", str(error)):
                raise
            print("STARTUP RETRY", str(error), flush=True)
            sleep(20)
    if page.locator('form[action="/agreement"]').count():
        terms_dir = BACKEND / "data" / "visitor_terms" / "2026-12-08"
        texts = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in terms_dir.glob("*.json")}
        edition = "2026-12-08." + hashlib.sha256(json.dumps(texts, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        assert page.locator('input[name="edition"]').input_value() == edition, "unreviewed agreement edition"
        page.get_by_role("checkbox").check()
        with page.expect_response(lambda r: r.request.method == "POST" and r.url == ORIGIN + "/agreement") as receipt:
            page.locator('button[value="accept"]').click()
        assert receipt.value.status == 303
        open_page(page, ORIGIN)
    page.locator("select.language-choice").select_option("vi")


def wait_for_revision(page, revision):
    for attempt in range(12):
        try:
            response = page.request.get(f"{ORIGIN}/api/jobs/162672?lang=vi", timeout=30000)
            if response.ok:
                actual = (response.json().get("translation") or {}).get("revision")
                print("EEAS DEPLOYED REVISION", actual, "expected", revision, flush=True)
                if actual == revision:
                    return
            else:
                print("EEAS REVISION PROBE HTTP", response.status, flush=True)
        except Exception as error:
            print("EEAS REVISION PROBE", type(error).__name__, flush=True)
        if attempt < 11:
            sleep(20)
    raise AssertionError("Expected translator revision not observed; not a deployed pass")


def is_listing(response, number):
    p = urlparse(response.url)
    q = parse_qs(p.query)
    return (p.path == "/api/jobs" and q.get("country") == ["US"]
            and q.get("lang") == ["vi"] and q.get("page") == [str(number)])


def is_detail(response, jid):
    p = urlparse(response.url)
    return p.path == f"/api/jobs/{jid}" and parse_qs(p.query).get("lang") == ["vi"]


def verify(page, row, case, baseline, revision):
    jid = row["id"]
    original = row["title"]
    if "id" in case:
        assert jid == case["id"], "known exact vacancy ID changed"
    rendered = title_of(row)
    card = page.locator("article.job-card").filter(has=page.get_by_role("button", name=rendered, exact=True))
    expect(card).to_have_count(1, timeout=90000)
    expect(card.locator(".job-title")).to_have_text(rendered)
    response = open_detail(page, card, lambda r: is_detail(r, jid))
    detail = response.json()
    dialog = page.get_by_role("dialog")
    translation = detail.get("translation") or {}
    assert detail["id"] == jid and detail["title"] == original and detail["source"] == "eeasus"
    assert canonical(detail.get("apply_url")) == canonical(case["url"]), "publisher notice differs"
    assert translation.get("language") == "vi"
    assert translation.get("revision") == (row.get("translation") or {}).get("revision"), "card/detail translator revision differs"
    expect(dialog.get_by_role("heading", level=2)).to_have_text(rendered, timeout=90000)
    assert title_of(detail) == rendered
    toggled = False
    if rendered != original:
        dialog.get_by_role("button", name="Xem bản gốc", exact=True).click()
        expect(dialog.get_by_role("heading", level=2)).to_have_text(original)
        dialog.get_by_role("button", name="Xem bản dịch", exact=True).click()
        expect(dialog.get_by_role("heading", level=2)).to_have_text(rendered)
        toggled = True
    apply = dialog.get_by_role("link", name=re.compile("Ứng tuyển trên trang đăng tin gốc"))
    expect(apply).to_have_attribute("href", detail["apply_url"], timeout=15000)
    print("EEAS EXACT", json.dumps({
        "phase": "baseline" if baseline else "deployed", "id": jid,
        "original": original, "card_and_detail": rendered, "expected": case["vi"],
        "correct_meaning": rendered == case["vi"], "revision": translation.get("revision"),
        "missing": translation.get("missing"), "complete": translation.get("complete"),
        "original_toggle": toggled, "apply_url": detail["apply_url"], "viewport": page.viewport_size,
        "description_available": bool(detail.get("description")),
    }, ensure_ascii=False), flush=True)
    dialog.get_by_role("button", name="Đóng", exact=True).click()
    if not baseline:
        assert translation.get("revision") == revision
        assert rendered == case["vi"], "institutional heading not corrected"
        assert translation.get("complete") and not translation.get("missing") and toggled


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", action="store_true", help="Record current live wording, not a candidate deployment pass")
    args = parser.parse_args()
    revision = expected_revision()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(locale="en-US", viewport={"width": 390, "height": 844})
        try:
            page = context.new_page()
            prepare(page)
            if not args.baseline:
                wait_for_revision(page, revision)
            seen = set()
            failures = []
            # Only the selected Washington region, not a publisher crawl.
            for number in range(1, 7):
                url = ORIGIN + "/?" + urlencode({"country": "US", "region": REGION, "page": number})
                with page.expect_response(lambda r: is_listing(r, number), timeout=120000) as pending:
                    open_page(page, url)
                response = pending.value
                assert response.ok, f"Washington card page: HTTP {response.status}"
                data = response.json()
                for row in data.get("jobs", []):
                    original = row.get("title")
                    if row.get("source") != "eeasus" or original not in CASES or original in seen:
                        continue
                    seen.add(original)
                    try:
                        verify(page, row, CASES[original], args.baseline, revision)
                    except Exception as error:
                        failures.append((row["id"], type(error).__name__ + ": " + str(error)[:500]))
                        print("EEAS NOT VERIFIED", row["id"], failures[-1][1], flush=True)
                        close = page.get_by_role("dialog").get_by_role("button", name="Đóng", exact=True)
                        if close.count():
                            close.click(timeout=10000)
                if seen == set(CASES) or number >= data.get("pages", 1):
                    break
            for original in set(CASES) - seen:
                failures.append((original, "not found in bounded public region pages; unverified"))
            print("EEAS RESULT", json.dumps({"phase": "baseline" if args.baseline else "deployed",
                "found": len(seen), "failures": failures}, ensure_ascii=False), flush=True)
            assert not failures, "One or more EEAS source-matched checks were not verified"
        finally:
            context.close()
            browser.close()


if __name__ == "__main__":
    main()
