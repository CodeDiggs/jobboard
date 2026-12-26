"""Test durable links against disposable jobs, signed-out browsers and a simulated purchase."""
import time
from urllib.parse import urlsplit

from playwright.sync_api import expect

from hanoi_campaign import APPLY, EVENTS, TAGS
from marketplace_consent import login, register, run_browser_case, upload
from marketplace_placements import confirm_checkout, draft
from reading_language import agreed_context
from agreed_client import agreed_client
from extensions import db
from models import Job, JobDeadline, JobOrigin, JobPlace, SourceRefresh
from test_marketplace import signed_test_event
from utils.listing_version import mark_listings_changed

HANOI = "/?country=VN&job=172036"
TITLE = "Senior Public Diplomacy Officer"
IN_VIETNAM = {"CF-IPCountry": "VN"}
REFERRAL = "&utm_source=dav_alumni&utm_medium=referral&utm_campaign=hanoi_jobs"
GUINEA = ("https://www.eeas.europa.eu/delegations/guinea/stage-subventionne-pour-jeunes-diplomes-"
          "au-sein-de-la-delegation-de-lue-en-republique-de-guinee_en")
UNAVAILABLE = "This listing is no longer available."


def seed(app):
    with app.app_context():
        for source in ("dfatvn", "eeasgn"):
            db.session.add(SourceRefresh(source=source, started_ns=time.time_ns()))
        db.session.add_all([
            Job(id=172036, title=TITLE, country="Vietnam", region="Hanoi", apply_url=APPLY,
                origin=JobOrigin(source="dfatvn", company="Department of Foreign Affairs and Trade", external_id=APPLY)),
            Job(id=177238, title="Stage en Guinée", country="Guinea", region="Conakry", apply_url=GUINEA,
                description="Seuls les citoyens guinéens sont admissibles. Une subvention mensuelle est prévue.",
                origin=JobOrigin(source="eeasgn", external_id=GUINEA)),
            Job(id=137425, title="Expired fixture", country="Åland Islands", region="Mariehamn",
                deadline=JobDeadline(expires_at=int(time.time()) - 1)),
            Job(id=103157, title="Withdrawn fixture", country="Sweden", region="Stockholm",
                origin=JobOrigin(source="platsbanken", external_id="removed", active=False)),
            Job(id=500, title="Two locations", country="France", region="Paris",
                places=[JobPlace(country="Canada", region="Québec")]),
        ])
        for key, country in [(601, "New Caledonia"), (602, "New Caledonia"), (603, "Wallis and Futuna")]:
            db.session.add(Job(id=key, title=f"Temporary {key}", country=country, region="Test",
                               deadline=JobDeadline(expires_at=int(time.time()) + 3600)))
        db.session.commit()


def isolate(context, origin):
    context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(origin + "/")
                  else route.fulfill(status=200, content_type="text/html", body="Isolated publisher"))
    context.grant_permissions(["clipboard-read", "clipboard-write"], origin=origin)


def accept(page, target):
    # Guests browse without a separate agreement page. The Terms are accepted at signup.
    page.goto(target)
    expect(page).to_have_url(target)


def unavailable(page, target):
    page.goto(target)
    modal = page.get_by_role("dialog")
    expect(modal.get_by_role("status")).to_have_text(UNAVAILABLE)
    expect(modal.get_by_role("button", name="Browse other countries")).to_be_visible()
    expect(modal.locator("a, .copy-job-link, .description")).to_have_count(0)
    return modal


def publisher(browser, origin, app):
    # A visitor in Vietnam, where job seeker signup is closed, applies on the publisher's site.
    with browser.new_context(locale="vi-VN", viewport={"width": 360, "height": 640},
                             is_mobile=True, has_touch=True, extra_http_headers=IN_VIETNAM) as context:
        isolate(context, origin)
        page = context.new_page()
        signals = []
        page.on("response", lambda res: signals.append((urlsplit(res.url).path, res.status)) if EVENTS in res.url else None)
        assert context.request.get(origin + "/api/jobs/172036").status == 200
        with page.expect_response(lambda res: urlsplit(res.url).path == "/api/jobs/172036") as detail:
            accept(page, origin + HANOI)
        listing = detail.value.json()
        assert listing["id"] == 172036 and listing["title"] == TITLE
        displayed = listing.get("translation", {}).get("fields", {}).get("title", TITLE)
        modal = page.get_by_role("dialog")
        apply = modal.locator("a.primary-button")
        expect(apply).to_have_attribute("href", APPLY)
        expect(modal.locator(".job-facts")).to_contain_text("CC BY 4.0")
        expect(page.locator("html")).to_have_attribute("lang", "vi")
        expect(modal.locator("h2")).to_have_text(displayed)
        assert modal.evaluate("el => el.scrollWidth <= el.clientWidth")
        # Before any tap or scroll, the employer action must fit inside the dialog.
        expect(apply).to_be_in_viewport(ratio=1)
        expect(modal.locator(".copy-job-link button")).to_be_visible()
        if displayed != TITLE:
            modal.get_by_role("button", name="Xem bản gốc").tap()
            expect(modal.locator("h2")).to_have_text(TITLE)
            expect(apply).to_have_attribute("href", APPLY)
            modal.get_by_role("button", name="Xem bản dịch").tap()
            expect(modal.locator("h2")).to_have_text(displayed)
        modal.get_by_role("button", name="Đóng", exact=True).click()
        expect(page).to_have_url(origin + "/?country=VN")
        original = origin + "/?country=VN&region=Hanoi" + TAGS + "page&ijb_test=1"
        page.goto(original)
        with page.expect_response(origin + EVENTS + "test-page/vacancy_view"):
            page.locator(".job-title").click()
        expect(page).to_have_url(original + "&job=172036")
        modal.locator(".copy-job-link button").click()
        expect(modal.locator(".copy-job-link")).to_have_text("Đã sao chép liên kết")
        assert page.evaluate("navigator.clipboard.readText()") == origin + HANOI
        with page.expect_popup() as employer, page.expect_response(origin + EVENTS + "test-page/employer_click"):
            apply.click()
        expect(employer.value).to_have_url(APPLY)
        employer.value.close()
        page.go_back()
        expect(page).to_have_url(original)
        expect(modal).to_have_count(0)
        page.go_forward()
        expect(apply).to_have_attribute("href", APPLY)
        assert signals == [(EVENTS + "test-page/" + kind, 204) for kind in ("vacancy_view", "employer_click")]

        with app.app_context():
            db.session.add_all(Job(title=f"Newer {n}", country="Vietnam", region="Hanoi") for n in range(26))
            mark_listings_changed()
            db.session.commit()
        page.goto(origin + HANOI)
        page.reload()
        expect(page.locator(".job-card")).to_have_count(25)
        for title in {TITLE, displayed}:
            expect(page.locator(".job-card").filter(has_text=title)).to_have_count(0)
        expect(modal.locator("h2")).to_have_text(displayed)
        expect(apply).to_have_attribute("href", APPLY)
        expect(page.locator("html")).to_have_attribute("lang", "vi")
        with page.expect_popup() as untagged:
            apply.click()
        untagged.value.close()
        assert len(signals) == 2
        modal.get_by_role("button", name="Đóng", exact=True).click()
        page.locator("select.language-choice").select_option("en")
        expect(page.locator("html")).to_have_attribute("lang", "en")
        page.goto(origin + HANOI)
        expect(apply).to_have_attribute("href", APPLY)
        page.reload()
        expect(page.locator("html")).to_have_attribute("lang", "en")
        expect(modal.locator("h2")).to_have_text(TITLE)
        print("Vietnamese mobile, consent, source, region, history and page-two reload passed. "
              "Test-only signals: one view, one employer click. Untagged: none.")

    for suffix, placement in ((REFERRAL, "dav-alumni"), (REFERRAL + "&ijb_test=1", "test-dav-alumni"),
                              (REFERRAL.replace("dav_alumni", "other"), None)):
        with browser.new_context(locale="en-US", extra_http_headers=IN_VIETNAM) as context:
            isolate(context, origin)
            context.add_cookies([{"name": "ijoboard.language", "value": "en", "url": origin}])
            page = context.new_page()
            signals = []
            page.on("response", lambda res: signals.append(urlsplit(res.url).path) if EVENTS in res.url else None)
            if placement:
                with page.expect_response(origin + EVENTS + placement + "/vacancy_view"):
                    accept(page, origin + HANOI + suffix)
            else:
                accept(page, origin + HANOI + suffix)
            apply = page.get_by_role("dialog").locator("a.primary-button")
            expect(apply).to_have_attribute("href", APPLY)
            with page.expect_popup() as outbound:
                if placement:
                    with page.expect_response(origin + EVENTS + placement + "/employer_click"):
                        apply.click()
                else:
                    apply.click()
            outbound.value.close()
            expected = [EVENTS + placement + "/" + kind for kind in ("vacancy_view", "employer_click")] if placement else []
            assert sorted(signals) == sorted(expected), signals
    print("Alumni referral, separate operator checks and unknown source exclusion passed.")

    # A visitor in France, where job seeker signup is closed, applies on the publisher's site.
    with browser.new_context(locale="fr-FR", extra_http_headers={"CF-IPCountry": "FR"}) as context:
        isolate(context, origin)
        page = context.new_page()
        accept(page, origin + "/?country=GN&job=177238")
        for reload_page in (False, True):
            if reload_page:
                page.reload()
            modal = page.get_by_role("dialog")
            # Signed out where signup is closed: the opening lines (here the whole short text) and the original posting.
            expect(modal.locator(".job-excerpt")).to_contain_text("citoyens guinéens")
            expect(modal.locator(".job-excerpt")).to_contain_text("subvention mensuelle")
            expect(modal.locator(".job-facts")).to_contain_text("European External Action Service")
            expect(modal.locator("a.primary-button")).to_have_attribute("href", GUINEA)
        print("Guinea eligibility, monthly grant, attribution and original route passed.")


def stale_links(browser, origin, app):
    with agreed_context(browser, origin, locale="en-US") as context:
        isolate(context, origin)
        page = context.new_page()
        for query in ("AX&job=137425", "SE&job=103157", "GN&job=172036", "VN&job=172036&job=177238",
                      "VN&job=../", "VN&job=", "VN&job=9007199254740992"):
            unavailable(page, origin + "/?country=" + query)

        page.goto(origin + "/?country=CA&job=500")
        modal = page.get_by_role("dialog")
        expect(modal.locator(".job-facts")).to_contain_text("Québec")
        # The first catalog revision also triggers a refresh. Hold both reads offline
        # so the automatic recovery cannot race the visitor's manual retry.
        page.route("**/api/listing-version", lambda route: route.fulfill(status=503))
        page.route("**/api/jobs/172036?*", lambda route: route.fulfill(status=503))
        page.goto(origin + HANOI)
        expect(modal.get_by_role("alert")).to_have_text("Job details could not be loaded.")
        page.unroute("**/api/jobs/172036?*")
        modal.get_by_role("button", name="Try again").click()
        # A guest outside the closed signup regions sees the account step before the employer link.
        expect(modal.get_by_role("button", name="Create a free account", exact=True)).to_be_visible()
        page.unroute("**/api/listing-version")
        with app.app_context():
            db.session.get(Job, 172036).origin.active = False
            mark_listings_changed()
            db.session.commit()
        expect(modal.get_by_role("status")).to_have_text(UNAVAILABLE, timeout=20000)
        expect(modal.locator("a")).to_have_count(0)
        unavailable(page, origin + HANOI)

        for market, ids in (("NC", (601, 602)), ("WF", (603,))):
            target = origin + f"/?country={market}&job={ids[0]}"
            page.goto(origin + "/")
            expect(page.locator(f'.country-card[href*="country={market}"]')).to_have_count(1)
            page.goto(target)
            expect(page.locator(".job-card")).to_have_count(len(ids))
            expect(modal.locator("h2")).to_have_text(f"Temporary {ids[0]}")
            with app.app_context():
                for key in ids:
                    db.session.get(Job, key).deadline.expires_at = int(time.time()) - 1
                mark_listings_changed()
                db.session.commit()
            unavailable(page, target)
            expect(page.locator(".job-card")).to_have_count(0)
            modal.get_by_role("button", name="Browse other countries").click()
            expect(page).to_have_url(origin + "/")
            expect(page.locator(".country-grid")).to_be_visible()
            expect(page.locator(f'.country-card[href*="country={market}"]')).to_have_count(0)
        print("Closed IDs, wrong markets, malformed links, retry, live withdrawal and NC 2→0 / WF 1→0 passed.")


def direct(browser, origin, app):
    # Reuse Marketplace's isolated order path and simulated checkout. No payment leaves this process.
    app.config.update(JOBBOARD_ENV="development", STRIPE_SECRET_KEY="sk_test_fixture",
                      STRIPE_WEBHOOK_SECRET="whsec_fixture", PUBLIC_APP_URL="https://board.example")
    api = agreed_client(app)
    _, headers, password = register(api, "employer", "link-owner")
    private = draft(api, headers, "standard", "CA", "Never public draft")
    active = draft(api, headers, "standard", "CA", "Fixture direct opening")
    confirm_checkout(api, headers, active, None)
    orders = {o["id"]: o for o in api.get("/api/placements", headers=headers).json}
    assert orders[private["id"]]["job_id"] is None
    order = orders[active["id"]]
    assert order["status"] == "active" and order["amount"] == 2900
    link = origin + "/?country=CA&job=" + str(order["job_id"])
    with browser.new_context(locale="en-US") as owner, browser.new_context(locale="en-US") as guest:
        isolate(owner, origin)
        isolate(guest, origin)
        desk = owner.new_page()
        login(desk, origin, "/?view=employer", "link-owner@example.invalid", password)
        rows = desk.locator("#my-placements li")
        expect(rows.filter(has_text=private["title"])).to_be_visible()
        expect(rows.filter(has_text=private["title"]).locator(".copy-job-link")).to_have_count(0)
        row = rows.filter(has_text=active["title"])
        row.get_by_role("button", name="Copy job link").click()
        expect(row.get_by_role("button", name="Link copied")).to_be_visible()
        assert desk.evaluate("navigator.clipboard.readText()") == link

        page = guest.new_page()
        page.add_init_script("Object.defineProperty(navigator, 'clipboard', {value: undefined})")
        accept(page, link)
        modal = page.get_by_role("dialog")
        expect(modal.locator("h2")).to_have_text(active["title"])
        expect(modal.get_by_role("button", name="Create a free account", exact=True)).to_be_visible()
        # A first-time applicant is offered signup first; existing accounts can still log in.
        expect(modal.get_by_role("button", name="Already have an account? Log in")).to_be_visible()
        expect(modal.locator("a.primary-button")).to_have_count(0)
        modal.get_by_role("button", name="Copy job link").click()
        expect(modal.get_by_role("textbox")).to_have_value(link)
        page.reload()
        expect(modal.get_by_role("button", name="Create a free account", exact=True)).to_be_visible()
        unavailable(page, origin + "/?country=CA&job=" + private["id"])
        expect(page.locator("body")).not_to_contain_text(private["title"])
        assert api.post("/api/placements/" + order["id"] + "/close", headers=headers).status_code == 200
        unavailable(page, link)
        desk.reload()
        expect(desk.locator("#my-placements li").filter(has_text=active["title"])).to_be_visible()
        expect(desk.locator("#my-placements .copy-job-link")).to_have_count(0)
        print("Standard employer copy, clipboard fallback, guest login, private draft and closed order passed.")


def refund(browser, origin, app):
    # Exercise the real webhook handler against Marketplace's simulated provider and disposable database.
    app.config.update(JOBBOARD_ENV="production", STRIPE_SECRET_KEY="sk_live_fixture",
                      STRIPE_WEBHOOK_SECRET="whsec_fixture", PUBLIC_APP_URL="https://board.example")
    api = agreed_client(app)
    receiver = app.test_client(use_cookies=False)
    _, employer, password = register(api, "employer", "refund-owner")
    _, seeker, _ = register(api, "seeker", "private-applicant")
    order = draft(api, employer, "standard", "CA", "Fixture reversible vacancy")
    paid = confirm_checkout(api, employer, order, receiver)
    active, = api.get("/api/placements", headers=employer).json
    assert active["status"] == "active" and active["amount"] == 2900
    job_id = active["job_id"]
    path = f"/api/jobs/{job_id}"
    application = api.post(path + "/applications", headers=seeker, json={
        "consent": True, "name": "Private fixture name", "resume_version": upload(api, seeker, 1)})
    assert application.status_code == 201
    private = (order["id"], paid["payment_intent"], paid["id"], "refund-owner@example.invalid",
               application.json["id"], "Private fixture name", "private-applicant@example.invalid", "fixture-1.pdf")

    with browser.new_context(locale="en-US") as owner, browser.new_context(locale="en-US") as guest:
        isolate(owner, origin)
        isolate(guest, origin)
        desk = owner.new_page()
        login(desk, origin, "/?view=employer", "refund-owner@example.invalid", password)
        row = desk.locator("#my-placements li").filter(has_text=order["title"])
        row.get_by_role("button", name="Copy job link").click()
        expect(row.get_by_role("button", name="Link copied")).to_be_visible()
        saved = desk.evaluate("navigator.clipboard.readText()")
        assert saved == origin + f"/?country=CA&job={job_id}"
        page = guest.new_page()

        def check_public(expected):
            # Inspect the signed-out browser's actual requests after the normal agreement.
            with page.expect_response(lambda r: urlsplit(r.url).path == path) as detail, \
                    page.expect_response(lambda r: urlsplit(r.url).path == "/api/jobs") as listings:
                if expected == 200:
                    accept(page, saved)
                    modal = page.get_by_role("dialog")
                    expect(modal.locator("h2")).to_have_text(order["title"])
                    expect(modal.get_by_role("button", name="Create a free account", exact=True)).to_be_visible()
                else:
                    unavailable(page, saved)
            expect(page).to_have_url(saved)
            response = detail.value
            assert response.status == expected, response.status
            assert listings.value.status == 200
            assert any(j["id"] == job_id for j in listings.value.json()["jobs"]) == (expected == 200)
            contents = response.text() + listings.value.text() + page.content()
            assert all(value not in contents for value in private)
            if expected == 200:
                assert response.json()["application_method"] == "direct"
                assert not {"payment_intent", "session_id", "amount", "owner_id", "applicants",
                            "applications", "email", "resume", "filename"}.intersection(response.json())
            else:
                assert order["title"] not in contents

        check_public(200)
        reversal = {"payment_intent": paid["payment_intent"], "refunded": True, "livemode": paid["livemode"]}
        for kind, payload in (("charge.refunded", reversal), ("checkout.session.completed", paid)):
            event = signed_test_event(kind, payload, event_id="evt_link_" + kind)
            assert receiver.post("/api/billing/webhook", **event).status_code == 200
            desk.get_by_role("button", name="Refresh", exact=True).click()
            expect(row.locator(".order-status")).to_have_text("reversed")
            expect(row.locator(".copy-job-link")).to_have_count(0)
            check_public(404)
        print("Same Standard URL returned 200, 404, 404 across refund and late completion. "
              "No copy action after refresh and no private data in the guest URL, page or detail.")


def exercise(browser, origin, app):
    seed(app)
    publisher(browser, origin, app)
    stale_links(browser, origin, app)
    direct(browser, origin, app)


if __name__ == "__main__":
    run_browser_case(exercise)
    # Give the simulated webhook flow its own customer records and payment mode.
    run_browser_case(refund)
