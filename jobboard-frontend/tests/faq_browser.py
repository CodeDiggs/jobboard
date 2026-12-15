"""Exercise FAQ in the isolated hosted board; no production or payment actions."""
from playwright.sync_api import expect

from marketplace_consent import run_browser_case, register, login


def exercise(browser, origin, app):
    for width, height, scheme in ((320, 740, "light"), (1280, 900, "dark")):
        with browser.new_context(viewport={"width": width, "height": height},
                                 color_scheme=scheme, locale="en-US") as context:
            page = context.new_page()
            response = page.goto(origin + "/faq")
            assert response.status == 200
            expect(page.get_by_role("heading", name="Frequently asked questions")).to_be_visible()
            assert page.evaluate("getComputedStyle(document.documentElement).colorScheme") == scheme
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert page.locator("[data-appearance-choice]").count() == 0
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
    print("FAQ guest and signed-in navigation, agreement protections, keyboard disclosures, ten locale selections and system appearance passed.")
