"""Run against an isolated board. All employer and widget traffic stays in the fixture."""
import time
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect

from marketplace_consent import run_browser_case
from reading_language import agreed_context
from agreed_client import agreed_client
from extensions import db
from models import Job, JobOrigin, SourceRefresh

APPLY = "https://dfatcareers.nga.net.au/?jati=FA83F2A6-BBDB-B881-4D89-ED917FFBD96A"
EVENTS = "/api/campaigns/hanoi_jobs/"
TAGS = "&utm_source=facebook&utm_medium=organic_social&utm_campaign=hanoi_jobs&utm_content="


def exercise(browser, origin, app):
    with app.app_context():
        for title, url in (("Senior Public Diplomacy Officer", APPLY), ("Other Hanoi vacancy", APPLY.replace("FA83", "AAAA"))):
            db.session.add(Job(title=title, country="Vietnam", region="Hanoi", apply_url=url,
                               origin=JobOrigin(source="dfatvn", external_id=url, active=True)))
        db.session.add(SourceRefresh(source="dfatvn", started_ns=time.time_ns()))
        db.session.commit()

    headers = {"X-iJobBoard-Event": "1", "Sec-Fetch-Site": "same-origin"}
    api = agreed_client(app)
    endpoint = EVENTS + "page/vacancy_view"
    # Guests browse without a separate agreement, so their campaign counts are accepted too.
    assert app.test_client().post(endpoint, headers=headers).status_code == 204
    assert api.get(endpoint).status_code == 405
    assert api.post(endpoint).status_code == 403
    assert api.post(endpoint, headers={**headers, "Sec-Fetch-Site": "cross-site"}).status_code == 403
    assert api.post(EVENTS + "unknown/employer_click", headers=headers).status_code == 404
    assert api.post(EVENTS + "page/application", headers=headers).status_code == 404

    for suffix, placement in (("", None), (TAGS + "page", "page"), (TAGS + "group", "group"),
                              (TAGS + "page&ijb_test=1", "test-page"), (TAGS + "group&ijb_test=1", "test-group"),
                              (TAGS.replace("hanoi_jobs", "another_campaign") + "page", None)):
        # Visitors in Vietnam, where job seeker signup is closed, apply on the publisher's site. English is chosen.
        with agreed_context(browser, origin, locale="en-US", extra_http_headers={"CF-IPCountry": "VN"}) as context:
            context.add_cookies([{"name": "ijoboard.language", "value": "en", "url": origin}])
            context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(origin + "/")
                          else route.fulfill(status=200, content_type="text/html", body="Fixture destination"))
            page = context.new_page()
            signals = []
            page.on("response", lambda response: signals.append((urlsplit(response.url).path, response.status))
                    if response.url.startswith(origin + EVENTS) else None)
            page.goto(origin + "/?country=VN" + suffix)
            if placement == "group":
                page.get_by_role("button", name="Hanoi", exact=True).click()
                assert parse_qs(urlsplit(page.url).query)["region"] == ["Hanoi"]
            page.get_by_role("button", name="Other Hanoi vacancy", exact=True).click()
            details = page.get_by_role("dialog")
            expect(details.get_by_role("link", name="See this job on the publisher’s site")).to_be_visible()
            details.get_by_role("button", name="Close").click()
            assert signals == []

            card = page.get_by_role("button", name="Senior Public Diplomacy Officer", exact=True)
            if placement:
                with page.expect_response(origin + EVENTS + placement + "/vacancy_view"):
                    card.click()
            else:
                card.click()
            apply = details.get_by_role("link", name="See this job on the publisher’s site")
            expect(apply).to_have_attribute("href", APPLY)
            with page.expect_popup() as employer:
                if placement:
                    with page.expect_response(origin + EVENTS + placement + "/employer_click"):
                        apply.press("Enter")
                else:
                    apply.press("Enter")
            expect(employer.value).to_have_url(APPLY)
            employer.value.close()

            details.get_by_role("button", name="Close").click()
            card.click()
            with page.expect_popup() as repeated:
                apply.click()
            repeated.value.close()
            expected = [(EVENTS + placement + "/" + event, 204) for event in ("vacancy_view", "employer_click")] if placement else []
            assert signals == expected, (suffix, expected, signals)
            if placement == "page":
                page.route("**/api/campaigns/**", lambda route: route.abort())
                page.goto(origin + "/?country=VN" + suffix)
                card.click()
                with page.expect_popup() as without_measurement:
                    apply.click()
                expect(without_measurement.value).to_have_url(APPLY)


if __name__ == "__main__":
    run_browser_case(exercise)
    print("Passed signed-out Hanoi placement, test traffic, employer link and repeat-activation checks.")
