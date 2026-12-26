"""Exercise paid inventory and publisher Apply in an isolated catalog with a simulated provider."""
from datetime import datetime, timezone
from functools import partial
from unittest.mock import patch
import re

from playwright.sync_api import expect

from marketplace_consent import login, register, run_browser_case
from agreed_client import agreed_client
from extensions import db
from models import Job, JobOrigin, PlacementPayment
from test_marketplace import open_checkout_session, signed_test_event


def draft(api, headers, plan, country, title):
    fields = dict(plan=plan, country=country, title=title, company="Fixture employer",
                  region="Ontario" if country == "CA" else "Tokyo", description="Synthetic placement.")
    if plan == "sponsor":
        fields["url"] = "https://sponsor.example.invalid/" + ("japan" if country else "world")
    response = api.post("/api/placements", json=fields, headers=headers)
    assert response.status_code == 201, response.json
    return response.json


def confirm_checkout(api, headers, order, receiver):
    key = order["id"]
    live = receiver is not None
    mode = "live" if live else "test"
    session = open_checkout_session(key, order["amount"], f"cs_{mode}_{key}", live=live)
    paid = {**session, "status": "complete", "payment_status": "paid", "amount_total": order["amount"],
            "currency": "usd", "payment_intent": "pi_" + key}
    with patch("utils.placement_billing.stripe_client") as provider:
        stripe = provider.return_value.v1
        stripe.customers.create.return_value.id = "cus_inventory_fixture"
        stripe.checkout.sessions.create.return_value.to_dict.return_value = session
        path = "/api/placements/" + key + "/checkout"
        assert api.post(path, headers=headers, json={"checkout_mode": mode}).json == {"url": session["url"]}
        if receiver is None:
            stripe.checkout.sessions.retrieve.return_value.to_dict.return_value = paid
            recovered = api.post(path, headers=headers)
            assert recovered.status_code == 200 and "completed" in recovered.json["message"]
        else:
            assert all(job["title"] != order["title"] for job in api.get("/api/jobs?page=1").json["jobs"])
            assert all(banner["id"] != key for banner in api.get("/api/banners").json)
            # The employer never returns from Stripe. Replay the event on the cookie-free receiver.
            event = signed_test_event("checkout.session.completed", paid, event_id="evt_paid_" + key)
            for _ in range(2):
                assert receiver.post("/api/billing/webhook", **event).status_code == 200
            stripe.checkout.sessions.retrieve.assert_not_called()
        stripe.checkout.sessions.create.assert_called_once()
    return paid


def show_banner(slot, title, count):
    expect(slot.locator(".banner-label")).to_contain_text("Sponsored")
    for _ in range(count):
        if slot.get_by_role("heading", name=title, exact=True).is_visible():
            return
        slot.get_by_role("button", name="Next banner").click()
    raise AssertionError(f"Missing {title!r} in the {count} expected banners")


def exercise(browser, origin, app, *, via_webhook=False):
    # Both runs use a disposable catalog and a simulated provider.
    app.config.update(JOBBOARD_ENV="production" if via_webhook else "development",
                      STRIPE_SECRET_KEY="sk_live_fixture" if via_webhook else "sk_test_fixture",
                      STRIPE_WEBHOOK_SECRET="whsec_fixture", PUBLIC_APP_URL="https://board.example",
                      JAPAN_PUBLISHER_APPLICATIONS_ONLY=True)
    api = agreed_client(app)
    receiver = app.test_client(use_cookies=False) if via_webhook else None
    _, employer, password = register(api, "employer", "inventory-employer")
    publisher_url = "https://publisher.example.invalid/japan-opening"
    with app.app_context():
        db.session.add(Job(title="Publisher opening", country="Japan", region="Tokyo", apply_url=publisher_url,
                           origin=JobOrigin(source="jinji", external_id="synthetic-marketplace-opening")))
        db.session.commit()

    paid = {}
    for plan, country, title in (("spotlight", "CA", "Spotlight opening"), ("featured", "CA", "Featured opening"),
                                 ("standard", "CA", "Standard opening"), ("sponsor", "JP", "Japan sponsor"),
                                 ("sponsor", "", "Worldwide sponsor")):
        paid[title] = draft(api, employer, plan, country, title)
        confirm_checkout(api, employer, paid[title], receiver)

    orders = api.get("/api/placements", headers=employer).json
    assert {o["id"] for o in orders} == {o["id"] for o in paid.values()}
    assert all(o["status"] == "active" and o["has_payment_document"] for o in orders)
    for order in orders:
        assert order["ends_at"] - order["starts_at"] == order["days"] * 86400
        assert (order["job_id"] is None) == (order["plan"] == "sponsor")
    with app.app_context():
        assert {p.payment_intent for p in PlacementPayment.query.all()} == {"pi_" + o["id"] for o in orders}

    for plan in ("standard", "featured", "spotlight"):
        order = draft(api, employer, plan, "JP", "Japan draft " + plan)
        assert order["checkout_hold"]
        with patch("utils.placement_billing.stripe_client") as provider:
            held = api.post("/api/placements/" + order["id"] + "/checkout", headers=employer,
                            json={"checkout_mode": "live" if via_webhook else "test"})
            assert held.status_code == 409 and held.json["message"] == order["checkout_hold"]
            provider.assert_not_called()

    def banners(market):
        return {item["title"] for item in api.get("/api/banners", query_string=market).json}

    assert banners({}) == {"Worldwide sponsor", "Spotlight opening", "Japan sponsor"}
    assert banners({"country": "CA"}) == {"Worldwide sponsor", "Spotlight opening"}
    assert banners({"country": "JP"}) == {"Worldwide sponsor", "Japan sponsor"}
    assert banners({"country": "US"}) == {"Worldwide sponsor"}

    guest = browser.new_context(locale="en-US", reduced_motion="reduce")
    owner = browser.new_context(locale="en-US")
    try:
        desk = owner.new_page()
        login(desk, origin, "/?view=employer", "inventory-employer@example.invalid", password)
        # A returning employer reaches applicants without scrolling past the plans and the listing form.
        desk.get_by_role("button", name="Go to my placements and applicants").click()
        expect(desk.locator("#my-placements")).to_be_in_viewport()
        desk.get_by_text("How it works", exact=True).click()
        howto = desk.locator(".employer-howto")
        # An employer learns, before paying, who can apply and that applications are not emailed yet.
        expect(howto).to_contain_text("You see each applicant’s name, email address and résumé.")
        expect(howto).to_contain_text("We don’t email you when someone applies yet")
        expect(howto).to_contain_text("Norway or Vietnam see your listing’s opening lines but can’t apply through iJobBoard yet.")
        for plan in ("standard", "featured", "spotlight"):
            row = desk.locator("#my-placements li").filter(has_text="Japan draft " + plan)
            expect(row.get_by_role("button", name="Edit draft")).to_be_enabled()
            expect(row.get_by_role("button", name=re.compile(r"^Pay USD"))).to_be_disabled()

        page = guest.new_page()
        page.goto(origin + "/?country=CA")  # Guests browse without the entry gate.
        cards = page.locator(".job-card")
        expect(cards).to_have_count(3)
        assert set(cards.locator(".job-title").all_text_contents()[:2]) == {"Featured opening", "Spotlight opening"}
        expect(cards.nth(2).locator(".job-title")).to_have_text("Standard opening")
        expect(page.get_by_text("Sponsored · Featured job", exact=True)).to_have_count(2)
        slot = page.get_by_role("complementary", name="Advertising")
        show_banner(slot, "Spotlight opening", 2)
        slot.get_by_role("button", name="View the job").click()
        dialog = page.get_by_role("dialog")
        expect(dialog.get_by_role("heading", name="Spotlight opening")).to_be_visible()
        # Signed out, an employer's listing shows its opening lines and asks the visitor to sign in.
        expect(dialog.get_by_text("Log in or create a free account to read the full job")).to_be_visible()
        expect(dialog.get_by_role("button", name="Create a free account", exact=True)).to_be_visible()
        dialog.get_by_role("button", name="Close", exact=True).click()

        page.goto(origin + "/?country=JP")
        show_banner(slot, "Japan sponsor", 2)
        link = slot.get_by_role("link", name="Visit sponsor")
        expect(link).to_have_attribute("href", paid["Japan sponsor"]["url"])
        assert "sponsored" in link.get_attribute("rel").split()
        guest.route(paid["Japan sponsor"]["url"], lambda route: route.fulfill(content_type="text/html", body="Sponsor fixture"))
        with page.expect_popup() as popup:
            link.click()
        expect(popup.value.get_by_text("Sponsor fixture")).to_be_visible()
        popup.value.close()
        page.get_by_role("button", name="Publisher opening", exact=True).click()
        expect(dialog.get_by_role("link", name="Apply on original site")).to_have_attribute("href", publisher_url)
        expect(dialog.get_by_role("button", name="Create a free account to apply")).to_have_count(0)
        dialog.get_by_role("button", name="Close", exact=True).click()

        for title in ("Japan sponsor", "Spotlight opening"):
            result = api.post("/api/placements/" + paid[title]["id"] + "/close", headers=employer)
            assert result.status_code == 200 and result.json["status"] == "closed"
        assert banners({}) == {"Worldwide sponsor"}
        # An employer whose placement ended can start a new draft from it in one step.
        desk.get_by_role("button", name="Refresh").click()
        ended = desk.locator("#my-placements li").filter(has_text="Spotlight opening")
        expect(ended.get_by_text("Applications stay here for 12 months after the listing ends.")).to_be_visible()
        ended.get_by_role("button", name="Post again").click()
        editor = desk.locator("#placement-editor")
        expect(editor.get_by_label("Job title")).to_have_value("Spotlight opening")
        # Employers find their country alphabetically by its shown name, not by its code.
        places = editor.locator("select[name=country] option").all_inner_texts()[1:]
        assert places.index("United States") == places.index("United Kingdom") + 1, places
        assert places.index("British Virgin Islands") < places.index("Brunei"), places
        editor.get_by_role("button", name="Save draft").click()
        expect(desk.get_by_text("Draft saved to My placements.")).to_be_visible()
        again = [o for o in api.get("/api/placements", headers=employer).json if o["title"] == "Spotlight opening"]
        assert sorted(o["status"] for o in again) == ["closed", "draft"]
        assert again[0]["plan"] == again[1]["plan"] == "spotlight"
        page.reload()
        expect(slot.get_by_role("heading")).to_have_text("Worldwide sponsor")
        page.goto(origin + "/?country=CA")
        expect(cards.locator(".job-title")).to_have_text(["Featured opening", "Standard opening"])
        expect(slot.get_by_role("heading")).to_have_text("Worldwide sponsor")

        # Move the browser to the end of the saved seven-day term. Its existing
        # inventory must expire even if the next banner request has yet to return.
        orders = api.get("/api/placements", headers=employer).json
        end = next(order["ends_at"] for order in orders if order["id"] == paid["Worldwide sponsor"]["id"])
        page.clock.install(time=datetime.fromtimestamp(end - 60, timezone.utc))
        page.reload()
        expect(slot.get_by_role("heading")).to_have_text("Worldwide sponsor")
        page.route("**/api/banners?*", lambda route: route.abort())
        page.clock.fast_forward(61_000)
        expect(slot.locator(".banner-label")).to_have_text("From CodeDiggs")
        with patch("routes.marketplace.time") as clock:
            clock.time.return_value = end - 1
            assert banners({}) == {"Worldwide sponsor"}
            clock.time.return_value = end
            assert banners({}) == set()
    finally:
        owner.close()
        guest.close()


if __name__ == "__main__":
    run_browser_case(exercise)
    print("Passed paid ranking, Spotlight detail, sponsor targeting, closure and expiry, Japan drafts and publisher Apply.")
    run_browser_case(partial(exercise, via_webhook=True))
    print("Passed production-mode delivery for all four offers from signed simulated payments, including webhook retries without employer return.")
