"""Search by job title from the home page and inside a country, on a phone, and narrow by place in either order."""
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
            Job(id=4, title="Staff Nurse", country="United Kingdom", region="London",
                apply_url="https://example.org/4", origin=JobOrigin(source="dfevacancies", external_id="4")),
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
    assert sorted(page.locator(".job-title").all_inner_texts()) == ["Nurse", "Registered Nurse - Community", "Staff Nurse"], \
        page.locator(".job-title").all_inner_texts()
    assert "q=nurse" in page.url
    # Search first, then narrow by country and region: the words stay, the counts say where the matches are.
    places = page.locator(".search-places button")
    places.first.wait_for()
    texts = lambda: [" ".join(text.split()) for text in places.all_inner_texts()]
    assert texts() == ["United Kingdom 2", "Czechia 1"], texts()
    assert places.first.get_attribute("aria-label") == "United Kingdom, 2 listings", places.first.get_attribute("aria-label")
    places.filter(has_text="United Kingdom").click()
    page.wait_for_selector("text=Narrow by nation or region")  # the UK: Scotland, Wales and Northern Ireland are nations
    assert page.locator("h1").inner_text() == "Jobs in United Kingdom"
    assert "country=GB" in page.url and "q=nurse" in page.url, page.url
    assert sorted(texts()) == ["Leeds 1", "London 1"], texts()
    places.filter(has_text="London").click()
    page.wait_for_function("() => document.querySelector('h1')?.innerText === 'Jobs in London'")
    page.wait_for_function("() => document.querySelectorAll('.job-title').length === 1")
    assert page.locator(".job-title").inner_text() == "Staff Nurse"
    assert page.get_by_label("Search jobs by title or employer").input_value() == "nurse"
    assert page.locator(".search-places").count() == 0  # Already at the narrowest place.
    # Place first, then search: the region stays.
    page.goto(origin + "/?country=GB&region=Leeds&lang=en")
    page.wait_for_function("() => document.querySelector('h1')?.innerText === 'Jobs in Leeds'")
    page.get_by_label("Search jobs by title or employer").fill("nurse")
    page.get_by_role("button", name="Search", exact=True).click()
    page.wait_for_function("() => document.querySelectorAll('.job-title').length === 1")
    assert page.locator(".job-title").inner_text() == "Registered Nurse - Community"
    assert "region=Leeds" in page.url and "q=nurse" in page.url, page.url
    page.goto(origin + "/?q=nurse&lang=en")
    page.wait_for_selector(".job-title")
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
    print("Passed job search from home and inside a country, narrowing by country and region in either order, with reviewed wording and no-match help.")
