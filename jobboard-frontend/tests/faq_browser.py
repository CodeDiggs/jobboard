"""Exercise FAQ in the isolated hosted board; no production or payment actions."""
from playwright.sync_api import expect

from marketplace_consent import run_browser_case, register, login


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
        page.locator("select[name=lang]").select_option("vi")
        page.locator(".faq-language button").click()
        expect(page.get_by_role("heading", name="Câu hỏi thường gặp")).to_be_visible()
        assert_system_palette(page, "light")
        assert not context.request.get(origin + "/agreement/status").json()["accepted"]


def exercise(browser, origin, app):
    exercise_system_only(browser, origin)
    for width, height, scheme in ((320, 740, "light"), (1280, 900, "dark")):
        with browser.new_context(viewport={"width": width, "height": height},
                                 color_scheme=scheme, locale="en-US") as context:
            page = context.new_page()
            response = page.goto(origin + "/faq")
            assert response.status == 200
            expect(page.get_by_role("heading", name="Frequently asked questions")).to_be_visible()
            assert_system_palette(page, scheme)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            question = page.locator("#what > summary")
            question.focus()
            page.keyboard.press("Enter")
            expect(page.locator("#what .faq-answer")).to_be_visible()
            page.keyboard.press("Space")
            expect(page.locator("#what .faq-answer")).not_to_be_visible()
            category = page.locator("#about > summary")
            category.focus()
            page.keyboard.press("Enter")
            expect(question).not_to_be_visible()
            page.keyboard.press("Enter")
            expect(question).to_be_visible()
            page.locator("select[name=lang]").select_option("vi")
            page.locator(".faq-language button").click()
            expect(page.get_by_role("heading", name="Câu hỏi thường gặp")).to_be_visible()
            page.locator("select[name=lang]").select_option("es")
            page.locator(".faq-language button").click()
            expect(page.get_by_role("heading", name="Preguntas frecuentes")).to_be_visible()
            expect(page.locator("#what > summary")).to_have_text("¿Qué es International Job Board?")
            page.locator("select[name=lang]").select_option("fr")
            page.locator(".faq-language button").click()
            expect(page.get_by_role("heading", name="Questions fréquentes")).to_be_visible()
            expect(page.locator("#what > summary")).to_have_text("Qu’est-ce qu’International Job Board ?")
            for language, title, first_question in (
                ("de", "Häufig gestellte Fragen", "Was ist International Job Board?"),
                ("cs", "Časté dotazy", "Co je International Job Board?"),
                ("ms", "Soalan lazim", "Apakah International Job Board?"),
            ):
                page.locator("select[name=lang]").select_option(language)
                page.locator(".faq-language button").click()
                expect(page.get_by_role("heading", name=title)).to_be_visible()
                expect(page.locator("#what > summary")).to_have_text(first_question)
                expect(page.locator(".faq-fallback")).to_have_count(0)
                assert page.locator("main > div").get_attribute("lang") == language
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            for language, title, first_question in (
                ("ja", "よくある質問", "International Job Boardとは何ですか？"),
                ("zh-Hans", "常见问题", "International Job Board 是什么？"),
                ("zh-Hant", "常見問題", "International Job Board 是什麼？"),
            ):
                page.locator("select[name=lang]").select_option(language)
                page.locator(".faq-language button").click()
                expect(page.get_by_role("heading", name=title)).to_be_visible()
                expect(page.locator("#what > summary")).to_have_text(first_question)
                expect(page.locator(".faq-fallback")).to_have_count(0)
                assert page.locator("main > div").get_attribute("lang") == language
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.locator("#what > summary").focus()
                page.keyboard.press("Enter")
                expect(page.locator("#what .faq-answer")).to_be_visible()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.locator("select[name=lang]").select_option("en")
            page.locator(".faq-language button").click()
            # The guide does not assent to terms or create an account.
            assert not context.request.get(origin + "/agreement/status").json()["accepted"]
            assert context.request.get(origin + "/api/jobs").status == 428
            for path in ("/terms", "/boards/visas", "/boards/visas/updates",
                         "/", "/?view=account", "/?view=employer"):
                result = context.request.get(origin + path, max_redirects=0)
                assert result.status == (200 if path == "/terms" else 303), (path, result.status)
            page.locator(".faq-actions a[href='/']").click()
            page.get_by_role("checkbox").check()
            page.get_by_role("button", name="I agree and continue").click()
            header = page.locator("header").get_by_role("link", name="Frequently asked questions")
            footer = page.locator("footer").get_by_role("link", name="Frequently asked questions")
            expect(header).to_be_visible()
            expect(footer).to_be_visible()
            header.click()
            expect(page.get_by_role("heading", name="Frequently asked questions")).to_be_visible()
            assert context.request.get(origin + "/agreement/status").json()["accepted"]
            for path in ("/terms", "/boards/visas", "/boards/visas/updates",
                         "/", "/?view=account", "/?view=employer"):
                assert context.request.get(origin + path).status == 200, path

    # Use an ordinary synthetic job-seeker login; verify the FAQ does not log out
    # the applicant and links back to their account.
    from agreed_client import agreed_client
    client = agreed_client(app)
    _, _, password = register(client, "seeker", "faq-fixture")
    with browser.new_context(locale="en-US") as context:
        page = context.new_page()
        login(page, origin, "/", "faq-fixture@example.invalid", password)
        page.locator("header").get_by_role("link", name="Frequently asked questions").click()
        expect(page.get_by_role("heading", name="Frequently asked questions")).to_be_visible()
        page.locator(".faq-footer a[href='/?view=account']").click()
        expect(page.get_by_role("button", name="Log out", exact=True)).to_be_visible()
        expect(page.get_by_role("heading", name="My applications")).to_be_visible()


if __name__ == "__main__":
    run_browser_case(exercise)
    print("FAQ guest and signed-in navigation, agreement protections, keyboard disclosures, ten locale selections, script-disabled reading and system-only palette isolation passed.")
