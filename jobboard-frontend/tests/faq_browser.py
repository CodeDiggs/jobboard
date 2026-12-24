"""Exercise FAQ in the isolated hosted board; no production or payment actions."""
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect

from marketplace_consent import run_browser_case, register, login
from agreed_client import agreed_client
from extensions import db
from models import Job, JobSupportFact
from routes.faq import DATA
from routes.visa_directory import UI as VISA_UI
from routes.visitor_terms import RECEIPT, TEXT as TERMS
from utils.site_language import COOKIE, LANGUAGES, ui_text


# Pin a reviewed title and question per language to catch swapped catalogs.
# The unit suite checks the full Q&A inventory.
SAMPLES = {
    "en": ("Frequently asked questions", "What is the International Job Board?"),
    "vi": ("Câu hỏi thường gặp", "International Job Board là gì?"),
    "es": ("Preguntas frecuentes", "¿Qué es International Job Board?"),
    "fr": ("Questions fréquentes", "Qu’est-ce qu’International Job Board ?"),
    "de": ("Häufig gestellte Fragen", "Was ist International Job Board?"),
    "cs": ("Časté dotazy", "Co je International Job Board?"),
    "ms": ("Soalan lazim", "Apakah International Job Board?"),
    "ja": ("よくある質問", "International Job Boardとは何ですか？"),
    "zh-Hans": ("常见问题", "International Job Board 是什么？"),
    "zh-Hant": ("常見問題", "International Job Board 是什麼？"),
}


def assert_system_palette(page, scheme):
    root = page.locator("html")
    # Read computed custom properties, not just the browser's color-scheme flag.
    # A higher-specificity shared fallback could otherwise mix two light palettes.
    expected = {
        "light": ["#fffbf3", "#f4ead7", "#241e17", "#5b5144", "#07545b", "#e7e0c9"],
        "dark": ["#020617", "#0f172a", "#f1f5f9", "#a8b6c9", "#22d3ee", "#122b3a"],
    }[scheme]
    actual = root.evaluate("""element => {
        const style = getComputedStyle(element);
        return [style.colorScheme, ...["--bg", "--panel", "--ink", "--muted",
            "--cyan", "--hero-start"].map(name => style.getPropertyValue(name).trim().toLowerCase())];
    }""")
    assert actual == [scheme, *expected], (scheme, actual)
    expect(root).not_to_have_attribute("data-theme", "light")
    expect(root).not_to_have_attribute("data-theme", "dark")
    expect(page.locator("script")).to_have_count(0)
    expect(page.locator("[data-appearance-choice]")).to_have_count(0)


def exercise_system_only(browser, origin):
    # Seed a disposable browser with both the legacy global preference and an
    # account-scoped preference from the queued appearance implementation.
    with browser.new_context(locale="en-US", color_scheme="light",
                             viewport={"width": 320, "height": 740}) as context:
        page = context.new_page()
        page.goto(origin + "/faq")
        page.evaluate("""() => {
            localStorage.setItem("ijoboard.theme", "dark");
            localStorage.setItem("ijoboard.theme.account.1", "dark");
        }""")
        requested = []
        page.on("request", lambda req: requested.append(req.url))
        page.reload()
        assert_system_palette(page, "light")
        page.emulate_media(color_scheme="dark")
        assert_system_palette(page, "dark")
        page.emulate_media(color_scheme="light")
        assert_system_palette(page, "light")
        assert not any("/api/" in url for url in requested), requested
        # Reading the FAQ must neither use nor erase stored appearance preferences.
        assert page.evaluate('localStorage.getItem("ijoboard.theme")') == "dark"
        assert page.evaluate('localStorage.getItem("ijoboard.theme.account.1")') == "dark"
        assert not context.request.get(origin + "/agreement/status").json()["accepted"]
    # Native disclosures and the locale form must work even when scripts are disabled.
    with browser.new_context(locale="en-US", color_scheme="light",
                             java_script_enabled=False,
                             viewport={"width": 320, "height": 740}) as context:
        page = context.new_page()
        response = page.goto(origin + "/faq")
        assert response.status == 200
        assert_system_palette(page, "light")
        question = page.locator("#what > summary")
        question.focus()
        page.keyboard.press("Enter")
        expect(page.locator("#what .faq-answer")).to_be_visible()
        page.keyboard.press("Space")
        check_topic_links(page, "en")
        page.locator("select[name=lang]").select_option("vi")
        page.locator(".faq-language button").click()
        expect(page.get_by_role("heading", name="Câu hỏi thường gặp")).to_be_visible()
        assert_system_palette(page, "light")
        assert not context.request.get(origin + "/agreement/status").json()["accepted"]


def cookie(context, name):
    return next((entry["value"] for entry in context.cookies() if entry["name"] == name), None)


def check_faq(page, language):
    title, question = SAMPLES[language]
    expect(page.locator("html")).to_have_attribute("lang", language)
    expect(page.locator("main > div")).to_have_attribute("lang", language)
    expect(page.locator(".faq-language select")).to_have_value(language)
    expect(page.locator("h1")).to_have_text(title)
    expect(page.locator("#what > summary")).to_have_text(question)
    expect(page.locator(".faq-fallback")).to_have_count(0)
    assert cookie(page.context, COOKIE) == language


def check_expanded_guide(page, language):
    # Open all native disclosures at once. The first answer alone cannot
    # expose wrapping problems in later questions or their contextual links.
    items = [item for section in DATA["sections"] for item in section["items"]]
    questions = page.locator("details.faq-question")
    expect(questions).to_have_count(len(items))
    questions.evaluate_all("nodes => nodes.forEach(node => { node.open = true; })")
    expect(page.locator(".faq-question > summary")).to_have_text([item["q"][language] for item in items])
    expect(page.locator(".faq-answer > p:first-child")).to_have_text([item["a"][language] for item in items])
    problems = page.locator("summary, .faq-answer, .faq-answer p, main a").evaluate_all("""nodes =>
        nodes.filter(node => {
            const rect = node.getBoundingClientRect();
            return !node.checkVisibility({visibilityProperty: true, opacityProperty: true})
                || !rect.width || !rect.height || rect.left < -1 || rect.right > innerWidth + 1
                || node.scrollWidth > node.clientWidth + 1 || node.scrollHeight > node.clientHeight + 1;
        }).map(node => [node.closest("details")?.id, node.tagName, node.textContent.trim().slice(0, 45)])
    """)
    assert not problems, (language, page.viewport_size, problems)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), language
    questions.evaluate_all("nodes => nodes.forEach(node => { node.open = false; })")
    print(f"FAQ expanded: {len(items)} answers in {language} at {page.viewport_size['width']}px", flush=True)


def check_topic_links(page, language):
    # Focus the category itself. Linking inside a question can open its answer.
    topics = page.locator(".faq-topics a")
    for index, section in enumerate(DATA["sections"]):
        category = page.locator(f'#{section["id"]}')
        first = category.locator(".faq-question > summary").first
        answer = category.locator(".faq-answer").first
        heading = category.locator(":scope > summary")
        # Prove that the inner answer is closed before its parent can hide it.
        expect(first).to_be_visible()
        expect(answer).not_to_be_visible()
        heading.press("Space")
        expect(first).not_to_be_visible()
        topic = topics.nth(index)
        topic.press("Enter")
        # The target sits inside the category body, so following it reopens a collapsed category.
        expect(category).to_have_attribute("open", "")
        expect(heading).to_be_in_viewport()
        expect(first).to_be_visible()
        page.keyboard.press("Tab")
        expect(first).to_be_focused()
        expect(answer).not_to_be_visible()
        page.keyboard.press("Enter")
        expect(answer).to_be_visible()

        # A reader who chose to leave the answer open should find it unchanged.
        back = category.get_by_role("link", name=DATA["ui"][language]["contents"], exact=True)
        back.press("Enter")
        expect(topic).to_be_focused()
        page.keyboard.press("Enter")
        expect(heading).to_be_in_viewport()
        expect(answer).to_be_visible()
        page.keyboard.press("Tab")
        expect(first).to_be_focused()
        page.keyboard.press("Space")
        expect(answer).not_to_be_visible()
        back.press("Enter")
        expect(topic).to_be_in_viewport()
        expect(topic).to_be_focused()
        if index + 1 < len(DATA["sections"]):
            page.keyboard.press("Tab")
            expect(topics.nth(index + 1)).to_be_focused()
    print(f"FAQ topic links passed: {language} at {page.viewport_size['width']}px "
          f"({len(DATA['sections'])} closed and open answers preserved)", flush=True)


def check_guide(page, language, scheme):
    check_faq(page, language)
    assert_system_palette(page, scheme)
    ui = DATA["ui"][language]
    expect(page).to_have_title(ui["title"] + " · iJobBoard")
    expect(page.locator('meta[name="description"]')).to_have_attribute("content", ui["intro"])
    expect(page.locator(".faq-intro")).to_have_attribute("aria-label", ui["guide"])
    expect(page.locator(".faq-intro h2")).to_have_text(ui["tagline"])
    expect(page.locator(".faq-notice p")).to_have_text(ui["notice"])
    expect(page.locator(".faq-topics")).to_have_attribute("aria-label", ui["contents"])
    topics = [section["title"][language] for section in DATA["sections"]]
    expect(page.locator(".faq-topics a")).to_have_text(topics)
    expect(page.locator(".faq-category > summary h2")).to_have_text(topics)
    expect(page.locator(".faq-language select")).to_have_accessible_name(ui_text(language, "Reading language"))
    expect(page.locator(".faq-language button")).to_have_text(ui_text(language, "Change language"))
    expect(page.locator(".faq-footer nav")).to_have_attribute("aria-label", ui["guide"])
    expect(page.locator(".faq-footer a")).to_have_text(
        [ui[key] for key in ("browse", "visa", "account", "employers", "terms", "support")])
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), language
    question = page.locator("#what > summary")
    question.focus()
    page.keyboard.press("Enter")
    expect(page.locator("#what .faq-answer")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), language
    page.keyboard.press("Space")
    expect(page.locator("#what .faq-answer")).not_to_be_visible()
    page.locator("#about > summary").focus()
    page.keyboard.press("Enter")
    expect(question).not_to_be_visible()
    page.keyboard.press("Enter")
    expect(question).to_be_visible()
    check_expanded_guide(page, language)
    check_topic_links(page, language)


def check_board(page, language, heading):
    expect(page.locator("html")).to_have_attribute("lang", language)
    expect(page.locator("select.language-choice")).to_have_value(language)
    expect(page.locator("main h1")).to_have_text(ui_text(language, heading))
    for area in (".workspace-header", ".workspace-footer"):
        link = page.locator(f"{area} a[href='/faq']")
        expect(link).to_be_visible()
        expect(link).to_have_text(SAMPLES[language][0])


def open_document(page, control, url, language):
    # Check the served locale as well as what the page renders after navigation.
    with page.expect_response(lambda r: r.url == url and r.request.is_navigation_request()) as navigation:
        control.click()
    response = navigation.value
    assert response.status == 200, (url, response.status)
    assert response.headers["content-language"] == language, (url, language)
    expect(page).to_have_url(url)


def seed_search(app):
    # The first (oldest) match is alone on page two. Each extra row would
    # appear if the visitor lost one of the three filters on the way back.
    def listing(number, region="Ontario", facts=("sponsored", "housing-offered")):
        return Job(title=f"CA-{number:04d}", country="Canada", region=region,
                   apply_url=f"https://employer.invalid/{number}",
                   support_facts=[JobSupportFact(kind=kind) for kind in facts])

    with app.app_context():
        db.session.add_all([listing(n) for n in range(1, 27)])
        db.session.add_all([listing(27, region="Alberta"), listing(28, facts=("sponsored",)),
                            listing(29, facts=("housing-offered",))])
        db.session.commit()


def check_search_return(page, origin, language, receipt):
    # Browse jobs starts a new search. Back from the guide must restore
    # the exact results URL without copying filters into the public FAQ.
    page.locator("#search > summary").click()
    open_document(page, page.locator("#search a[href='/']"), origin + "/", language)
    visa = page.locator('select[name="visa"]')
    housing = page.locator('select[name="housing"]')
    visa.select_option("sponsored")
    housing.select_option("offered")
    page.locator('a.country-card[href*="country=CA"]').click()
    expect(page.locator(".page-heading h1")).to_be_visible()
    if page.locator(".mobile-locations").is_visible():
        page.locator(".mobile-locations").click()
    page.get_by_role("button", name="Ontario", exact=True).click()
    expect(page.locator(".breadcrumb")).to_contain_text("Ontario")
    page.locator(".pagination").get_by_role("button", name=ui_text(language, "Next"), exact=True).click()
    title = page.locator(".job-card .job-title")
    expect(title).to_have_text(["CA-0001"])
    results = page.url
    assert parse_qs(urlsplit(results).query) == {
        "country": ["CA"], "region": ["Ontario"], "visa": ["sponsored"], "housing": ["offered"], "page": ["2"],
    }

    for area, question in ((".workspace-header", "apply"), (".workspace-footer", "available")):
        link = page.locator(f"{area} a[href='/faq']")
        # On phones the footer now sits at the end of the page instead of being fixed (job board a11y).
        link.scroll_into_view_if_needed()
        expect(link).to_be_in_viewport()
        open_document(page, link, origin + "/faq", language)
        check_faq(page, language)
        page.locator(f"#{question} > summary").press("Enter")
        expect(page.locator(f"#{question} .faq-answer")).to_be_visible()
        page.go_back()
        expect(page).to_have_url(results)
        expect(page.locator("select.language-choice")).to_have_value(language)
        expect(page.locator(".breadcrumb")).to_contain_text("Ontario")
        expect(visa).to_have_value("sponsored")
        expect(housing).to_have_value("offered")
        expect(page.locator(".pagination span")).to_have_text(
            ui_text(language, "Page {page} of {pages}", page=2, pages=2))
        expect(title).to_have_text(["CA-0001"])
        assert cookie(page.context, RECEIPT) == receipt

    title.click()
    dialog = page.get_by_role("dialog")
    expect(dialog.locator("h2")).to_have_text("CA-0001")
    expect(dialog.get_by_role("button", name=ui_text(language, "Create a free account to apply"), exact=True)).to_be_visible()
    dialog.get_by_role("button", name=ui_text(language, "Close"), exact=True).click()
    expect(page).to_have_url(results)
    open_document(page, page.locator(".workspace-header a[href='/faq']"), origin + "/faq", language)
    check_faq(page, language)
    print(f"FAQ filtered jobs return passed: {language} at {page.viewport_size['width']}px", flush=True)


def exercise_guest(context, origin, language, scheme):
    page = context.new_page()
    page.goto(origin + "/faq")
    page.locator(".faq-language select").select_option(language)
    page.locator(".faq-language button").click()
    check_faq(page, language)
    response = page.reload()
    assert response.status == 200 and response.headers["content-language"] == language
    check_guide(page, language, scheme)

    # Guests browse without an agreement wall. A public guide, a language choice
    # and reading terms still record no assent.
    assert context.request.get(origin + "/api/jobs").status == 200
    for path in ("/", "/boards/visas", "/boards/visas/updates", "/?view=account", "/?view=employer"):
        result = context.request.get(origin + path, max_redirects=0)
        assert result.status == 200, (language, path, result.status)
    open_document(page, page.locator(".faq-notice a[href='/terms']"), origin + "/terms", language)
    expect(page.locator("html")).to_have_attribute("lang", language)
    expect(page.locator("h1")).to_have_text(TERMS[language]["title"])
    page.go_back()
    check_faq(page, language)
    assert cookie(context, RECEIPT) is None
    assert not context.request.get(origin + "/agreement/status").json()["accepted"]

    open_document(page, page.locator(".faq-actions a[href='/']"), origin + "/", language)
    check_board(page, language, "International Job Board")
    receipt = cookie(context, RECEIPT)
    assert receipt is None and not context.request.get(origin + "/agreement/status").json()["accepted"]
    page.locator(".workspace-header a[href='/faq']").click()
    check_faq(page, language)

    # Follow real links and return through browser history for standalone pages
    # and both FAQ entry points for React pages. Keep the original receipt.
    for path, label in (("/terms", TERMS[language]["title"]),
                        ("/boards/visas", VISA_UI[language]["directory"]),
                        ("/boards/visas/updates", VISA_UI[language]["updates"])):
        link = page.locator(f".faq-notice a[href='{path}'], .faq-actions a[href='{path}']")
        open_document(page, link, origin + path, language)
        expect(page.locator("html")).to_have_attribute("lang", language)
        expect(page.locator("h1")).to_have_text(label)
        if path != "/terms":
            expect(page.locator(".visa-language select")).to_have_value(language)
        page.go_back()
        check_faq(page, language)
    for path, heading, area in (("/?view=account", "My account", ".workspace-footer"),
                                ("/?view=employer", "For employers & advertisers", ".workspace-header")):
        open_document(page, page.locator(f".faq-footer a[href='{path}']"), origin + path, language)
        check_board(page, language, heading)
        expect(page.locator(".workspace-header").get_by_role(
            "button", name=ui_text(language, "Log in"), exact=True)).to_be_visible()
        page.locator(f"{area} a[href='/faq']").click()
        check_faq(page, language)
    check_search_return(page, origin, language, receipt)
    page.locator(".faq-language select").select_option("auto")
    page.locator(".faq-language button").click()
    expect(page.locator("html")).to_have_attribute("lang", "en")
    expect(page.locator(".faq-language select")).to_have_value("auto")
    assert cookie(context, COOKIE) is None
    assert cookie(context, RECEIPT) == receipt


def exercise_account(browser, origin, app):
    client = agreed_client(app)
    _, _, password = register(client, "seeker", "faq-fixture")
    with browser.new_context(locale="en-US") as context:
        page = context.new_page()
        login(page, origin, "/", "faq-fixture@example.invalid", password)
        # Signing in no longer depends on a visitor receipt; whatever the browser holds stays unchanged.
        receipt = cookie(context, RECEIPT)
        for language in LANGUAGES:
            page.locator("select.language-choice").select_option(language)
            link = page.locator(".workspace-header a[href='/faq']")
            expect(link).to_have_text(SAMPLES[language][0])
            open_document(page, link, origin + "/faq", language)
            check_faq(page, language)
            page.locator(".faq-footer a[href='/?view=account']").click()
            check_board(page, language, "Applicant account")
            expect(page.get_by_role("button", name=ui_text(language, "Log out"), exact=True)).to_be_visible()
            expect(page.get_by_role("heading", name=ui_text(language, "My applications"), exact=True)).to_be_visible()
            expect(page.locator("main .page-heading p")).to_have_text("faq-fixture@example.invalid")
            assert cookie(context, RECEIPT) == receipt


def exercise_zoom_reflow(browser, origin):
    # 200% zoom on a 360px phone is a 180px CSS viewport. Nothing may need sideways scrolling (WCAG 1.4.10).
    for language in LANGUAGES:
        with browser.new_context(viewport={"width": 180, "height": 320}, device_scale_factor=2) as context:
            page = context.new_page()
            page.goto(origin + f"/faq?lang={language}")
            page.evaluate("() => document.querySelectorAll('details').forEach(d => d.open = true)")
            wide = page.evaluate("""() => { const w = document.documentElement.clientWidth;
                return [...document.querySelectorAll('body *')].filter(e => { const r = e.getBoundingClientRect();
                    return r.width && (r.right > w + 1 || r.left < -1); }).map(e => e.tagName + ' ' + (e.innerText || '').slice(0, 30)); }""")
            assert not wide, (language, wide)
            # Content can spill out of a box that itself fits, so also name boxes whose content is wider than they are.
            spill = page.evaluate("""() => [...document.querySelectorAll('body *')].filter(e =>
                e.clientWidth && e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).overflowX === 'visible')
                .map(e => e.tagName + '.' + e.className + ' ' + e.scrollWidth + '>' + e.clientWidth + ' ' + (e.innerText || '').slice(0, 30))""")
            sizes = page.evaluate("() => [document.documentElement.scrollWidth, document.documentElement.clientWidth]")
            assert sizes[0] <= sizes[1], (language, sizes, spill)
    print(f"FAQ reflows at 200% zoom on a 360px phone: {len(LANGUAGES)} languages", flush=True)


def exercise(browser, origin, app):
    assert set(SAMPLES) == set(LANGUAGES)
    seed_search(app)
    exercise_system_only(browser, origin)
    exercise_zoom_reflow(browser, origin)
    for width, height, scheme in ((320, 740, "light"), (1280, 900, "dark")):
        for language in LANGUAGES:
            with browser.new_context(viewport={"width": width, "height": height},
                                     color_scheme=scheme, locale="en-US") as context:
                exercise_guest(context, origin, language, scheme)
            print(f"FAQ guest round trip passed: {language} at {width}px", flush=True)
    exercise_account(browser, origin, app)
    print(f"FAQ signed-in account round trips passed: {len(LANGUAGES)} languages", flush=True)


if __name__ == "__main__":
    run_browser_case(exercise)
    print("FAQ language persistence, navigation, agreement, keyboard, script-disabled and system palette checks passed.")
