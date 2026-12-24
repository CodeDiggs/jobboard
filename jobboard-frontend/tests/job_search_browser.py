"""Search by job title from the home page and inside a country, on a phone."""
import time

from marketplace_consent import run_browser_case
from extensions import db
from models import Job, JobOrigin, SourceRefresh
from utils import job_search


def seed(app):
    with app.app_context():
        for source in ("uradprace", "dfevacancies"):
            db.session.add(SourceRefresh(source=source, started_ns=time.time_ns()))
        db.session.add_all([
            Job(id=1, title="Zdravotní sestra", country="Czechia", region="Praha", apply_url="https://example.org/1",
                origin=JobOrigin(source="uradprace", external_id="1")),
            Job(id=2, title="Registered Nurse - Community", country="United Kingdom", region="Leeds",
                apply_url="https://example.org/2", origin=JobOrigin(source="dfevacancies", external_id="2")),
            Job(id=3, title="Kuchař/kuchařka", country="Czechia", region="Brno", apply_url="https://example.org/3",
                origin=JobOrigin(source="uradprace", external_id="3")),
        ])
        db.session.commit()
        job_search.sync()


def exercise(browser, origin, app):
    seed(app)
    context = browser.new_context(viewport={"width": 390, "height": 844}, locale="en")
    page = context.new_page()
    page.goto(origin + "/?lang=en")
    page.get_by_label("Search jobs by title or employer").fill("nurse")
    page.get_by_role("button", name="Search", exact=True).click()
    page.wait_for_selector(".job-title")
    assert page.locator("h1").inner_text() == "Jobs matching “nurse”"
    assert sorted(page.locator(".job-title").all_inner_texts()) == ["Nurse", "Registered Nurse - Community"], \
        page.locator(".job-title").all_inner_texts()
    assert "q=nurse" in page.url
    page.get_by_role("button", name="Clear search").click()
    page.wait_for_selector(".directory-hero")
    page.goto(origin + "/?country=CZ&lang=en")
    page.get_by_label("Search jobs by title or employer").fill("cook")
    page.get_by_role("button", name="Search", exact=True).click()
    page.wait_for_function("() => document.querySelectorAll('.job-title').length === 1")
    assert page.locator(".job-title").inner_text() == "Cook"
    # On a phone the result is brought into view after a search inside a country.
    page.wait_for_function("() => { const r = document.querySelector('.job-title').getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight; }")
    page.get_by_label("Search jobs by title or employer").fill("zzzz")
    page.get_by_role("button", name="Search", exact=True).click()
    page.wait_for_selector("text=No jobs match “zzzz”")
    context.close()


if __name__ == "__main__":
    run_browser_case(exercise)
    print("Passed job search from home and inside a country, with reviewed wording and no-match help.")
