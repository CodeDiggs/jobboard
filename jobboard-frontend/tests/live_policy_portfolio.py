"""Read-only source-matched policy-portfolio audit (issue 203).

The board has selected-field permission, not a copy of the full official
description. Compare exact title, publisher post, workplace and Apply URL.
The baseline observes old wording; the release requires the new revision.
"""
import argparse
import json
import re
from time import sleep
from urllib.parse import parse_qs, urlparse
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from bs4 import BeautifulSoup
from playwright.sync_api import expect, sync_playwright
from live_reading_language import ORIGIN, open_page, open_detail, read_public
from live_eeas_sections import prepare
from live_exact_translation import expected_revision, title_of
from live_multilingual_audit import tr, assert_language, emit

JOB_ID = 172133
POST = "528564"
TITLE = "Policy Officer (Connectivity, Energy)"
SITE = "https://enlargement.ec.europa.eu/about-us/career-opportunities_en"
APPLY = SITE + "#:~:text=" + POST
EXPECTED = "Chuyên viên chính sách (Kết nối hạ tầng, Năng lượng)"
SOURCE = "enestam"


def plain(tag):
    return " ".join(tag.get_text(" ", strip=True).split())


def verify_official():
    request = Request(SITE, headers={"User-Agent": "iJobBoard translation QA (support@ijoboard.com)"})
    try:
        with urlopen(request, timeout=30) as response:
            soup = BeautifulSoup(response.read(), "html.parser")
    except HTTPError as error:
        # A rate limit is an unavailable source observation, never a pass.
        # Do not retry or use another endpoint to evade the publisher's limit.
        emit("PORTFOLIO SOURCE UNVERIFIED", post=POST, status=error.code, url=SITE)
        raise
    matches = []
    for table in soup.select("main table"):
        fields = {}
        for row in table.select("tr"):
            cells = row.find_all(["td", "th"], recursive=False)
            if len(cells) == 2:
                fields[plain(cells[0])] = cells[1]
        if "VACANCY NOTICE / JOB DESCRIPTION" not in fields:
            continue
        notice = fields["VACANCY NOTICE / JOB DESCRIPTION"]
        if not any(plain(link) == POST for link in notice.select("a[href]")):
            continue
        matches.append(fields)
    assert len(matches) == 1, "exact official post not found; not verified"
    fields = matches[0]
    assert plain(fields["TITLE"]) == TITLE
    entity = plain(fields["ENTITY"])
    assert "Armenia" in entity and "Yerevan" in entity
    purpose = plain(fields["OVERALL PURPOSE"]).casefold()
    assert all(word in purpose for word in ("connectivity", "energy", "renewables", "digital"))
    assert "investments" in purpose
    assert plain(fields["DEADLINE"]) == "5 January 2027"
    emit("PORTFOLIO SOURCE", post=POST, title=TITLE, region="Yerevan", country="Armenia",
         connectivity_investment_energy_digital=True, deadline="2027-01-05", url=APPLY)


def detail_matches(response):
    p = urlparse(response.url)
    return p.path == f"/api/jobs/{JOB_ID}" and parse_qs(p.query).get("lang") == ["vi"]


def check_identity(row):
    assert row["id"] == JOB_ID and row["source"] == SOURCE
    assert row["title"] == TITLE and row["apply_url"] == APPLY
    assert row["region"] == "Yerevan" and row["country"] == "Armenia"
    assert not row.get("description"), "publisher selected-field boundary changed"
    assert row.get("application_method") == "publisher"


def detail_read(page):
    response = read_public(lambda: page.request.get(f"{ORIGIN}/api/jobs/{JOB_ID}?lang=vi", timeout=30000))
    if response.status == 404:
        emit("PORTFOLIO UNAVAILABLE", id=JOB_ID, post=POST)
    assert response.ok, f"exact detail HTTP {response.status}; not verified"
    return response.json()


def require_translation(row, revision):
    t = row["translation"]
    assert t["language"] == "vi" and t["revision"] == revision
    assert title_of(row) == EXPECTED
    assert t["complete"] and not t.get("missing") and not t.get("original_title_range")


def check_browser(page, width, baseline, revision):
    page.set_viewport_size({"width": width, "height": 844})
    def listing(response):
        p = urlparse(response.url)
        q = parse_qs(p.query)
        return p.path == "/api/jobs" and q.get("country") == ["AM"] and q.get("lang") == ["vi"]
    with page.expect_response(listing, timeout=120000) as pending:
        open_page(page, ORIGIN + "/?country=AM&page=1")
    assert pending.value.ok
    items = pending.value.json().get("jobs", [])
    exact = next(((index, item) for index, item in enumerate(items) if item.get("id") == JOB_ID), None)
    assert exact is not None, "exact job absent from bounded first Armenia page"
    index, item = exact
    assert item["title"] == TITLE and item["source"] == SOURCE
    t = item["translation"]
    assert t["language"] == "vi"
    card = page.locator("article.job-card").nth(index)
    expect(card.locator(".job-title")).to_have_text(title_of(item), timeout=60000)
    detail = open_detail(page, card, detail_matches).json()
    check_identity(detail)
    assert detail["translation"]["revision"] == t["revision"]
    dialog = page.get_by_role("dialog")
    expect(dialog.get_by_role("heading", level=2)).to_have_text(title_of(detail))
    expect(dialog.get_by_role("link", name=tr("vi", "Apply on original site"))).to_have_attribute("href", APPLY)
    toggle = title_of(detail) != TITLE
    if toggle:
        dialog.get_by_role("button", name=tr("vi", "Show original"), exact=True).click()
        expect(dialog.get_by_role("heading", level=2)).to_have_text(TITLE)
        dialog.get_by_role("button", name=tr("vi", "Show translation"), exact=True).click()
        expect(dialog.get_by_role("heading", level=2)).to_have_text(title_of(detail))
    emit("PORTFOLIO BROWSER", id=JOB_ID, post=POST, width=width, baseline=baseline, revision=t["revision"],
         card_title=title_of(item), detail_title=title_of(detail), missing=detail["translation"].get("missing"),
         original_toggle=toggle, publisher_apply=True, original=TITLE)
    if not baseline:
        require_translation(item, revision)
        require_translation(detail, revision)
        assert toggle
    dialog.get_by_role("button", name=tr("vi", "Close"), exact=True).click()
    page.reload(wait_until="domcontentloaded", timeout=60000)
    assert_language(page, "vi")
    repeat = detail_read(page)
    check_identity(repeat)
    assert repeat["translation"]["revision"] == t["revision"]
    emit("PORTFOLIO RELOAD", id=JOB_ID, revision=repeat["translation"]["revision"],
         title=title_of(repeat), missing=repeat["translation"].get("missing"), baseline=baseline)
    if not baseline:
        require_translation(repeat, revision)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--source-only", action="store_true")
    mode.add_argument("--board-only", action="store_true")
    args = parser.parse_args()
    if not args.board_only:
        verify_official()
    if args.source_only:
        return
    revision = expected_revision()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(locale="en-US", viewport={"width":390, "height":844})
        try:
            page = context.new_page()
            prepare(page)
            if not args.baseline:
                for attempt in range(12):
                    row = detail_read(page)
                    check_identity(row)
                    actual = row["translation"]["revision"]
                    emit("PORTFOLIO REVISION", actual=actual, expected=revision)
                    if actual == revision:
                        break
                    if attempt == 11:
                        raise AssertionError("Expected revision not deployed")
                    sleep(20)
            for width in ((390,) if args.baseline else (390,1366)):
                check_browser(page, width, args.baseline, revision)
        finally:
            context.close()
            browser.close()


if __name__ == "__main__":
    main()
