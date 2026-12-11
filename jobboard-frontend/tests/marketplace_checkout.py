"""Exercise the signed-in employer's payment controls with an isolated provider."""
from unittest.mock import patch

from playwright.sync_api import expect

from marketplace_consent import login, register, run_browser_case
from agreed_client import agreed_client
from extensions import db
from utils import placement_billing


def follow(page, button, endpoint, method, destination):
    with page.expect_response(lambda r: r.url == endpoint and r.request.method == method) as response:
        page.get_by_role("button", name=button, exact=True).click()
    assert response.value.status == 200
    expect(page).to_have_url(destination)
    expect(page.get_by_text("Provider fixture", exact=True)).to_be_visible()


def exercise_mode_change(browser, origin, app):
    api = agreed_client(app)
    _, owner, password = register(api, "employer", "mode-switch")
    draft = api.post("/api/placements", headers=owner, json={
        "plan": "standard", "title": "Private mode check", "company": "Fixture employer",
        "description": "Synthetic listing.", "country": "US", "region": "New Jersey",
    })
    assert draft.status_code == 201
    order = draft.json["id"]
    endpoint = origin + "/api/placements/" + order + "/checkout"
    checkout = "https://checkout.stripe.com/c/pay/mode-fixture"
    app.config.update(STRIPE_SECRET_KEY="sk_live_fixture", STRIPE_WEBHOOK_SECRET="whsec_fixture",
                      STRIPE_BILLING_PORTAL_CONFIGURATION="bpc_fixture", PUBLIC_APP_URL="https://board.example")
    context = browser.new_context(locale="en-US")
    try:
        context.route(checkout, lambda route: route.fulfill(content_type="text/html", body="Provider fixture"))
        page = context.new_page()
        login(page, origin, "/?view=employer", "mode-switch@example.invalid", password)
        button = page.get_by_role("button", name="Open checkout", exact=True)
        sandbox = page.get_by_text("Stripe test mode is active.", exact=False)
        live = page.get_by_text("Checkout is now live.", exact=False)
        title = page.get_by_role("textbox", name="Job title")
        title.fill("Unfinished employer edit")
        with patch("utils.placement_billing.stripe_client") as provider:
            for reviewed, current, notice in (("live", "test", sandbox), ("test", "live", live)):
                app.config["STRIPE_SECRET_KEY"] = f"sk_{current}_fixture"
                if current == "live":
                    page.route(origin + "/api/plans", lambda route: route.fulfill(status=503), times=1)
                with page.expect_response(lambda r: r.url == endpoint and r.request.method == "POST") as reply:
                    button.click()
                assert reply.value.request.post_data_json == {"checkout_mode": reviewed}
                assert reply.value.status == 409 and reply.value.json()["code"] == "checkout_mode_changed"
                if current == "live":
                    retry = page.get_by_role("button", name="Retry pricing")
                    expect(retry).to_be_visible()
                    expect(button).to_be_disabled()
                    expect(sandbox).to_have_count(0)
                    expect(live).to_have_count(0)
                    expect(title).to_have_value("Unfinished employer edit")
                    retry.click()
                expect(notice).to_be_visible()
                expect(title).to_have_value("Unfinished employer edit")
                expect(page.get_by_role("button", name="Edit draft")).to_be_enabled()
                assert api.get("/api/placements", headers=owner).json[0]["status"] == "draft"
            provider.assert_not_called()
            expect(sandbox).to_have_count(0)
            stripe = provider.return_value.v1
            stripe.customers.create.return_value.id = "cus_live_fixture"
            stripe.checkout.sessions.create.return_value.to_dict.return_value = {
                "id": "cs_live_fixture", "livemode": True, "mode": "payment", "status": "open", "url": checkout,
                "client_reference_id": order, "metadata": {"placement": order, "attempt": "1"},
            }
            follow(page, "Open checkout", endpoint, "POST", checkout)
            stripe.checkout.sessions.create.assert_called_once()
            saved = api.get("/api/placements", headers=owner).json[0]
            assert saved["status"] == "pending" and saved["job_id"] is None and not saved["has_payment_document"]
    finally:
        context.close()


def exercise(browser, origin, app):
    api = agreed_client(app)
    _, headers, password = register(api, "employer", "dashboard-purchaser")
    draft = api.post("/api/placements", headers=headers, json={
        "plan": "standard", "title": "Private Standard fixture", "company": "Fixture employer",
        "description": "Synthetic direct listing.", "country": "US", "region": "New Jersey",
    })
    assert draft.status_code == 201
    order = draft.json["id"]
    desk = origin + "/?view=employer"
    path = origin + "/api/placements/" + order
    checkout = "https://checkout.stripe.com/c/pay/fixture"
    invoice = "https://invoice.stripe.com/i/fixture"
    portal = "https://billing.stripe.com/p/session/fixture"
    session = dict(id="cs_test_fixture", mode="payment", livemode=False, status="open",
                   url=checkout, client_reference_id=order, metadata={"placement": order, "attempt": "1"})
    context = browser.new_context(locale="en-US")
    try:
        # All provider traffic is intercepted. The board and its authenticated endpoints run normally.
        for destination in (checkout, invoice, portal):
            context.route(destination, lambda route: route.fulfill(content_type="text/html", body="Provider fixture"))
        page = context.new_page()
        app.config.update(STRIPE_SECRET_KEY=None, STRIPE_WEBHOOK_SECRET="whsec_fixture",
                          STRIPE_BILLING_PORTAL_CONFIGURATION="bpc_fixture", PUBLIC_APP_URL="https://board.example")
        login(page, origin, "/?view=employer", "dashboard-purchaser@example.invalid", password)
        checkout_button = page.get_by_role("button", name="Open checkout", exact=True)
        expect(checkout_button).to_be_disabled()
        expect(page.get_by_role("button", name="Edit draft")).to_be_enabled()
        expect(page.get_by_role("button", name="Billing history")).to_have_count(0)
        app.config.update(STRIPE_SECRET_KEY="sk_test_fixture")
        page.reload()
        expect(page.get_by_text("Stripe test mode is active.", exact=False)).to_be_visible()
        expect(checkout_button).to_be_enabled()
        with patch("utils.placement_billing.stripe.StripeClient") as provider:
            stripe = provider.return_value.v1
            stripe.customers.create.return_value.id = "cus_ui_fixture"
            stripe.checkout.sessions.create.return_value.to_dict.return_value = session
            stripe.checkout.sessions.retrieve.return_value.to_dict.return_value = session
            for _ in range(2):
                follow(page, "Open checkout", path + "/checkout", "POST", checkout)
                page.goto(desk)
            stripe.checkout.sessions.create.assert_called_once()
            expect(page.get_by_role("button", name="Invoice or receipt")).to_have_count(0)

            paid = {**session, "status": "complete", "payment_status": "paid", "currency": "usd",
                    "amount_total": 2900, "payment_intent": "pi_ui_fixture"}
            with app.app_context():
                placement_billing.fulfill(paid)
                db.session.commit()
            page.get_by_role("button", name="Refresh", exact=True).click()
            expect(page.get_by_text("Test payment", exact=True)).to_be_visible()
            expect(checkout_button).to_have_count(0)
            stripe.checkout.sessions.retrieve.return_value.to_dict.return_value = {
                **paid, "payment_intent": {"id": paid["payment_intent"]},
                "invoice": {"status": "paid", "hosted_invoice_url": invoice},
            }
            stripe.billing_portal.sessions.create.return_value.url = portal
            follow(page, "Invoice or receipt", path + "/payment-document", "GET", invoice)
            page.goto(desk)
            follow(page, "Billing history", origin + "/api/billing/portal", "POST", portal)
            with app.app_context():
                placement_billing.reverse(paid["payment_intent"])
                db.session.commit()
            page.goto(desk)
            expect(page.get_by_text("reversed", exact=True)).to_be_visible()
            expect(checkout_button).to_have_count(0)
            expect(page.get_by_role("button", name="Invoice or receipt")).to_be_enabled()
    finally:
        context.close()


if __name__ == "__main__":
    run_browser_case(exercise)
    run_browser_case(exercise_mode_change)
    print("Passed employer checkout readiness, retry, invoice, billing history and refund controls.")
    print("Passed stale live and test dashboards, draft preservation, and deliberate checkout after a mode change.")
