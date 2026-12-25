"""Drill down country, state, county and town, before or after searching, on a phone."""
import time

from marketplace_consent import run_browser_case
from extensions import db
from models import Job, JobArea, JobOrigin, SourceRefresh
from utils import job_search


def seed(app):
    with app.app_context():
        db.session.add(SourceRefresh(source="usajobs", started_ns=time.time_ns()))
        def job(id, title, region, county="", town=""):
            areas = [JobArea(country="USA", level1=region, level2=county, level3=town)] if county or town else []
            return Job(id=id, title=title, country="USA", region=region, apply_url=f"https://example.org/{id}", areas=areas,
                       origin=JobOrigin(source="usajobs", external_id=str(id)))
        db.session.add_all([
            job(1, "Staff Nurse", "California", "Los Angeles County", "Pasadena"),
            job(2, "Night Nurse", "California", "Los Angeles County", "Long Beach"),
            job(3, "Cook", "California", "Alameda County", "Oakland"),
            job(4, "Ward Nurse", "California"),  # The source names no county: it stays under California.
            job(5, "Nurse Practitioner", "Texas", "Travis County", "Austin"),
            job(6, "Clerk", "California", town="Los Angeles"),  # A city in several counties: town, no county.
        ])
        db.session.commit()
        job_search.sync()


def chips(page, section=None):
    lists = page.locator(".search-places", has_text=section) if section else page.locator(".search-places").first
    return [" ".join(text.split()) for text in lists.locator("button.secondary-button").all_inner_texts()]


def heading(page, text):
    page.wait_for_function("t => document.querySelector('h1')?.innerText === t", arg=text)


def exercise(browser, origin, app):
    seed(app)
    context = browser.new_context(viewport={"width": 390, "height": 844}, locale="en")
    page = context.new_page()
    # Place first: country, state, county, town; then search inside the town.
    page.goto(origin + "/?country=US&lang=en")
    page.get_by_role("button", name="Locations").click()  # On a phone the states are in the Locations menu.
    page.get_by_role("dialog").get_by_role("button", name="California").click()
    heading(page, "Jobs in California")
    page.wait_for_selector("text=Narrow by county")
    assert chips(page) == ["Alameda County", "Los Angeles County"], chips(page)  # Browsing: no counts.
    # A town whose source names no county is still reachable, beside the counties.
    assert chips(page, "Narrow by town") == ["Los Angeles"], chips(page, "Narrow by town")
    page.locator(".search-places", has_text="Narrow by town").get_by_role("button", name="Los Angeles").click()
    heading(page, "Jobs in Los Angeles")
    page.wait_for_function("() => document.querySelectorAll('.job-title').length === 1")
    assert page.locator(".job-title").inner_text() == "Clerk"
    assert " ".join(page.locator(".breadcrumb").inner_text().split()) == "Countries / United States / California / Los Angeles"
    assert "area3=Los+Angeles" in page.url and "area2" not in page.url, page.url
    page.locator(".breadcrumb button", has_text="California").click()
    heading(page, "Jobs in California")
    page.wait_for_selector("text=Narrow by county")
    page.locator(".search-places button", has_text="Los Angeles County").click()
    heading(page, "Jobs in Los Angeles County")
    page.wait_for_selector("text=Narrow by town")
    assert chips(page) == ["Long Beach", "Pasadena"], chips(page)
    page.locator(".search-places button", has_text="Pasadena").click()
    heading(page, "Jobs in Pasadena")
    page.wait_for_function("() => document.querySelectorAll('.job-title').length === 1")
    assert " ".join(page.locator(".breadcrumb").inner_text().split()) == \
        "Countries / United States / California / Los Angeles County / Pasadena", page.locator(".breadcrumb").inner_text()
    page.get_by_label("Search jobs by title or employer").fill("cook")
    page.get_by_role("button", name="Search", exact=True).click()
    page.wait_for_selector("text=No jobs match “cook”")
    assert "area3=Pasadena" in page.url and "q=cook" in page.url, page.url
    # Back up one level through the breadcrumb: the words stay.
    page.locator(".breadcrumb button", has_text="California").click()
    heading(page, "Jobs in California")
    page.wait_for_function("() => document.querySelectorAll('.job-title').length === 1")
    assert page.locator(".job-title").inner_text() == "Cook"
    # Search first: home, then country, state and county, with match counts at every step.
    page.goto(origin + "/?q=nurse&lang=en")
    page.wait_for_function("() => document.querySelectorAll('.job-title').length === 4")
    assert page.locator(".search-places").count() == 0  # One country only: nothing to choose between.
    page.goto(origin + "/?country=US&q=nurse&lang=en")
    page.wait_for_selector("text=Narrow by state")
    assert chips(page) == ["California 3", "Texas 1"], chips(page)
    page.locator(".search-places button", has_text="California").click()
    page.wait_for_selector("text=Narrow by county")
    assert chips(page) == ["Los Angeles County 2"] and "q=nurse" in page.url, (chips(page), page.url)
    assert page.locator("text=Some jobs here (1) don’t name a more exact place.").count() == 1
    page.locator(".search-places button", has_text="Los Angeles County").click()
    heading(page, "Jobs in Los Angeles County")
    page.wait_for_function("() => document.querySelectorAll('.job-title').length === 2")
    assert sorted(page.locator(".job-title").all_inner_texts()) == ["Night Nurse", "Staff Nurse"]
    context.close()


if __name__ == "__main__":
    run_browser_case(exercise)
    print("Passed drilling down country, state, county and town, before and after searching.")
