"""Read-only, bounded smoke check of the public production language selector."""
import json
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1] / "src" / "i18n"
ORIGIN = "https://ijoboard.com"


def main():
    languages = json.loads((ROOT / "languages.json").read_text(encoding="utf-8"))
    catalogs = {code: {} if code == "en" else json.loads(
        (ROOT / "messages" / (code + ".json")).read_text(encoding="utf-8")) for code in languages}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context(locale="en-US", viewport={"width": 390, "height": 844})
        try:
            page = context.new_page()
            page.goto(ORIGIN, wait_until="domcontentloaded", timeout=60000)
            picker = page.locator("select.language-choice")
            expect(picker).to_be_visible(timeout=60000)
            assert set(picker.locator("option").evaluate_all("options => options.map(option => option.value)")) == {"auto", *languages}
            for code in languages:
                picker.select_option(code)
                expect(page.locator("html")).to_have_attribute("lang", code)
                heading = catalogs[code].get("International Job Board", "International Job Board")
                expect(page.get_by_role("heading", name=heading, exact=True)).to_be_visible()
                print("LIVE selector/home:", code, flush=True)
            picker.select_option("vi")
            page.reload(wait_until="domcontentloaded", timeout=60000)
            expect(picker).to_have_value("vi", timeout=60000)
            expect(page.locator("html")).to_have_attribute("lang", "vi")
            print("LIVE manual Vietnamese persisted after reload", flush=True)
            search = page.get_by_role("searchbox")
            expect(search).to_be_visible(timeout=60000)
            search.fill("CZ")
            page.locator('a.country-card[href*="country=CZ"]').click(timeout=60000)
            expect(picker).to_have_value("vi")
            card = page.locator("article.job-card").first
            expect(card).to_be_visible(timeout=90000)
            title = card.locator(".job-title").inner_text()
            pay = card.locator(".pay")
            card_pay = pay.inner_text() if pay.count() else None
            with page.expect_response(lambda r: "/api/jobs/" in r.url and "lang=vi" in r.url, timeout=90000) as detail:
                card.get_by_role("button", name="Xem chi tiết").click()
            response = detail.value
            assert response.ok, "Production detail response status: " + str(response.status)
            data = response.json()
            dialog = page.get_by_role("dialog")
            if data.get("description"):
                expect(dialog.locator(".description")).to_be_visible(timeout=90000)
            translated = data.get("translation") or {}
            heading = dialog.get_by_role("heading", level=2).inner_text()
            print("LIVE sample:", json.dumps({
                "id": data.get("id"), "source": data.get("source"), "source_url": data.get("source_url"),
                "original_title": data.get("title"), "card_title": title, "detail_title": heading,
                "card_pay": card_pay, "original_pay": data.get("salary_text"),
                "translated_pay": (translated.get("fields") or {}).get("salary_text"),
                "missing": translated.get("missing"), "description_present": bool(data.get("description"))
            }, ensure_ascii=False), flush=True)
            assert title == heading, "Live card and detail title differ; inspect original payload and missing translation fields"
            print("LIVE same-listing card and detail title consistent", flush=True)
        finally:
            context.close()
            browser.close()


if __name__ == "__main__":
    main()
