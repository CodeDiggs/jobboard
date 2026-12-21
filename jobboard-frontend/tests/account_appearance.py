"""Exercise account-scoped appearance against the board build on disposable SQLite."""
from unittest.mock import patch
from urllib.parse import quote, urlsplit

from bs4 import BeautifulSoup
from playwright.sync_api import expect

from marketplace_consent import register, run_browser_case
from agreed_client import agreed_client


def theme(page, color, choice="system"):
    expect(page.locator("html")).to_have_attribute("data-theme", color)
    expect(page.locator("html")).to_have_attribute("data-appearance", choice)


def sign_in(page, email, password):
    if "/agreement?" in page.url:
        page.get_by_role("checkbox").check()
        page.get_by_role("button", name="I agree and continue").click()
    header = page.locator("header")
    header.get_by_role("button", name="Log in", exact=True).click()
    dialog = page.get_by_role("dialog")
    dialog.get_by_label("Email", exact=True).fill(email)
    dialog.get_by_label("Password", exact=True).fill(password)
    dialog.get_by_role("button", name="Log in", exact=True).click()
    expect(header.get_by_role("button", name="Log out", exact=True)).to_be_visible()


def check_shared_device(seeker, origin, seeker_password, employer_password):
    # Tabs share the device's saved preferences, but each login belongs to its own tab.
    other_seeker, employer, guest = [seeker.context.new_page() for _ in range(3)]
    try:
        for tab in (other_seeker, employer, guest):
            tab.goto(origin + "/?view=account")
            expect(tab.locator("header").get_by_role("button", name="Log in", exact=True)).to_be_visible()
            expect(tab.locator("[data-appearance-choice]")).to_have_count(0)
            theme(tab, "light")

        sign_in(other_seeker, "theme-seeker@example.invalid", seeker_password)
        sign_in(employer, "theme-employer@example.invalid", employer_password)
        theme(other_seeker, "dark", "dark")
        employer.emulate_media(color_scheme="dark")
        theme(employer, "dark")
        employer_control = employer.get_by_role("combobox", name="Color theme", exact=True)
        employer_control.select_option("light")
        theme(employer, "light", "light")

        # A reset removes the stored choice. A later manual change must sync in reverse too.
        other_seeker.locator("[data-appearance-choice]").select_option("system")
        theme(seeker, "light")
        expect(seeker.locator("[data-appearance-choice]")).to_have_value("system")
        seeker.locator("[data-appearance-choice]").select_option("dark")
        theme(other_seeker, "dark", "dark")
        expect(other_seeker.locator("[data-appearance-choice]")).to_have_value("dark")
        theme(employer, "light", "light")
        expect(employer_control).to_have_value("light")
        theme(guest, "light")
        expect(guest.locator("[data-appearance-choice]")).to_have_count(0)
        employer_control.select_option("system")
        theme(employer, "dark")
        theme(seeker, "dark", "dark")
    finally:
        for tab in (other_seeker, employer, guest):
            tab.close()


def contrast(element, background_selector=None):
    return element.evaluate("""(element, backgroundSelector) => {
      function luminance(color) {
        const rgb = color.match(/[\\d.]+/g).slice(0, 3).map(n => {
          const s = Number(n) / 255;
          return s <= 0.04045 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
        });
        return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2];
      }
      const background = backgroundSelector ? element.closest(backgroundSelector) : element;
      const colors = [getComputedStyle(element).color, getComputedStyle(background).backgroundColor];
      const [lighter, darker] = colors.map(luminance).sort((a, b) => b - a);
      return (lighter + 0.05) / (darker + 0.05);
    }""", background_selector)


def exercise(browser, origin, app):
    no_script = browser.new_context(java_script_enabled=False, locale="en-US", color_scheme="light")
    try:
        gate = no_script.new_page()
        # Browsing is open. The explicit acceptance page remains for visitors who choose it.
        gate.goto(origin + "/agreement?next=/boards/visas")
        expect(gate.locator("html")).to_have_css("color-scheme", "light")

        # Declining in another tab makes the original form stale. The server displays its retry message.
        other = no_script.new_page()
        other.goto(origin + "/agreement")
        other.locator('button[value="decline"]').click()
        other.close()
        gate.get_by_role("checkbox").check()
        with gate.expect_response(lambda res: res.url.endswith("/agreement") and res.request.method == "POST") as retry:
            gate.get_by_role("button", name="I agree and continue").click()
        assert retry.value.status == 403
        warning = gate.get_by_role("alert")
        expect(warning).to_be_visible()
        for scheme in ("dark", "light"):
            gate.emulate_media(color_scheme=scheme)
            expect(gate.locator("html")).to_have_css("color-scheme", scheme)
            ratio = contrast(warning, ".agreement-panel")
            assert ratio >= 4.5, f"{scheme} agreement retry text contrast is {ratio:.2f}:1"
            print(f"Guest agreement retry text measured {ratio:.2f}:1 in {scheme} mode with scripting disabled.")

        gate.get_by_role("checkbox").check()
        gate.get_by_role("button", name="I agree and continue").click()
        expect(gate).to_have_url(origin + "/boards/visas")
        expect(gate.locator("html")).to_have_css("color-scheme", "light")
        gate.emulate_media(color_scheme="dark")
        expect(gate.locator("html")).to_have_css("color-scheme", "dark")
    finally:
        no_script.close()

    api = agreed_client(app)
    for path in ("/boards/acer?theme=dark", "/boards/work-in-belize?theme=dark"):
        standalone = BeautifulSoup(api.get(path).data, "html.parser")
        embedded = BeautifulSoup(api.get(path, headers={"Sec-Fetch-Dest": "iframe"}).data, "html.parser")
        assert not standalone.html.has_attr("data-theme")
        assert embedded.html.get("data-theme") == "dark"
    _, _, seeker_password = register(api, "seeker", "theme-seeker")
    _, _, employer_password = register(api, "employer", "theme-employer")
    context = browser.new_context(locale="en-US", color_scheme="light", viewport={"width": 1280, "height": 800})
    try:
        context.add_init_script("localStorage.setItem('ijoboard.theme', 'dark')")
        page = context.new_page()
        control = page.get_by_role("combobox", name="Color theme", exact=True)
        def no_control():
            expect(page.locator("[data-appearance-choice]")).to_have_count(0)

        agreement = page.goto(origin + "/agreement?next=" + quote("/?view=account"))
        assert "connect-src" not in agreement.headers["content-security-policy"]
        theme(page, "light")
        no_control()
        page.emulate_media(color_scheme="dark")
        theme(page, "dark")
        page.get_by_role("checkbox").check()
        page.get_by_role("button", name="I agree and continue").click()
        for path in ("/", "/?view=account", "/?view=employer", "/boards/poland/solid-jobs", "/boards/visas"):
            page.goto(origin + path)
            expect(page.get_by_role("combobox", name="Reading language")).to_be_visible()
            no_control()
            theme(page, "dark")
        page.emulate_media(color_scheme="light")
        theme(page, "light")

        page.goto(origin + "/?view=account")
        sign_in(page, "theme-seeker@example.invalid", seeker_password)
        expect(control).to_have_value("system")
        assert contrast(control) >= 4.5
        control.focus()
        control.press("End")
        theme(page, "dark", "dark")
        expect(control).to_be_focused()
        assert contrast(control) >= 4.5
        for path in ("/boards/poland/solid-jobs", "/boards/visas", "/terms"):
            response = page.goto(origin + path)
            if path in ("/boards/visas", "/terms"):
                directives = [item.strip() for item in response.headers["content-security-policy"].split(";")]
                assert "connect-src " + urlsplit(origin).netloc + "/api/profile" in directives
            theme(page, "dark", "dark")
            no_control()

        page.route("**/api/profile", lambda route: route.fulfill(status=503, body=""))
        with page.expect_response(lambda response: response.url.endswith("/api/profile") and response.status == 503):
            page.goto(origin + "/boards/visas")
        theme(page, "light")
        no_control()
        page.unroute("**/api/profile")
        page.evaluate("window.dispatchEvent(new Event('online'))")
        theme(page, "dark", "dark")

        # Pause the existing app profile read. The saved setting is unavailable until the response arrives.
        pending = []
        page.route("**/api/profile", lambda route: pending.append(route))
        with page.expect_request(lambda req: req.url.endswith("/api/profile")):
            page.goto(origin + "/?view=account", wait_until="domcontentloaded")
        theme(page, "light")
        no_control()
        assert len(pending) == 1
        pending[0].continue_()
        page.unroute("**/api/profile")
        expect(control).to_be_visible()
        theme(page, "dark", "dark")
        check_shared_device(page, origin, seeker_password, employer_password)
        with page.expect_response(lambda resp: resp.url.endswith("/api/logout") and resp.status == 200):
            page.get_by_role("button", name="Log out", exact=True).click()
        theme(page, "light")
        no_control()

        page.set_viewport_size({"width": 390, "height": 844})
        page.emulate_media(color_scheme="dark")
        page.goto(origin + "/?view=employer")
        no_control()
        sign_in(page, "theme-employer@example.invalid", employer_password)
        no_control()
        page.get_by_role("button", name="My account", exact=True).click()
        expect(control).to_have_value("system")
        theme(page, "dark")
        control.select_option("light")
        theme(page, "light", "light")
        box = control.bounding_box()
        assert box and box["width"] >= 44 and box["x"] >= 0 and box["x"] + box["width"] <= 390
        page.reload()
        theme(page, "light", "light")
        control.select_option("system")
        theme(page, "dark")
        page.emulate_media(color_scheme="light")
        theme(page, "light")
        with page.expect_response(lambda resp: resp.url.endswith("/api/logout") and resp.status == 200):
            page.get_by_role("button", name="Log out", exact=True).click()
        no_control()
        page.goto(origin + "/?view=account")
        sign_in(page, "theme-seeker@example.invalid", seeker_password)
        theme(page, "dark", "dark")
        # Revoke this disposable session at the server. A standalone page must fall back to System.
        token = page.evaluate("sessionStorage.getItem('codediggs.jobboard.token')")
        assert api.post("/api/logout", headers={"Authorization": "Bearer " + token}).status_code == 200
        with page.expect_response(lambda resp: resp.url.endswith("/api/profile") and resp.status == 401):
            page.goto(origin + "/boards/visas")
        theme(page, "light")
        no_control()
        page.goto(origin + "/?view=account")
        expect(page.get_by_role("button", name="Register", exact=True)).to_be_visible()
        no_control()

        # Advance the browser clock past the two-hour expiry of a fresh server-issued session.
        page.clock.install()
        sign_in(page, "theme-seeker@example.invalid", seeker_password)
        theme(page, "dark", "dark")
        page.clock.fast_forward(2 * 60 * 60 * 1000 + 1000)
        theme(page, "light")
        expect(control).not_to_be_visible()
    finally:
        context.close()


if __name__ == "__main__":
    with patch("routes.acer_website.collect", return_value=[]), patch("routes.workinbelize_website.collect", return_value=[]):
        run_browser_case(exercise)
    print("Passed guest system appearance, verified account preferences, account switches, logout and expiry.")
    print("Passed two-way preference sync between applicant tabs with a separate employer and guest.")
    print("Passed desktop and mobile controls, keyboard, contrast, standalone publisher and visa pages.")
