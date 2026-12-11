"""Compare the two authorized selected-field embassy postings with official notices."""
import argparse
import json
import re
from urllib.parse import urlparse, parse_qs
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup
from playwright.sync_api import expect, sync_playwright

from live_reading_language import ORIGIN, open_page, read_public
from live_eeas_sections import prepare, wait_for_revision
from live_exact_translation import expected_revision, title_of
from live_multilingual_audit import tr, assert_language, digest, emit

CASES = {
    166862: ("UG", "Kampala", "BZ-2026-3491"),
    166863: ("MZ", "Maputo", "BZ-2026-7025"),
}
SALARY = "EUR 800 per month (internship allowance)"
DESCRIPTION = ("Paid embassy internship. Applicants must have Dutch nationality and remain "
               "enrolled at a recognized educational institution throughout the internship. "
               "See the employer’s notice for the specific course and language requirements.")
TERMS = "https://www.sso3w.nl/onze-diensten/stages"


def fetch_public(url):
    request = Request(url, headers={"User-Agent": "iJobBoard translation QA (support@ijoboard.com)"})
    with urlopen(request, timeout=30) as response:
        return BeautifulSoup(response.read(), "html.parser")


def plain(node):
    return " ".join(node.get_text(" ", strip=True).casefold().split())


def verify_programme():
    text = plain(fetch_public(TERMS))
    assert "gedurende de gehele stageperiode ingeschreven" in text
    assert "géén nederlandse nationaliteit" in text
    assert "niet bij een nederlandse vertegenwoordiging in het buitenland" in text
    assert "je hebt recht op een stagevergoeding" in text
    emit("INTERNSHIP PROGRAMME", nationality=True, enrollment=True, allowance_paid_to_intern=True, url=TERMS)


def source_facts(city, ref):
    url = f"https://www.werkenvoornederland.nl/vacatures/stage-bij-de-nederlandse-ambassade-te-{city.lower()}-{ref}"
    soup = fetch_public(url)
    data = next(json.loads(x.get_text(), strict=False) for x in soup.select('script[type="application/ld+json"]')
                if isinstance(json.loads(x.get_text(), strict=False), dict) and
                json.loads(x.get_text(), strict=False).get("@type") == "JobPosting")
    assert data["title"].strip().casefold() == f"stage bij de nederlandse ambassade te {city}".casefold()
    assert data.get("employmentType") == "INTERN"
    employer = data["hiringOrganization"]["name"]
    # The importer strips surrounding whitespace. Keep the exact employer
    # identity, but do not reject the same official name with formatting space.
    assert employer.strip() == "Ministerie van Buitenlandse Zaken", f"unexpected employer: {employer!r}"
    pay = data["baseSalary"]
    assert pay["currency"] == "EUR" and pay["value"]["value"] == 800 and pay["value"]["unitText"] == "MONTH"
    requirements = plain(soup.select_one("#dit_vragen_wij_anchor"))
    assert "nederlands" in requirements and "engels" in requirements
    bachelor = "bachelorfase" in requirements and "afgerond" in requirements
    if city == "Kampala":
        assert bachelor
    # Only facts/booleans are logged. Full publisher prose stays on the original.
    return url, data["title"].strip(), {"amount": 800, "currency": "EUR", "period": "MONTH",
                                "dutch_and_english": True, "bachelor_phase_completed_required": bachelor}


def observe(page, jid, case, baseline, revision):
    market, city, ref = case
    url, original, source = source_facts(city, ref)
    snapshots = []
    for read in ("first", "retry"):
        response = read_public(lambda: page.request.get(f"{ORIGIN}/api/jobs/{jid}?lang=vi", timeout=120000))
        if response.status == 404:
            emit("INTERNSHIP UNAVAILABLE", id=jid, read=read)
            raise AssertionError("exact listing unavailable; not verified")
        assert response.ok, f"detail HTTP {response.status}"
        row = response.json()
        t = row["translation"]
        f = t.get("fields") or {}
        assert row["id"] == jid and row["source"] == "werkenstages"
        assert row["title"] == original and row["salary_text"] == SALARY and row["description"] == DESCRIPTION
        assert row["apply_url"] == url and row.get("region") == city
        assert row.get("application_method") == "publisher"
        assert t["language"] == "vi"
        if not baseline:
            assert t["revision"] == revision
            assert t["complete"] and not t.get("missing") and not t.get("original_description_ranges")
            assert title_of(row) == f"Thực tập tại Đại sứ quán Hà Lan ở {city}"
            assert f.get("salary_text") == "Thực tập sinh nhận phụ cấp 800 EUR mỗi tháng."
            assert "Kỳ thực tập có phụ cấp tại đại sứ quán." in f.get("description", "")
            assert "phải có quốc tịch Hà Lan" in f["description"]
            assert "trong suốt thời gian thực tập" in f["description"]
        emit("INTERNSHIP DETAIL", id=jid, read=read, baseline=baseline, revision=t["revision"],
             title=title_of(row), salary=f.get("salary_text") or row["salary_text"],
             description=f.get("description") or row["description"], missing=t.get("missing"),
             ranges=t.get("original_description_ranges"), source_url=url, source_facts=source,
             original_sha=digest(row["description"]))
        snapshots.append(row)
    row = snapshots[-1]
    current = row["translation"]["revision"]
    for width in ((390,) if baseline else (390, 1366)):
        page.set_viewport_size({"width":width,"height":844})
        def listing(resp):
            p = urlparse(resp.url)
            q = parse_qs(p.query)
            return p.path == "/api/jobs" and q.get("country") == [market] and q.get("lang") == ["vi"]
        with page.expect_response(listing, timeout=120000) as pending:
            open_page(page, ORIGIN + "/?country=" + market + "&page=1")
        assert pending.value.ok
        rows = pending.value.json().get("jobs", [])
        index, card_row = next((i, x) for i, x in enumerate(rows) if x["id"] == jid)
        assert card_row["title"] == row["title"] and card_row["salary_text"] == SALARY
        assert card_row["translation"]["revision"] == current
        card = page.locator("article.job-card").nth(index)
        expect(card.locator(".job-title")).to_have_text(title_of(card_row))
        expect(card.locator(".pay")).to_have_text((card_row["translation"].get("fields") or {}).get("salary_text") or SALARY)
        with page.expect_response(lambda resp: urlparse(resp.url).path == f"/api/jobs/{jid}" and
                                  parse_qs(urlparse(resp.url).query).get("lang") == ["vi"], timeout=120000) as detail:
            card.get_by_role("button", name=tr("vi", "View details")).click()
        assert detail.value.ok
        actual = detail.value.json()
        assert actual["id"] == jid and actual["apply_url"] == url
        assert actual["translation"]["revision"] == current
        dialog = page.get_by_role("dialog")
        expect(dialog.get_by_role("heading", level=2)).to_have_text(title_of(actual))
        expect(dialog.get_by_role("link", name=tr("vi", "Apply on original site"))).to_have_attribute("href", url)
        pay = dialog.locator(".job-facts dt").filter(has_text=re.compile("^Lương$")).locator("xpath=following-sibling::dd[1]")
        rendered = (actual["translation"].get("fields") or {}).get("salary_text") or SALARY
        expect(pay).to_have_text(rendered)
        original_toggle = dialog.get_by_role("button", name=tr("vi", "Show original"), exact=True)
        toggled = original_toggle.count() == 1
        if toggled:
            original_toggle.click()
            expect(dialog.get_by_role("heading", level=2)).to_have_text(original)
            expect(pay).to_have_text(SALARY)
            dialog.get_by_role("button", name=tr("vi", "Show translation"), exact=True).click()
            expect(pay).to_have_text(rendered)
        if not baseline:
            assert toggled and actual["translation"]["complete"]
            assert title_of(card_row) == title_of(actual) == f"Thực tập tại Đại sứ quán Hà Lan ở {city}"
            assert rendered == "Thực tập sinh nhận phụ cấp 800 EUR mỗi tháng."
        dialog.get_by_role("button", name=tr("vi", "Close"), exact=True).click()
        page.reload(wait_until="domcontentloaded", timeout=60000)
        assert_language(page, "vi")
        emit("INTERNSHIP BROWSER", id=jid, width=width, baseline=baseline, revision=current,
             card_title=title_of(card_row), detail_title=title_of(actual),
             salary=rendered, publisher_apply=True, original_toggle=toggled, reload=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", action="store_true")
    args = parser.parse_args()
    revision = expected_revision()
    verify_programme()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(locale="en-US", viewport={"width":390,"height":844})
        try:
            page = context.new_page()
            prepare(page)
            if not args.baseline:
                wait_for_revision(page, revision)
            for jid, case in CASES.items():
                observe(page, jid, case, args.baseline, revision)
        finally:
            context.close()
            browser.close()


if __name__ == "__main__":
    main()
