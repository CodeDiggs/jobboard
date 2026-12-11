"""Exact UAE recruitment-title observation and release check (issue 176)."""
import argparse
import re
from time import sleep
from urllib.parse import urlparse, parse_qs

from playwright.sync_api import expect, sync_playwright
from live_reading_language import ORIGIN, open_page, open_detail, publisher_check, read_public
from live_eeas_sections import prepare
from live_exact_translation import expected_revision, title_of
from live_multilingual_audit import emit

JOB_ID = 166851
SOURCE = "https://arbetsformedlingen.se/platsbanken/annonser/31825392"
ORIGINAL = "Multi-organ transplant surgeon wanted in Abu Dhabi"
EXPECTED = "Tuyển bác sĩ phẫu thuật ghép đa tạng tại Abu Dhabi"


def verify(page, baseline, revision):
    for attempt in range(4):
        try:
            prepare(page)
            break
        except AssertionError as error:
            if attempt == 3 or not re.search(r"HTTP (502|503|504)$", str(error)):
                raise
            sleep(20)
    for attempt in range(12):
        response = read_public(lambda: page.request.get(f"{ORIGIN}/api/jobs/{JOB_ID}?lang=vi", timeout=30000))
        if response.status == 404:
            emit("RECRUITMENT UNAVAILABLE", id=JOB_ID, baseline=baseline)
            if baseline:
                return
            raise AssertionError("Exact UAE listing unavailable; no release pass")
        assert response.ok, f"Detail HTTP {response.status}"
        row = response.json()
        actual = (row.get("translation") or {}).get("revision")
        emit("RECRUITMENT REVISION", actual=actual, expected=revision, baseline=baseline)
        if baseline or actual == revision:
            break
        if attempt == 11:
            raise AssertionError("Expected deployed revision not observed")
        sleep(20)
    assert row["source"] == "platsbanken" and row["title"].rstrip(".") == ORIGINAL and row["apply_url"] == SOURCE
    comparison = publisher_check(row)
    assert comparison.get("status") == "matched", f"Official source not matched: {comparison}"
    rendered = title_of(row)
    emit("RECRUITMENT DETAIL", id=JOB_ID, baseline=baseline, revision=actual, original=row["title"],
         rendered=rendered, region=row.get("region"), country=row.get("country"),
         publisher=comparison, missing=row["translation"].get("missing"), source_url=SOURCE)
    for width in ((390,) if baseline else (390, 1366)):
        page.set_viewport_size({"width": width, "height": 844})
        with page.expect_response(lambda resp: urlparse(resp.url).path == "/api/jobs" and
                                  parse_qs(urlparse(resp.url).query).get("country") == ["AE"] and
                                  parse_qs(urlparse(resp.url).query).get("lang") == ["vi"], timeout=120000) as pending:
            open_page(page, ORIGIN + "/?country=AE&page=1")
        assert pending.value.ok
        items = pending.value.json().get("jobs", [])
        exact = next(((index, item) for index, item in enumerate(items) if item.get("id") == JOB_ID), None)
        assert exact is not None, "Exact vacancy not found in first bounded UAE page"
        index, item = exact
        assert item["title"] == row["title"] and item.get("source") == "platsbanken"
        assert (item.get("translation") or {}).get("revision") == actual
        card = page.locator("article.job-card").nth(index)
        expect(card.locator(".job-title")).to_have_text(rendered, timeout=60000)
        detail = open_detail(page, card, lambda resp: urlparse(resp.url).path == f"/api/jobs/{JOB_ID}" and
                             parse_qs(urlparse(resp.url).query).get("lang") == ["vi"]).json()
        assert detail["id"] == JOB_ID and detail["apply_url"] == SOURCE
        assert detail["title"] == row["title"] and title_of(detail) == rendered
        assert detail["translation"].get("revision") == actual
        dialog = page.get_by_role("dialog")
        expect(dialog.get_by_role("heading", level=2)).to_have_text(rendered, timeout=60000)
        if rendered != row["title"]:
            dialog.get_by_role("button", name="Xem bản gốc", exact=True).click()
            expect(dialog.get_by_role("heading", level=2)).to_have_text(row["title"])
            dialog.get_by_role("button", name="Xem bản dịch", exact=True).click()
            expect(dialog.get_by_role("heading", level=2)).to_have_text(rendered)
        expect(dialog.get_by_role("link", name=re.compile("Ứng tuyển trên trang đăng tin gốc"))).to_have_attribute("href", SOURCE)
        emit("RECRUITMENT BROWSER", id=JOB_ID, baseline=baseline, width=width, revision=actual, rendered=rendered,
             original_toggle=rendered != row["title"], publisher_apply=True, description_missing="description" in detail["translation"].get("missing", []))
        dialog.get_by_role("button", name="Đóng", exact=True).click()
        if not baseline:
            assert rendered.rstrip(".。") == EXPECTED and "title" not in detail["translation"].get("missing", [])
            assert "truy nã" not in rendered.casefold()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", action="store_true")
    args = parser.parse_args()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(locale="en-US", viewport={"width":390,"height":844})
        try:
            verify(context.new_page(), args.baseline, expected_revision())
        finally:
            context.close()
            browser.close()


if __name__ == "__main__":
    main()
