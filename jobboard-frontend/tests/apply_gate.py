"""Guest browsing, signup with the Terms of Use, and an account plus résumé before applying through iJobBoard."""
import time

from playwright.sync_api import expect

from marketplace_consent import run_browser_case
from extensions import db
from models import AccountResidence, Job, JobDeadline, JobOrigin, User
from test_marketplace import pdf

APPLY = "https://arbetsformedlingen.example/platsbanken/annonser/1"


def exercise(browser, origin, app):
    with app.app_context():
        db.session.add(Job(title="Lagerarbetare", country="Sweden", region="Stockholm", apply_url=APPLY,
                           description="En svensk beskrivning.",
                           origin=JobOrigin(source="platsbanken", external_id="gate-1", company="Lager AB", active=True),
                           deadline=JobDeadline(expires_at=int(time.time()) + 7 * 86400)))
        db.session.commit()
    context = browser.new_context(locale="en-US", viewport={"width": 390, "height": 844})
    context.route("https://arbetsformedlingen.example/**", lambda route: route.fulfill(body="Employer form"))
    try:
        page = context.new_page()
        page.goto(origin + "/?country=SE")
        expect(page.get_by_text("Using this site means you accept the Terms of Use.")).to_be_visible()
        page.locator(".job-card").filter(has_text="Lager AB").get_by_role("button", name="View details").click()
        dialog = page.get_by_role("dialog")
        # The publisher credit and source notice stay public.
        expect(dialog.get_by_role("link", name="Arbetsförmedlingen", exact=False)).to_be_visible()
        expect(dialog.get_by_role("link", name="Apply on employer’s site")).to_have_count(0)
        # Signed out, the job shows an excerpt and asks the visitor to log in or create an account.
        expect(dialog.get_by_text("Log in or create a free account to read the full job")).to_be_visible()
        dialog.get_by_role("button", name="Create a free account", exact=True).click()

        signup = page.get_by_role("dialog")
        expect(signup.get_by_role("link", name="Privacy notice")).to_have_attribute("href", "/privacy")
        # Employers also confirm they may post for the business; job seekers confirm only their age.
        signup.get_by_label("Account type").select_option("employer")
        expect(signup.get_by_label("I am 16 or older and have authority to post for the business or organization I represent")).to_be_visible()
        signup.get_by_label("Account type").select_option("seeker")
        expect(signup.get_by_label("I am 16 or older", exact=True)).to_be_visible()
        signup.get_by_label("Email", exact=True).fill("gate-seeker@example.invalid")
        signup.get_by_label("Password", exact=True).fill("long-browser-password")
        create = signup.get_by_role("button", name="Create an account")
        create.click()  # The required boxes stop the form.
        expect(signup.get_by_label("Email", exact=True)).to_be_visible()
        signup.get_by_label("I accept the Terms of Use.").check()
        signup.get_by_label("I am 16 or older").check()
        create.click()  # Job seekers also confirm where they live.
        expect(signup.get_by_label("Email", exact=True)).to_be_visible()
        residence = signup.get_by_label("Country where you live")
        residence.select_option("FR")  # A closed country stops signup without the edge's country.
        expect(signup.get_by_role("status")).to_contain_text("Job seeker accounts are not available")
        expect(create).to_be_disabled()
        residence.select_option("US")
        create.click()

        dialog = page.get_by_role("dialog")
        expect(dialog.get_by_text("Upload your résumé to apply")).to_be_visible()
        expect(dialog.get_by_role("link", name="Apply on employer’s site")).to_have_count(0)
        dialog.locator('input[type="file"]').set_input_files(
            files=[{"name": "cv.pdf", "mimeType": "application/pdf", "buffer": pdf()}])
        dialog.get_by_role("button", name="Save résumé").click()
        apply = dialog.get_by_role("link", name="Apply on employer’s site")
        expect(apply).to_have_attribute("href", APPLY)
        with context.expect_page() as employer_tab, page.expect_response(
                lambda r: r.url.endswith("/apply") and r.request.method == "POST") as handoff:
            apply.click()
        assert handoff.value.status == 200
        expect(employer_tab.value).to_have_url(APPLY)
        expect(dialog.get_by_text("Saved to My applications.", exact=False)).to_be_visible()

        # An account made before signup asked where people live answers once before applying again.
        with app.app_context():
            user = db.session.scalar(db.select(User.id).where(User.email == "gate-seeker@example.invalid"))
            db.session.execute(db.delete(AccountResidence).where(AccountResidence.user_id == user))
            db.session.commit()
        dialog.get_by_role("button", name="Close").click()
        page.locator(".job-card").filter(has_text="Lager AB").get_by_role("button", name="View details").click()
        expect(dialog.get_by_role("link", name="Apply on employer’s site")).to_have_count(0)
        expect(dialog.get_by_text("Before you apply, tell us the country where you live.", exact=False)).to_be_visible()
        dialog.get_by_label("Country where you live").select_option("US")
        dialog.get_by_role("button", name="Continue").click()
        expect(dialog.get_by_role("link", name="Apply on employer’s site")).to_have_attribute("href", APPLY)

        page.goto(origin + "/?view=account")
        expect(page.get_by_text("Using this site means you accept the Terms of Use.")).to_have_count(0)
        expect(page.get_by_role("heading", name="Opened on employer sites")).to_be_visible()
        expect(page.locator(".records li").filter(has_text="Lagerarbetare")).to_contain_text("Lager AB")
    finally:
        context.close()

    # Where job seeker signup is closed, the listing links straight to the publisher and only employers sign up.
    closed = browser.new_context(locale="en-US", viewport={"width": 390, "height": 844},
                                 extra_http_headers={"CF-IPCountry": "GB"})
    try:
        page = closed.new_page()
        page.goto(origin + "/?country=SE")
        page.locator(".job-card").filter(has_text="Lager AB").get_by_role("button", name="View details").click()
        dialog = page.get_by_role("dialog")
        # Signed out with no way to sign up: an excerpt, a note and the original posting, not a sign-in prompt.
        expect(dialog.get_by_text("Job seeker accounts are not available in your country yet.", exact=False)).to_be_visible()
        expect(dialog.get_by_role("link", name="See this job on the publisher’s site")).to_have_attribute("href", APPLY)
        expect(dialog.get_by_role("button", name="Create a free account", exact=True)).to_have_count(0)
        dialog.get_by_role("button", name="Close").click()
        page.get_by_role("button", name="Register").first.click()
        signup = page.get_by_role("dialog")
        expect(signup.get_by_text("Job seeker accounts are not available in your country yet.", exact=False)).to_be_visible()
        expect(signup.get_by_role("option", name="Job seeker")).to_have_count(0)
        expect(signup.get_by_label("Country where you live")).to_have_count(0)
    finally:
        closed.close()


if __name__ == "__main__":
    run_browser_case(exercise)
    print("Passed guest browsing, signup with Terms of Use and age, résumé before Apply, the employer-site handoff, and publisher-only applying where seeker signup is closed.")
