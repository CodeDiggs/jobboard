"""Stripe Billing portal and paid documents for authenticated employers."""
import click
import stripe
from flask import abort, current_app
from flask.cli import with_appcontext

from extensions import db
from models import EmployerBillingCustomer
from utils.placement_billing import checkout_ready, stripe_client, stripe_mode, stripe_url


def has_payment_document(order):
    mode = stripe_mode()
    return bool(mode and order.payment_intent and order.session_id
                and order.session_id.startswith(f"cs_{mode}_"))


def portal_session(owner_id):
    config = current_app.config["STRIPE_BILLING_PORTAL_CONFIGURATION"]
    if not config or not checkout_ready():
        abort(503, "Billing history is awaiting merchant setup.")
    customer = db.session.get(EmployerBillingCustomer, (owner_id, stripe_mode() == "live"))
    if not customer or not customer.customer_id:
        abort(409, "New purchases appear in billing history. Open the payment document on an earlier placement.")
    try:
        portal = stripe_client().v1.billing_portal.sessions.create({
            "customer": customer.customer_id, "configuration": config,
            "return_url": current_app.config["PUBLIC_APP_URL"].rstrip("/") + "/?view=employer",
        })
    except stripe.StripeError:
        abort(503, "Stripe billing history is temporarily unavailable.")
    url = stripe_url(portal.url, {"billing.stripe.com"})
    if not url:
        abort(503, "A verified Stripe billing page is unavailable.")
    return {"url": url}


def payment_document(order):
    if not order.session_id or not order.payment_intent:
        abort(404, "This placement has no completed payment.")
    if not stripe_mode():
        abort(503, "Billing is awaiting merchant setup.")
    if not has_payment_document(order):
        abort(404, "This payment belongs to a different Stripe environment.")
    try:
        session = stripe_client(read_only=True).v1.checkout.sessions.retrieve(order.session_id, {
            "expand": ["invoice", "payment_intent.latest_charge"],
        }).to_dict()
    except stripe.StripeError:
        abort(503, "The payment document could not be retrieved from Stripe.")
    intent = session.get("payment_intent") or {}
    if (session.get("id") != order.session_id or session.get("client_reference_id") != order.id
            or session.get("livemode") is not (stripe_mode() == "live")
            or not isinstance(intent, dict) or intent.get("id") != order.payment_intent):
        abort(404, "Payment document unavailable.")
    invoice = session.get("invoice")
    if isinstance(invoice, dict) and invoice.get("status") == "paid":
        url = stripe_url(invoice.get("hosted_invoice_url"), {"invoice.stripe.com"})
        if url:
            return {"url": url}
    charge = intent.get("latest_charge")
    url = stripe_url(charge.get("receipt_url"), {"pay.stripe.com"}) if isinstance(charge, dict) else None
    if url:
        return {"url": url}
    abort(409, "Stripe is preparing the payment document. Try again shortly.")


@click.command("setup-billing-portal")
@with_appcontext
def setup_billing_portal():
    """Find or create this board's invoice-history-only Stripe portal configuration."""
    if not stripe_mode():
        raise click.ClickException("Configure STRIPE_SECRET_KEY first.")
    configs = stripe_client().v1.billing_portal.configurations
    tag = "codediggs_jobboard_invoice_history_v1"
    try:
        existing = next((c for c in configs.list({"active": True}).auto_paging_iter()
                         if c.metadata.to_dict().get("integration") == tag), None)
        if not existing:
            existing = configs.create({
                "name": "CodeDiggs Job Board billing history",
                "business_profile": {"headline": "CodeDiggs Job Board billing history"},
                "features": {"invoice_history": {"enabled": True},
                             "customer_update": {"enabled": False}, "payment_method_update": {"enabled": False},
                             "subscription_cancel": {"enabled": False}, "subscription_update": {"enabled": False}},
                "metadata": {"integration": tag},
            }, options={"idempotency_key": tag})
    except stripe.StripeError as exc:
        reference = f" Stripe request {exc.request_id}." if exc.request_id else ""
        raise click.ClickException("Stripe could not configure the billing portal. Check API connectivity and key permissions." + reference)
    click.echo(f"{stripe_mode()} STRIPE_BILLING_PORTAL_CONFIGURATION={existing.id}")
