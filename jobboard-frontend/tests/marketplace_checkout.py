"""Exercise the signed-in employer's payment controls with an isolated provider."""
import json
import re
from pathlib import Path
from unittest.mock import patch

from playwright.sync_api import expect

from marketplace_consent import login, register, run_browser_case
from agreed_client import agreed_client
from extensions import db
from test_marketplace import open_checkout_session, signed_test_event
from utils import placement_billing


# The checkout button shows the price, for example "Pay USD 29".
PAY = re.compile(r"^Pay USD")


def follow(page, button, endpoint, method, destination):
    with page.expect_response(lambda r: r.url == endpoint and r.request.method == method) as response:
        page.get_by_role("button", name=button, exact=isinstance(button, str)).click()
    assert response.value.status == 200
    expect(page).to_have_url(destination)
    expect(page.get_by_text("Provider fixture", exact=True)).to_be_visible()


def employer_draft(app, name):
    api = agreed_client(app)
    _, owner, password = register(api, "employer", name)
    draft = api.post("/api/placements", headers=owner, json={
        "plan": "standard", "title": "Private mode check", "company": "Fixture employer",
        "description": "Synthetic listing.", "country": "US", "region": "New Jersey",
    })
    assert draft.status_code == 201
    app.config.update(STRIPE_SECRET_KEY="sk_live_fixture", STRIPE_WEBHOOK_SECRET="whsec_fixture",
                      STRIPE_BILLING_PORTAL_CONFIGURATION="bpc_fixture", PUBLIC_APP_URL="https://board.example")
    return api, owner, password, draft.json["id"]


def exercise_release_recovery(browser, origin, app):
    api, owner, password, order = employer_draft(app, "release")
    context = browser.new_context(locale="en-US")
    try:
        page = context.new_page()
        login(page, origin, "/?view=employer", "release@example.invalid", password)
        button = page.get_by_role("button", name=PAY)
        expect(button).to_be_enabled()
        page.clock.install()
        writes = []
        page.on("request", lambda r: writes.append((r.method, r.url)) if r.method != "GET" else None)
        profile, plans, orders = (origin + "/api/" + p for p in ("profile", "plans", "placements"))
        checkout = orders + "/" + order + "/checkout"
        with patch("utils.placement_billing.stripe_client") as provider:
            # The guest and restored employer each mount their own pricing panel.
            page.route(profile, lambda r: r.fulfill(status=502, content_type="text/html", body="Gateway"), times=1)
            page.route(plans, lambda r: r.fulfill(status=503))
            page.route(orders, lambda r: r.fulfill(status=504), times=1)
            with page.expect_request_finished(lambda r: r.url == profile):
                page.goto(origin + "/?view=employer&checkout=return")
            expect(page.get_by_role("button", name="Retry pricing")).to_be_visible()
            expect(page.get_by_role("button", name="Log out")).to_have_count(0)
            page.clock.fast_forward(5100)
            expect(page.get_by_role("button", name="Log out")).to_be_visible()
            expect(page.get_by_role("button", name="Retry pricing")).to_be_visible()
            expect(button).to_have_count(0)
            page.unroute(plans)
            page.clock.fast_forward(5100)
            expect(page.get_by_text("Placements could not be loaded.")).to_be_visible()
            page.clock.fast_forward(5100)
            expect(button).to_be_enabled()
            assert writes == []

            # Even a gateway response to an explicit purchase must never replay that POST.
            reads = []

            def unavailable(route):
                reads.append(route.request.method)
                route.fulfill(status=503)

            page.route(orders, unavailable)
            page.route(checkout, lambda r: r.fulfill(status=502))
            button.click()
            expect(page.get_by_text("The service could not complete this request.")).to_be_visible()
            expect(page.get_by_text("Placements could not be loaded.")).to_be_visible()
            # Let each routed response finish before advancing past the next timer.
            # Seven retries cover the measured 40-50 s Render replacement (#177) with margin.
            for _ in range(7):
                with page.expect_request_finished(lambda r: r.url == orders, timeout=3000):
                    page.clock.fast_forward(15100)
            page.clock.fast_forward(60000)
            assert reads == ["GET"] * 8, reads
            page.unroute(orders, unavailable)
            page.get_by_role("button", name="Refresh", exact=True).click()
            expect(button).to_be_enabled()
            assert writes == [("POST", checkout)]
            provider.assert_not_called()
            assert api.get("/api/placements", headers=owner).json[0]["status"] == "draft"
    finally:
        context.close()


def exercise_delayed_confirmation(browser, origin, app):
    api, owner, password, order = employer_draft(app, "delayed")
    other = api.post("/api/placements", headers=owner, json={
        "plan": "standard", "title": "Other pending order", "company": "Fixture employer",
        "description": "Second listing.", "country": "US", "region": "New Jersey",
    })
    assert other.status_code == 201
    other = other.json["id"]
    orders = origin + "/api/placements"
    receiver = app.test_client(use_cookies=False)
    processing = "Stripe is processing your payment. Your placement will update when it settles."
    with browser.new_context(locale="en-US", viewport={"width": 390, "height": 844}) as context, \
            patch("utils.placement_billing.stripe_client") as provider:
        stripe = provider.return_value.v1
        stripe.customers.create.return_value.id = "cus_delayed"
        sessions = stripe.checkout.sessions
        pending = {}
        for key in (order, other):
            session = open_checkout_session(key, app.config["PLACEMENT_PRICES"]["standard"], "cs_live_" + key, live=True)
            sessions.create.return_value.to_dict.return_value = session
            path = f"/api/placements/{key}/checkout"
            assert api.post(path, headers=owner, json={"checkout_mode": "live"}).status_code == 200
            pending[key] = {**session, "status": "complete", "payment_status": "unpaid",
                            "amount_total": app.config["PLACEMENT_PRICES"]["standard"], "currency": "usd"}
        page = context.new_page()
        login(page, origin, "/?view=employer", "delayed@example.invalid", password)
        page.clock.install()
        writes = []
        page.on("request", lambda r: writes.append((r.method, r.url)) if r.method != "GET" else None)
        page.goto(origin + "/?view=employer&checkout=return")
        panel = page.locator("#my-placements")
        first = panel.locator("li").filter(has_text="Private mode check")
        second = panel.locator("li").filter(has_text="Other pending order")
        notice = panel.get_by_text(processing, exact=True)
        expect(first.locator(".order-status")).to_have_text("pending")
        expect(second.locator(".order-status")).to_have_text("pending")

        def resume(row, key):
            sessions.retrieve.return_value.to_dict.return_value = pending[key]
            row.get_by_role("button", name=PAY).click()
            expect(row.get_by_text(processing, exact=True)).to_be_visible()
            expect(notice).to_have_count(1)
            expect(row.locator(".order-status")).to_have_text("pending")
            expect(row.get_by_role("button", name="Invoice or receipt")).to_have_count(0)

        def deliver(kind, obj):
            event = signed_test_event("checkout.session." + kind, obj)
            for _ in range(2):
                assert receiver.post("/api/billing/webhook", **event).status_code == 200

        resume(first, order)
        paid = {**pending[order], "payment_status": "paid", "currency": "usd",
                "amount_total": 2900, "payment_intent": "pi_delayed"}
        deliver("async_payment_succeeded", paid)
        with page.expect_response(lambda r: r.url == orders and r.request.method == "GET"):
            page.clock.fast_forward(4500)
        expect(first.locator(".order-status")).to_have_text("active")
        expect(first.get_by_role("button", name="Invoice or receipt")).to_be_enabled()
        expect(second.locator(".order-status")).to_have_text("pending")
        expect(notice).to_have_count(0)
        confirmed = panel.get_by_text("Payment confirmed. Your listing is live on the board.", exact=True)
        refund = first.get_by_text("You can ask for a refund within 24 hours of purchase by emailing support@ijoboard.com. "
                                   "A refunded placement ends.", exact=True)
        expect(confirmed).to_have_count(0)  # Another order is still pending.
        expect(refund).to_be_visible()

        resume(second, other)
        deliver("async_payment_failed", pending[other])
        panel.get_by_role("button", name="Refresh", exact=True).click()
        expect(second.locator(".order-status")).to_have_text("draft")
        expect(second.get_by_role("button", name="Edit draft")).to_be_enabled()
        expect(notice).to_have_count(0)
        # With nothing pending, the employer back from checkout is told the paid listing is live.
        expect(confirmed).to_be_visible()
        expect(second.get_by_text("You can ask for a refund", exact=False)).to_have_count(0)
        # A different tab can start a fresh checkout on the same draft.
        sessions.create.return_value.to_dict.return_value = {
            **pending[other], "id": "cs_live_new_attempt", "status": "open",
            "metadata": {"placement": other, "attempt": "2"},
        }
        assert api.post(f"/api/placements/{other}/checkout", headers=owner,
                        json={"checkout_mode": "live"}).status_code == 200
        panel.get_by_role("button", name="Refresh", exact=True).click()
        expect(second.locator(".order-status")).to_have_text("pending")
        expect(notice).to_have_count(0)
        page.clock.fast_forward(30000)
        assert writes == [("POST", f"{orders}/{key}/checkout") for key in pending]
        assert sessions.create.call_count == 3 and sessions.retrieve.call_count == 2
        stripe.customers.create.assert_called_once()


def exercise_unseen_retry(browser, origin, app):
    """Another signed-in dashboard can reopen the order between two reads."""
    api, owner, password, key = employer_draft(app, "two-tabs")
    checkout = f"/api/placements/{key}/checkout"
    destination = "https://checkout.stripe.com/c/pay/fixture"
    session = open_checkout_session(key, app.config["PLACEMENT_PRICES"]["standard"], "cs_live_first",
                                    live=True, url=destination)
    processing = "Stripe is processing your payment. Your placement will update when it settles."
    with browser.new_context(locale="en-US", viewport={"width": 390, "height": 844}) as mobile, \
            browser.new_context(locale="en-US") as desktop, \
            patch("utils.placement_billing.stripe_client") as provider:
        stripe = provider.return_value.v1
        stripe.customers.create.return_value.id = "cus_two_tabs"
        sessions = stripe.checkout.sessions
        sessions.create.return_value.to_dict.return_value = session
        assert api.post(checkout, headers=owner, json={"checkout_mode": "live"}).status_code == 200
        page = mobile.new_page()
        login(page, origin, "/?view=employer", "two-tabs@example.invalid", password)
        panel = page.locator("#my-placements")
        notice = panel.get_by_text(processing, exact=True)
        refresh = panel.get_by_role("button", name="Refresh", exact=True)
        writes = []

        def observe(request):
            if request.method != "GET":
                writes.append((request.method, request.url))

        page.on("request", observe)
        waiting = {**session, "status": "complete", "payment_status": "unpaid",
                   "amount_total": app.config["PLACEMENT_PRICES"]["standard"], "currency": "usd"}
        sessions.retrieve.return_value.to_dict.return_value = waiting
        panel.get_by_role("button", name=PAY).click()
        expect(notice).to_be_visible()
        with page.expect_response(origin + "/api/placements"):
            refresh.click()
        expect(notice).to_be_visible()

        # This dashboard never sees the intervening draft. The next read is pending again.
        event = signed_test_event("checkout.session.async_payment_failed", waiting)
        assert app.test_client(use_cookies=False).post("/api/billing/webhook", **event).status_code == 200
        desktop.route(destination, lambda route: route.fulfill(content_type="text/html", body="Provider fixture"))
        retry = desktop.new_page()
        login(retry, origin, "/?view=employer", "two-tabs@example.invalid", password)
        expect(retry.locator("#my-placements .order-status")).to_have_text("draft")
        retry.on("request", observe)
        sessions.create.return_value.to_dict.return_value = {
            **session, "id": "cs_live_second", "metadata": {"placement": key, "attempt": "2"},
        }
        follow(retry, PAY, origin + checkout, "POST", destination)
        with page.expect_response(origin + "/api/placements") as current:
            refresh.click()
        assert current.value.json()[0]["status"] == "pending"
        expect(panel.locator(".order-status")).to_have_text("pending")
        expect(notice).to_have_count(0)
        expect(panel.get_by_role("button", name=PAY)).to_be_enabled()
        assert writes == [("POST", origin + checkout)] * 2
        assert sessions.create.call_count == 2 and sessions.retrieve.call_count == 1
        stripe.customers.create.assert_called_once()


def exercise_draft_review(browser, origin, app):
    api, owner, password, key = employer_draft(app, "draft-review")
    path = "/api/placements/" + key
    checkout = origin + path + "/checkout"
    destination = "https://checkout.stripe.com/c/pay/review"

    def change_elsewhere(title):
        current, = api.get("/api/placements", headers=owner).json
        result = api.put(path, headers=owner, json={**current, "title": title})
        assert result.status_code == 200
        return result.json

    with browser.new_context(locale="en-US", viewport={"width": 390, "height": 844}) as context, \
            patch("utils.placement_billing.stripe_client") as provider:
        context.route(destination, lambda route: route.fulfill(content_type="text/html", body="Provider fixture"))
        page = context.new_page()
        login(page, origin, "/?view=employer", "draft-review@example.invalid", password)
        panel = page.locator("#my-placements")
        editor = page.locator("#placement-editor")
        edit = panel.get_by_role("button", name="Edit draft")
        save = editor.get_by_role("button", name="Save changes")
        title = editor.get_by_label("Job title")
        button = panel.get_by_role("button", name=PAY)
        expect(button).to_be_enabled()
        writes = []
        page.on("request", lambda r: writes.append(r.method) if r.method != "GET" else None)

        change_elsewhere("New position")
        with page.expect_response(checkout) as first:
            button.click()
        assert first.value.status == 412
        expect(panel.get_by_role("alert")).to_contain_text("This placement has changed.")
        expect(panel.get_by_text("New position", exact=True)).to_be_visible()
        edit.click()
        expect(panel.get_by_role("alert")).to_have_count(0)
        expect(title).to_have_value("New position")
        title.fill("Unsaved local edit")
        expect(button).to_be_disabled()
        latest = change_elsewhere("Revised position")
        with page.expect_response(origin + path) as stale:
            save.click()
        assert stale.value.status == 412
        expect(editor.get_by_role("alert")).to_contain_text("This placement has changed.")
        alert = editor.get_by_role("alert")
        expect(alert).to_contain_text("Cancel edit")
        expect(alert).to_contain_text("My placements")
        language = page.locator("select.language-choice")
        language.select_option("vi")
        expect(alert).to_contain_text("Hủy chỉnh sửa")
        expect(alert).to_contain_text("Tin đăng của tôi")
        language.select_option("en")
        expect(title).to_have_value("Unsaved local edit")
        expect(button).to_be_disabled()
        expect(panel.get_by_text("Revised position", exact=True)).to_be_visible()
        edit.click()
        expect(title).to_have_value("Unsaved local edit")
        expect(button).to_be_disabled()
        with page.expect_response(origin + path) as still_stale:
            save.click()
        assert still_stale.value.status == 412
        expect(panel.get_by_text("Revised position", exact=True)).to_be_visible()
        assert api.get("/api/placements", headers=owner).json == [latest]
        provider.assert_not_called()

        editor.get_by_role("button", name="Cancel edit").click()
        edit.click()
        expect(title).to_have_value("Revised position")
        title.fill("Reviewed position")
        with page.expect_response(origin + path) as accepted:
            save.click()
        assert accepted.value.status == 200
        expect(panel.get_by_text("Reviewed position", exact=True)).to_be_visible()
        expect(button).to_be_enabled()
        stripe = provider.return_value.v1
        stripe.customers.create.return_value.id = "cus_reviewed"
        stripe.checkout.sessions.create.return_value.to_dict.return_value = open_checkout_session(
            key, app.config["PLACEMENT_PRICES"]["standard"], "cs_live_reviewed", live=True, url=destination)
        follow(page, PAY, checkout, "POST", destination)
        assert writes == ["POST", "PUT", "PUT", "PUT", "POST"]
        saved, = api.get("/api/placements", headers=owner).json
        assert (saved["title"], saved["status"]) == ("Reviewed position", "pending")
        stripe.customers.create.assert_called_once()
        stripe.checkout.sessions.create.assert_called_once()


def exercise_mode_change(browser, origin, app):
    api, owner, password, order = employer_draft(app, "mode-switch")
    endpoint = origin + "/api/placements/" + order + "/checkout"
    checkout = "https://checkout.stripe.com/c/pay/mode-fixture"
    context = browser.new_context(locale="en-US")
    try:
        context.route(checkout, lambda route: route.fulfill(content_type="text/html", body="Provider fixture"))
        page = context.new_page()
        login(page, origin, "/?view=employer", "mode-switch@example.invalid", password)
        button = page.get_by_role("button", name=PAY)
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
            stripe.checkout.sessions.create.return_value.to_dict.return_value = open_checkout_session(
                order, app.config["PLACEMENT_PRICES"]["standard"], "cs_live_fixture", live=True, url=checkout)
            follow(page, PAY, endpoint, "POST", checkout)
            stripe.checkout.sessions.create.assert_called_once()
            saved = api.get("/api/placements", headers=owner).json[0]
            assert saved["status"] == "pending" and saved["job_id"] is None and not saved["has_payment_document"]
    finally:
        context.close()


def check_cancel_return(page, desk):
    # The shared cancellation URL can be revisited after an order has changed.
    # It identifies neither a placement nor a checkout attempt.
    key = "You left checkout. Check your placement status below."
    root = Path(__file__).resolve().parents[1] / "src" / "i18n"
    languages = json.loads((root / "languages.json").read_text(encoding="utf-8"))
    panel = page.locator("#my-placements")
    picker = page.locator("select.language-choice")
    page.goto(desk + "&checkout=cancel")
    expect(panel.locator(".order-status")).to_have_text("reversed")
    for lang in languages:
        messages = {} if lang == "en" else json.loads(
            (root / "messages" / f"{lang}.json").read_text(encoding="utf-8"))
        picker.select_option(lang)
        notice = key if lang == "en" else messages[key]
        status = "reversed" if lang == "en" else messages["reversed"]
        label = "Pay {amount}" if lang == "en" else messages["Pay {amount}"]
        button = re.compile("^" + re.escape(label).replace(re.escape("{amount}"), ".+") + "$")
        expect(panel.locator(".order-status")).to_have_text(status)
        expect(panel.get_by_text(notice, exact=True)).to_be_visible()
        expect(panel.get_by_role("button", name=button)).to_have_count(0)
    picker.select_option("en")
    page.goto(desk)
    expect(panel.locator(".order-status")).to_have_text("reversed")
    expect(panel.get_by_text(key, exact=True)).to_have_count(0)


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
    session = open_checkout_session(order, draft.json["amount"], "cs_test_fixture", url=checkout)
    context = browser.new_context(locale="en-US")
    try:
        # All provider traffic is intercepted. The board and its authenticated endpoints run normally.
        for destination in (checkout, invoice, portal):
            context.route(destination, lambda route: route.fulfill(content_type="text/html", body="Provider fixture"))
        page = context.new_page()
        app.config.update(STRIPE_SECRET_KEY=None, STRIPE_WEBHOOK_SECRET="whsec_fixture",
                          STRIPE_BILLING_PORTAL_CONFIGURATION="bpc_fixture", PUBLIC_APP_URL="https://board.example")
        login(page, origin, "/?view=employer", "dashboard-purchaser@example.invalid", password)
        checkout_button = page.get_by_role("button", name=PAY)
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
            follow(page, PAY, path + "/checkout", "POST", checkout)
            page.goto(desk)
            # The saved session ID matches, but the provider's total has changed.
            stripe.checkout.sessions.retrieve.return_value.to_dict.return_value = {**session, "amount_total": 5900}
            with page.expect_response(path + "/checkout") as mismatch:
                checkout_button.click()
            assert mismatch.value.status == 409 and "url" not in mismatch.value.json()
            expect(page).to_have_url(desk)
            expect(page.get_by_text("A hosted checkout could not be opened.", exact=True)).to_be_visible()
            stripe.checkout.sessions.retrieve.assert_called_once_with(session["id"])
            stripe.checkout.sessions.retrieve.return_value.to_dict.return_value = session
            follow(page, PAY, path + "/checkout", "POST", checkout)
            page.goto(desk)
            stripe.checkout.sessions.create.assert_called_once()
            assert stripe.checkout.sessions.retrieve.call_count == 2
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
            # The badge alone doesn't say a refund or dispute ended the listing; the employer is told.
            expect(page.get_by_text("The payment for this placement was refunded or reversed, so it has ended.", exact=False)).to_be_visible()
            expect(checkout_button).to_have_count(0)
            expect(page.get_by_role("button", name="Invoice or receipt")).to_be_enabled()
            check_cancel_return(page, desk)
            stripe.checkout.sessions.create.assert_called_once()
    finally:
        context.close()


def exercise_applicant_reads_during_replacement(browser, origin, app):
    """An applicant's résumé and applications recover by themselves; nothing is written."""
    api = agreed_client(app)
    _, _, password = register(api, "seeker", "applicant-replacement")
    context = browser.new_context(locale="en-US")
    try:
        page = context.new_page()
        login(page, origin, "/", "applicant-replacement@example.invalid", password)
        page.clock.install()
        writes = []
        page.on("request", lambda r: writes.append((r.method, r.url)) if r.method != "GET" else None)
        resume, applications = origin + "/api/me/resume", origin + "/api/me/applications"
        gateway = {"resume": 0, "applications": 0}

        def replacing(name):
            def answer(route):
                gateway[name] += 1
                route.fulfill(status=502, content_type="text/html", body="Gateway")
            return answer

        page.route(resume, replacing("resume"))
        page.route(applications, replacing("applications"))
        page.goto(origin + "/?view=account")
        expect(page.get_by_role("button", name="Retry applications")).to_be_visible()
        # Stay unavailable for 45 s, as in the measured cutovers, then recover.
        for _ in range(4):
            page.clock.fast_forward(15100)
        page.unroute(resume)
        page.unroute(applications)
        page.clock.fast_forward(15100)
        expect(page.get_by_text("Direct applications appear here after you submit them.")).to_be_visible()
        assert gateway["resume"] >= 3 and gateway["applications"] >= 3, gateway
        assert writes == [], writes
    finally:
        context.close()


if __name__ == "__main__":
    run_browser_case(exercise)
    run_browser_case(exercise_mode_change)
    run_browser_case(exercise_release_recovery)
    run_browser_case(exercise_delayed_confirmation)
    run_browser_case(exercise_unseen_retry)
    run_browser_case(exercise_draft_review)
    run_browser_case(exercise_applicant_reads_during_replacement)
    print("Passed employer checkout readiness, total mismatch, retry, invoice, billing history and refund controls.")
    print("Passed stale live and test dashboards, draft preservation, and deliberate checkout after a mode change.")
    print("Passed recovery of employer reads during replacement without replaying checkout.")
    print("Passed delayed confirmation, failed payment and a fresh retry with two pending orders.")
    print("Passed a fresh checkout in a second session between reads of the same pending order.")
    print("Passed stale save and checkout rejection, unsaved text preservation and deliberate checkout after review.")
    print("Passed applicant résumé and application reads recovering after a 45-second replacement with no writes.")
