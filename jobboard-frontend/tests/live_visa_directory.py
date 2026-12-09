"""Anonymous applicant-path checks; do not fabricate updates or access private data."""
import json
import time
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright, expect

ORIGIN = "https://ijoboard.com"
NS = {"a": "http://www.w3.org/2005/Atom"}


def main():
    with sync_playwright() as browser:
        context = browser.chromium.launch().new_context(viewport={"width": 390, "height": 844})
        page = context.new_page()
        # Render deployment may overlap this push workflow. Poll only our own
        # public Atom route until the feature is available.
        for attempt in range(15):
            atom = page.request.get(ORIGIN + "/visa-updates.atom", timeout=20000)
            if atom.ok and "application/atom+xml" in atom.headers.get("content-type", ""):
                break
            time.sleep(10)
        else:
            raise AssertionError("Visa Atom route did not become available")
        assert ET.fromstring(atom.body()).tag.endswith("feed")
        page.goto(ORIGIN + "/boards/visas", wait_until="domcontentloaded")
        if "/agreement" in page.url:
            page.locator('input[name="agree"]').check()
            page.locator('button[value="accept"]').click()
        expect(page.locator(".visa-grid")).to_be_visible(timeout=60000)
        # Existing routes can answer before Render finishes the new deploy.
        # Check the exact content edition through the anonymous receipt.
        for attempt in range(30):
            coverage = page.request.get(ORIGIN + "/api/visa-directory", timeout=20000)
            if coverage.ok:
                data = coverage.json()
                hk = next(d for d in data["destinations"] if d["code"] == "HK")
                vn = next(d for d in data["destinations"] if d["code"] == "VN")
                if (data["verified"] >= 5 and any(s["id"] == "hk-fees-en" for s in hk["sources"])
                        and any(s["id"] == "vn-evisa-information" for s in vn["sources"])):
                    break
            time.sleep(10)
        else:
            raise AssertionError("New visa content edition did not deploy")
        page.reload(wait_until="domcontentloaded")
        expect(page.locator(".visa-guest")).to_be_visible()
        assert page.locator('input[type="password"]').count() == 0
        expect(page.locator('.visa-grid li')).to_have_count(250)
        page.get_by_role('searchbox').fill("Hong Kong")
        page.locator('.visa-filter button[type="submit"]').click()
        page.locator('a[href="/boards/visas/HK"]').click()
        expect(page.locator('a[href*="immd.gov.hk"]').first).to_be_visible()
        expect(page.locator('a[href*="/eng/services/fee-tables/"]').first).to_be_visible()
        page.locator('select[name="lang"]').select_option("vi")
        page.locator('.visa-language button').click()
        expect(page.locator("html")).to_have_attribute("lang", "vi")
        expect(page.get_by_role("heading", level=1)).to_contain_text("Hướng dẫn thị thực")
        page.locator('a[href="/?country=HK"]').click()
        expect(page.locator('a[href="/boards/visas/HK"]')).to_be_visible(timeout=60000)
        expect(page.locator('header a[href="/boards/visas"]')).to_be_visible()
        page.locator('a[href="/boards/visas/HK"]').click()
        expect(page.locator("html")).to_have_attribute("lang", "vi")
        page.locator('a[href="/boards/visas/updates?country=HK"]').click()
        expect(page.get_by_role("heading", level=1)).to_contain_text("Cập nhật thị thực")
        assert ET.fromstring(page.request.get(ORIGIN + "/visa-updates.atom?country=HK").body()).tag.endswith("feed")
        page.goto(ORIGIN + "/boards/visas/GB", wait_until="domcontentloaded")
        expect(page.locator('a[href*="gov.uk/check-uk-visa"]').first).to_be_visible()
        expect(page.locator('a[href="/terms"]').first).to_be_visible()
        page.goto(ORIGIN + "/boards/visas/VN", wait_until="domcontentloaded")
        expect(page.get_by_role("heading", level=1)).to_contain_text("Việt Nam")
        expect(page.locator('a[href*="470855-1793261114"]').first).to_be_visible()
        expect(page.locator(".visa-guest")).to_contain_text("Không cần tài khoản")
        expect(page.locator('a[href*="evisa.xuatnhapcanh.gov.vn"]').first).to_be_visible()
        for code, authority in (("NZ", "immigration.govt.nz"), ("AU", "immi.homeaffairs.gov.au")):
            page.goto(ORIGIN + "/boards/visas/" + code, wait_until="domcontentloaded")
            expect(page.locator(f'a[href*="{authority}"]').first).to_be_visible()
            expect(page.locator("html")).to_have_attribute("lang", "vi")
            expect(page.locator(".visa-guest")).to_contain_text("Không cần tài khoản")
        print("LIVE APPLICANT PATH: guest directory, agreement, search, GB/HK/VN/NZ/AU guides, language persistence, header/vacancy links and filtered Atom passed", flush=True)
        # Independent production checker, not a synthetic test injection.
        for attempt in range(36):
            response = page.request.get(ORIGIN + "/api/visa-directory", timeout=20000)
            assert response.ok, response.status
            data = response.json()
            reviewed = [d for d in data["destinations"] if d["verified"]]
            if all(s.get("last_attempt") for d in reviewed for s in d["sources"]):
                break
            time.sleep(10)
        assert data["total"] == 250
        assert data["verified"] >= 5
        print("PRODUCTION VISA COVERAGE", json.dumps({
            "total": data["total"], "verified": data["verified"], "published": data["published"],
            "sources": [{"code": d["code"], "status": d["status"], "last_success": d["last_success"],
                         "sources": [{"id": s["id"], "status": s.get("status", "never"),
                                      "last_success": s.get("last_success"),
                                      "last_attempt": s.get("last_attempt"), "error": s.get("error")}
                                     for s in d["sources"]]} for d in reviewed]}, ensure_ascii=False), flush=True)
        assert all(s.get("last_attempt") for d in reviewed for s in d["sources"]), "Scheduled run incomplete"
        assert all(d["last_success"] for d in reviewed), "One or more official sources could not be checked"
        context.close()


if __name__ == "__main__":
    main()
