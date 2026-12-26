"""Keyboard and screen-reader checks for job search and the job details window."""
import time

from marketplace_consent import run_browser_case
from extensions import db
from models import Job, JobOrigin, SourceRefresh


def seed(app):
    with app.app_context():
        db.session.add(SourceRefresh(source="dfatvn", started_ns=time.time_ns()))
        for i in range(30):  # More than one page of 25, so the page buttons show.
            db.session.add(Job(id=1000 + i, title=f"Nurse {i}", country="Germany", region="Berlin",
                               apply_url=f"https://example.org/{i}",
                               origin=JobOrigin(source="dfatvn", company="Beispiel GmbH", external_id=f"x{i}")))
        db.session.commit()


def exercise(browser, origin, app):
    seed(app)
    context = browser.new_context(viewport={"width": 1280, "height": 900}, locale="vi")
    page = context.new_page()
    page.goto(origin + "/?country=DE&lang=vi")
    page.wait_for_selector(".job-title")
    assert page.title().startswith("Việc làm tại Đức | "), page.title()
    opener = page.locator(".job-title").first
    name = opener.inner_text()
    opener.focus()
    page.keyboard.press("Enter")
    page.wait_for_selector("dialog[open]")
    page.wait_for_function("name => document.title.startsWith(name + ' | ')", arg=name)
    page.keyboard.press("Escape")
    page.wait_for_selector("dialog[open]", state="detached")
    # Keyboard and screen-reader users return to the job they opened, not the top of the page.
    assert page.evaluate("() => document.activeElement.innerText") == name
    assert page.title().startswith("Việc làm tại Đức | "), page.title()
    context.close()
    # Czech permits are offered only where Czech jobs are: Czechia's page and the country directory.
    context = browser.new_context(viewport={"width": 1280, "height": 900})
    page = context.new_page()
    permits = lambda: page.locator("select[name=visa] option").all_inner_texts()
    page.goto(origin + "/?country=DE&lang=en")
    page.wait_for_selector(".job-title")
    assert permits() == ["Any", "Visa sponsorship offered"], permits()
    page.goto(origin + "/?country=CZ&lang=en")
    page.wait_for_selector("select[name=visa]")
    assert permits() == ["Any", "Visa sponsorship offered", "Employee Card (Czechia)", "EU Blue Card (Czechia)"], permits()
    page.goto(origin + "/?lang=en")
    page.wait_for_selector("select[name=visa]")
    assert "Employee Card (Czechia)" in permits(), permits()
    # An old shared link keeps its choice visible, so the empty result can be explained and cleared.
    page.goto(origin + "/?country=DE&visa=employee-card&lang=en")
    page.wait_for_selector("text=No listings match these filters")
    assert page.locator("select[name=visa]").input_value() == "employee-card"
    context.close()
    for language in ("en", "de", "vi", "ja", "fr", "ms", "cs"):
        context = browser.new_context(viewport={"width": 320, "height": 640})
        page = context.new_page()
        page.goto(origin + "/?country=DE&lang=" + language)
        page.wait_for_selector(".pagination")
        spill = page.evaluate("""() => [...document.querySelectorAll('.pagination *')]
            .filter(e => e.getBoundingClientRect().right > document.documentElement.clientWidth + 1).length""")
        assert spill == 0, (language, spill)
        context.close()


if __name__ == "__main__":
    run_browser_case(exercise)
    print("Passed job board titles, focus return and 320px page buttons.")
