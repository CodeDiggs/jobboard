"""Verify version-specific résumé consent and employer access against an isolated board."""
import io
import os
import secrets
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from unittest.mock import patch
from uuid import uuid4

from cryptography.fernet import Fernet
from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "backend/tests")]
from agreed_client import agreed_client, signup
from extensions import db
from models import Job, Placement
from render_app import create_web_app
from test_marketplace import pdf


def register(client, role, name):
    email = name + "@example.invalid"
    password = secrets.token_urlsafe(24)
    result = client.post("/api/register", json=signup(client, role=role, email=email, password=password))
    assert result.status_code == 201
    return result.json["user"]["id"], {"Authorization": "Bearer " + result.json["access_token"]}, password


def listing(app, owner, title):
    # Only the paid listing is seeded. Every document and application goes through the normal API.
    with app.app_context():
        now = int(time.time())
        job = Job(title=title, country="Canada", region="Ontario", description="Synthetic direct vacancy.")
        order = Placement(id=str(uuid4()), owner_id=owner, plan="standard", amount=2900, days=30,
                          title=title, company=title + " employer", country="CA", region=job.region,
                          description=job.description, status="active", created_at=now, starts_at=now,
                          ends_at=now + 30 * 86400, job=job)
        db.session.add(order)
        db.session.commit()
        return "/api/placements/" + order.id + "/applications", order.job_id


def upload(client, headers, pages):
    name = f"fixture-{pages}.pdf"
    result = client.put("/api/me/resume", headers=headers, data={"resume": (io.BytesIO(pdf(pages)), name)})
    assert result.status_code == 200
    return result.json["resume"]["version"]


def login(page, origin, path, email, password):
    # Guests browse without the entry gate. The Terms of Use are accepted at signup.
    page.goto(origin + path)
    page.locator("header").get_by_role("button", name="Log in", exact=True).click()
    dialog = page.get_by_role("dialog")
    dialog.get_by_label("Email", exact=True).fill(email)
    dialog.get_by_label("Password", exact=True).fill(password)
    dialog.get_by_role("button", name="Log in", exact=True).click()
    expect(page.get_by_role("button", name="Log out", exact=True)).to_be_visible()


def change_pdf(page, filename, pages):
    page.locator('input[name="resume"]').set_input_files({
        "name": filename, "mimeType": "application/pdf", "buffer": pdf(pages)})
    with page.expect_response(lambda r: r.url.endswith("/api/me/resume") and r.request.method == "PUT") as saved:
        page.get_by_role("button", name="Save résumé").click()
    assert saved.value.status == 200
    expect(page.get_by_text(filename, exact=True)).to_be_visible()


def review_across_sessions(page, profile, client, seeker, employer, roster):
    dialog = page.get_by_role("dialog")
    sharing = dialog.get_by_role("checkbox")
    submit = dialog.get_by_role("button", name="Submit application")
    download = dialog.get_by_role("button", name="Download", exact=True)
    sharing.check()
    change_pdf(profile, "second-session.pdf", 3)
    downloads = []
    page.on("download", lambda item: downloads.append(item))
    with page.expect_response(lambda r: r.url.endswith("/api/me/resume/download")) as outdated:
        download.click()
    assert outdated.value.status == 412 and outdated.value.json()["code"] == "resume_changed"
    expect(dialog.get_by_text("second-session.pdf", exact=True)).to_be_visible()
    expect(dialog.get_by_text("Your résumé changed. Review the current file.", exact=True)).to_be_visible()
    expect(sharing).not_to_be_checked()
    expect(submit).to_be_disabled()
    assert not downloads and client.get(roster, headers=employer).json == []
    with page.expect_download() as current:
        download.click()
    assert current.value.suggested_filename == "second-session.pdf"
    assert current.value.path().read_bytes() == client.get("/api/me/resume/download", headers=seeker).data

    # A replacement can retain the same filename. The form must still discard the earlier consent.
    sharing.check()
    change_pdf(profile, "second-session.pdf", 4)
    with page.expect_response(lambda r: r.url.endswith("/applications") and r.request.method == "POST") as changed:
        submit.click()
    assert changed.value.status == 409 and changed.value.json()["code"] == "resume_changed"
    expect(sharing).not_to_be_checked()
    expect(submit).to_be_disabled()
    expect(sharing).to_be_enabled()
    assert client.get(roster, headers=employer).json == []

    sharing.check()
    profile.once("dialog", lambda confirmation: confirmation.accept())
    profile.get_by_role("button", name="Delete", exact=True).click()
    expect(profile.get_by_text("You haven’t uploaded a résumé yet.")).to_be_visible()
    with page.expect_response(lambda r: r.url.endswith("/applications") and r.request.method == "POST") as missing:
        submit.click()
    assert missing.value.status == 409 and missing.value.json()["code"] == "resume_changed"
    expect(dialog.get_by_label("Choose PDF")).to_be_visible()
    expect(sharing).not_to_be_checked()
    expect(sharing).to_be_disabled()
    expect(submit).to_be_disabled()
    expect(dialog.get_by_label("Your name")).to_have_value("Applicant A")
    assert client.get(roster, headers=employer).json == []


def exercise(browser, origin, app):
    client = agreed_client(app)
    owner_a, employer_a, employer_password = register(client, "employer", "employer-a")
    owner_b, employer_b, _ = register(client, "employer", "employer-b")
    _, seeker_a, password = register(client, "seeker", "applicant-a")
    _, seeker_b, _ = register(client, "seeker", "applicant-b")
    roster_a, job_a = listing(app, owner_a, "Fixture listing A")
    roster_b, job_b = listing(app, owner_b, "Fixture listing B")

    upload(client, seeker_a, 1)
    profile = "/api/me/resume/download"
    first = client.get(profile, headers=seeker_a).data
    assert first.startswith(b"%PDF-")
    assert client.get(profile, headers=employer_a).status_code == 403
    assert client.get(profile, headers=employer_b).status_code == 403
    assert client.get(roster_a, headers=employer_a).json == []

    control = client.post(f"/api/jobs/{job_b}/applications", headers=seeker_b, json={
        "name": "Applicant B", "consent": True, "resume_version": upload(client, seeker_b, 1)})
    assert control.status_code == 201
    copy_b = roster_b + "/" + control.json["id"] + "/resume"
    control_pdf = client.get(profile, headers=seeker_b).data
    assert client.get(copy_b, headers=employer_b).data == control_pdf
    assert client.get(copy_b, headers=employer_a).status_code == 404

    context = browser.new_context(locale="en-US")
    profile_context = browser.new_context(locale="en-US")
    employer_context = browser.new_context(locale="en-US")
    try:
        desk = employer_context.new_page()
        login(desk, origin, "/?view=employer", "employer-a@example.invalid", employer_password)
        desk.get_by_role("button", name="Applicants (0)", exact=True).click()
        expect(desk.get_by_text("No applications yet.")).to_be_visible()
        # A paying employer can correct the live listing without buying again.
        desk.get_by_role("button", name="Edit listing").click()
        desk.get_by_label("Region or city").last.fill("Corrected city")
        desk.get_by_role("button", name="Save changes").click()
        expect(desk.get_by_text("Listing updated.")).to_be_visible()
        assert client.get(f"/api/jobs/{job_a}").json["region"] == "Corrected city"
        page = context.new_page()
        login(page, origin, "/?country=CA", "applicant-a@example.invalid", password)
        dialog = page.get_by_role("dialog")
        page.get_by_role("button", name="Fixture listing A", exact=True).click()
        dialog.get_by_role("button", name="Apply with my résumé").click()
        expect(dialog.get_by_text("fixture-1.pdf", exact=True)).to_be_visible()
        dialog.get_by_label("Your name").fill("Applicant A")
        sharing = dialog.get_by_role("checkbox")
        submit = dialog.get_by_role("button", name="Submit application")
        sharing.check()
        assert client.get(roster_a, headers=employer_a).json == []
        change_pdf(page, "fixture-2.pdf", 2)
        expect(dialog.get_by_text("fixture-2.pdf", exact=True)).to_be_visible()
        expect(sharing).not_to_be_checked()
        expect(submit).to_be_disabled()
        assert client.get(roster_a, headers=employer_a).json == []
        profile_page = profile_context.new_page()
        login(profile_page, origin, "/?view=account", "applicant-a@example.invalid", password)
        review_across_sessions(page, profile_page, client, seeker_a, employer_a, roster_a)
        change_pdf(page, "fixture-2.pdf", 2)
        expect(sharing).not_to_be_checked()
        expect(submit).to_be_disabled()
        sharing.check()
        submit.click()
        expect(dialog.get_by_text("Application submitted. You can manage it in My account.")).to_be_visible()

        roster = client.get(roster_a, headers=employer_a).json
        assert [(r["name"], r["email"], r["filename"]) for r in roster] == [
            ("Applicant A", "applicant-a@example.invalid", "fixture-2.pdf")]
        copy_a = roster_a + "/" + roster[0]["id"] + "/resume"
        submitted = client.get(profile, headers=seeker_a).data
        assert submitted != first and client.get(copy_a, headers=employer_a).data == submitted
        desk.get_by_role("button", name="Refresh", exact=True).click()
        download = desk.get_by_role("button", name="Download fixture-2.pdf")
        with desk.expect_download() as receipt:
            download.click()
        assert receipt.value.suggested_filename == "fixture-2.pdf"
        assert receipt.value.path().read_bytes() == submitted
        assert client.get(roster_a, headers=employer_b).status_code == 404
        assert client.get(copy_a, headers=employer_b).status_code == 404
        assert client.get(roster_b, headers=employer_a).status_code == 404
        assert client.get(roster_b + "/" + roster[0]["id"] + "/resume", headers=employer_b).status_code == 404

        upload(client, seeker_a, 3)
        replacement = client.get(profile, headers=seeker_a).data
        assert replacement.startswith(b"%PDF-") and replacement != submitted
        assert client.get(copy_a, headers=employer_a).data == submitted
        page.goto(origin + "/?view=account")
        page.once("dialog", lambda confirmation: confirmation.accept())
        page.get_by_role("button", name="Withdraw application").click()
        expect(page.get_by_text("Direct applications appear here after you submit them.")).to_be_visible()
        assert client.get(roster_a, headers=employer_a).json == []
        assert client.get(copy_a, headers=employer_a).status_code == 404
        # The still-open dashboard learns about the withdrawal when it requests the old attachment.
        with desk.expect_response(lambda response: response.url.endswith(copy_a)) as revoked:
            download.click()
        assert revoked.value.status == 404
        expect(desk.get_by_text("No applications yet.")).to_be_visible()
        expect(desk.get_by_text("applicant-a@example.invalid", exact=True)).to_have_count(0)
        expect(download).to_have_count(0)
        assert client.get(profile, headers=seeker_a).data == replacement
        assert [r["name"] for r in client.get(roster_b, headers=employer_b).json] == ["Applicant B"]
        assert client.get(copy_b, headers=employer_b).data == control_pdf
    finally:
        employer_context.close()
        profile_context.close()
        context.close()


def run_browser_case(exercise_case):
    with TemporaryDirectory() as folder, patch.dict(os.environ, {
        "DATABASE_URL": "sqlite:///" + str(Path(folder) / "marketplace.db"), "JOBBOARD_ENV": "production",
        "JOBBOARD_PUBLIC_PREVIEW": "false", "JWT_SECRET_KEY": secrets.token_urlsafe(48),
        "RESUME_ENCRYPTION_KEY": Fernet.generate_key().decode(),
    }):
        app = create_web_app()
        app.config.update(LOCAL_TRANSLATION_ENABLED=False)
        with make_server("127.0.0.1", 0, app, threaded=True) as server, sync_playwright() as playwright:
            Thread(target=server.serve_forever, daemon=True).start()
            try:
                browser = playwright.chromium.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE"))
                try:
                    exercise_case(browser, f"http://127.0.0.1:{server.server_port}", app)
                finally:
                    browser.close()
            finally:
                server.shutdown()


def run():
    run_browser_case(exercise)
    print("Passed cross-session résumé replacement and deletion, version-specific downloads and consent, "
          "immutable submission, withdrawal and two-employer isolation.")


if __name__ == "__main__":
    run()
