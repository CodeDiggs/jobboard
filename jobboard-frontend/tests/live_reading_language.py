"""Read-only, bounded smoke check of the public production language selector."""
import hashlib
import json
import re
from time import sleep
from urllib.request import Request, urlopen
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1] / "src" / "i18n"
ORIGIN = "https://ijoboard.com"


def read_public(request):
    # A deploy or upstream restart may briefly interrupt a read. Repeat the
    # same request and report the status. Other failures stay visible.
    for attempt in range(3):
        response = request()
        if response.status not in (502, 503, 504) or attempt == 2:
            return response
        print(f"LIVE transient HTTP {response.status} at {response.url}; retrying", flush=True)
        sleep(5 * (attempt + 1))


def open_page(page, url):
    response = read_public(lambda: page.goto(url, wait_until="domcontentloaded", timeout=60000))
    assert response.ok, f"{url}: HTTP {response.status}"


def open_detail(page, card, matches):
    def click(control):
        with page.expect_response(matches, timeout=120000) as pending:
            control.click()
        return pending.value

    response = click(card.get_by_role("button", name="Xem chi tiết"))
    if response.status in (502, 503, 504):
        print(f"LIVE detail HTTP {response.status} at {response.url}; using the dialog retry", flush=True)
        sleep(5)
        response = click(page.get_by_role("dialog").get_by_role("button", name="Thử lại", exact=True))
    assert response.ok, f"{response.url}: HTTP {response.status}"
    return response


def publisher_check(data):
    # A single read from the official public JobSearch endpoint for the exact
    # selected Swedish vacancy, not a crawl of the publisher.
    url = data.get("apply_url") or ""
    match = re.fullmatch(r"https://arbetsformedlingen\.se/platsbanken/annonser/([0-9]+)", url)
    if data.get("source") != "platsbanken" or not match:
        return {"status": "no supported direct publisher comparison"}
    try:
        request = Request("https://jobsearch.api.jobtechdev.se/ad/" + match[1],
                          headers={"Accept": "application/json", "User-Agent": "iJobBoard translation QA (support@ijoboard.com)"})
        with urlopen(request, timeout=25) as response:
            original = json.load(response)
    except (OSError, ValueError) as error:
        return {"status": "publisher unavailable", "reason": type(error).__name__, "publisher_id": match[1]}
    same = {
        "title": (original.get("headline") or "").strip() == data.get("title"),
        "description": (original.get("description") or {}).get("text") == data.get("description"),
        "salary": (original.get("salary_description") or None) == data.get("salary_text"),
    }
    return {"status": "matched" if all(same.values()) else "source differs or has changed",
            "publisher_id": match[1], "fields": same}


def check_market(page, country, expected_source):
    # Limit production translation requests to one page and one detail per market.
    open_page(page, ORIGIN)
    search = page.locator(".country-search input")
    expect(search).to_be_visible(timeout=60000)
    search.fill(country)
    with page.expect_response(lambda r: "/api/jobs?" in r.url and "country=" + country in r.url and "lang=vi" in r.url,
                              timeout=120000) as pending:
        page.locator('a.country-card[href*="country=' + country + '"]').click(timeout=60000)
    response = pending.value
    assert response.ok, f"Market {country} response: {response.status}"
    rows = response.json().get("jobs", [])
    selected = next(((index, row) for index, row in enumerate(rows) if row.get("source") == expected_source), None)
    if selected is None:
        print("LIVE MARKET SKIPPED:", country, "no expected source on first page", flush=True)
        return
    index, row = selected
    card = page.locator(".job-grid article.job-card").nth(index)
    expect(card).to_be_visible(timeout=90000)
    expect(card.locator(".job-title")).to_have_text((row.get("translation") or {}).get("fields", {}).get("title", row["title"]), timeout=90000)
    title = card.locator(".job-title").inner_text()
    pay = card.locator(".pay")
    card_pay = pay.inner_text() if pay.count() else None
    response = open_detail(page, card, lambda r: f"/api/jobs/{row['id']}?" in r.url and "lang=vi" in r.url)
    data = response.json()
    dialog = page.get_by_role("dialog")
    if data.get("description"):
        expect(dialog.locator(".description")).to_be_visible(timeout=90000)
    translation = data.get("translation") or {}
    heading = dialog.get_by_role("heading", level=2).inner_text()
    details_pay = dialog.locator(".job-facts dt").filter(has_text=re.compile("^Lương$")).locator("xpath=following-sibling::dd[1]")
    detail_pay = details_pay.inner_text() if details_pay.count() else None
    displayed_description = dialog.locator(".description").inner_text() if dialog.locator(".description").count() else None
    original_button = dialog.get_by_role("button", name="Xem bản gốc", exact=True)
    original_verified = False
    if original_button.count():
        original_button.click()
        expect(dialog.get_by_role("heading", level=2)).to_have_text(data["title"])
        if data.get("salary_text"):
            expect(details_pay).to_have_text(data["salary_text"])
        if data.get("description"):
            expect(dialog.locator(".description")).to_have_text(data["description"])
        original_verified = True
        dialog.get_by_role("button", name="Xem bản dịch", exact=True).click()
    print("LIVE MARKET:", json.dumps({
        "country": country, "source": data.get("source"), "id": data.get("id"), "apply_url": data.get("apply_url"),
        "title_original": data.get("title"), "title_card": title, "title_detail": heading,
        "pay_original": data.get("salary_text"), "pay_card": card_pay, "pay_detail": detail_pay,
        "missing": translation.get("missing"), "description_present": bool(data.get("description")),
        "description_changed": displayed_description != data.get("description") if displayed_description else False,
        "original_toggle_verified": original_verified, "publisher": publisher_check(data),
    }, ensure_ascii=False), flush=True)
    assert title == heading, f"{country} card and detail title differ"
    assert card_pay == detail_pay, f"{country} card and detail pay differ"
    dialog.get_by_role("button", name="Đóng", exact=True).click()
    expect(page.locator("select.language-choice")).to_have_value("vi", timeout=60000)


def check_previously_audited_ids(page):
    # Revisit exact previously observed listings, rather than assuming the
    # first job in a continually refreshed country result is the same vacancy.
    examples = (
        (145454, "Röntgensjuksköterska – uppdrag i Hallands län", "vi",
         "Kỹ thuật viên chẩn đoán hình ảnh · Đợt công tác tại tỉnh Halland"),
        (141442, "《12/10艋舺站小徵》日班／夜班 保全員 (百貨)", "vi",
         "Nhân viên bảo vệ · Ca ngày/ca đêm · Cửa hàng bách hóa · Buổi tuyển dụng ngày 12/10 (tháng/ngày) tại Trạm dịch vụ việc làm Bangka"),
        (145463, "Scientist - Asphalt Applications", "vi",
         "Nhà khoa học nghiên cứu về ứng dụng vật liệu asphalt"),
        (145635, "HR Business Partner", "vi", "Chuyên viên đối tác nhân sự (HRBP)"),
        (36402, "Mécanicien PL - SDIS de La Réunion", "vi", "Thợ sửa xe hạng nặng · SDIS de La Réunion"),
        (36402, "Mécanicien PL - SDIS de La Réunion", "zh-Hans", "重型车辆维修技师 · SDIS de La Réunion"),
        (151302, "Gymnasielärare i svenska", "vi", "Giáo viên môn tiếng Thụy Điển ở bậc THPT"),
        (150980, "成本會計（台北）", "vi", "Kế toán chi phí · Đài Bắc"),
        (157454, "EEAS Vacancy: Funded traineeship for young graduates at the EU Delegation to CUBA - Political, Press and Information Section",
         "vi", "Thông báo tuyển dụng của EEAS: Chương trình thực tập có tài trợ dành cho người mới tốt nghiệp – Phái đoàn Liên minh châu Âu tại Cuba (Ban Chính trị, Báo chí và Thông tin)"),
        (139383, "KPCN Aspirant Agenten", "vi", "Học viên cảnh sát · KPCN"),
        (145641, "Lean Engineer – Automotive", "vi", "Kỹ sư cải tiến quy trình theo phương pháp Lean · Ngành ô tô"),
    )
    failures = []
    for job_id, original, language, expected in examples:
        response = read_public(lambda: page.request.get(f"{ORIGIN}/api/jobs/{job_id}?lang={language}", timeout=120000))
        if response.status == 404:
            print("LIVE RECHECK EXPIRED:", job_id, flush=True)
            continue
        assert response.ok, f"Recheck {job_id}: {response.status}"
        row = response.json()
        if row.get("title") != original:
            print("LIVE RECHECK SOURCE CHANGED:", job_id, flush=True)
            continue
        translation = row.get("translation") or {}
        fields = translation.get("fields") or {}
        actual = fields.get("title", row["title"])
        print("LIVE EXACT RECHECK:", json.dumps({
            "id": job_id, "language": language, "title": actual,
            "expected": expected, "title_matches": actual == expected,
            "missing": translation.get("missing"), "description_ranges": len(translation.get("original_description_ranges") or []),
            "original_description_characters": len(row.get("description") or ""),
            "untranslated_characters": sum(b - a for a, b in translation.get("original_description_ranges") or [])
                if translation.get("original_description_ranges") else
                len(row.get("description") or "") if "description" in (translation.get("missing") or []) else 0,
            "description_sha256": hashlib.sha256((row.get("description") or "").encode()).hexdigest(),
            "publisher": publisher_check(row)
        }, ensure_ascii=False), flush=True)
        # The previous reviewed rules are already deployed. A successful
        # HTTP response alone is not proof that a known translation is fixed.
        if actual != expected:
            failures.append((job_id, language, actual))
        if job_id == 145463 and "description" in (translation.get("missing") or []):
            # One repeat request measures whether accepted partial work survives
            # a retry. Do not print or persist the employer's description.
            repeat = read_public(lambda: page.request.get(f"{ORIGIN}/api/jobs/{job_id}?lang={language}", timeout=120000))
            if repeat.ok:
                again = repeat.json()
                next_translation = again.get("translation") or {}
                ranges = next_translation.get("original_description_ranges") or []
                print("LIVE REPEAT COVERAGE:", json.dumps({
                    "id": job_id, "same_original": row.get("description") == again.get("description"),
                    "missing": next_translation.get("missing"),
                    "untranslated_characters": sum(b-a for a,b in ranges) if ranges else
                        len(again.get("description") or "") if "description" in (next_translation.get("missing") or []) else 0,
                }, ensure_ascii=False), flush=True)
    assert not failures, f"Previously deployed title corrections regressed: {failures}"


def check_publisher_language_notice(page, catalogs):
    # Verify the actual live host and the configured external frame language.
    # Do not download or alter the publisher's restricted vacancy text.
    page.route("https://humanitairejobs.org/widget/**", lambda route: route.abort())
    try:
        open_page(page, ORIGIN + "/?country=KM")
        picker = page.locator("select.language-choice")
        for language in ("vi", "zh-Hans"):
            picker.select_option(language)
            catalog = catalogs[language]
            interface_name = page.evaluate("lang => new Intl.DisplayNames(lang, {type: 'language'}).of('en')", language)
            notice = page.get_by_test_id("publisher-original-language")
            expect(notice).to_contain_text(catalog["Publisher interface language: {language}."].replace("{language}", interface_name), timeout=60000)
            expect(notice).to_contain_text(catalog["This collection is supplied by the publisher. Listing text may be in its original language."])
            expect(page.locator('iframe.publisher-widget[src*="humanitairejobs.org"]')).to_have_attribute("src", re.compile(r"langue=en"))
            print("LIVE COMOROS ORIGINAL-LANGUAGE NOTICE:", language, notice.inner_text(), flush=True)
    finally:
        page.unroute("https://humanitairejobs.org/widget/**")


def main():
    languages = json.loads((ROOT / "languages.json").read_text(encoding="utf-8"))
    catalogs = {code: {} if code == "en" else json.loads(
        (ROOT / "messages" / (code + ".json")).read_text(encoding="utf-8")) for code in languages}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context(locale="en-US", viewport={"width": 390, "height": 844})
        try:
            page = context.new_page()
            open_page(page, ORIGIN)
            if page.locator('form[action="/agreement"]').count():
                # A fresh, anonymous test browser only accepts our reviewed production edition.
                terms_dir = ROOT.parents[2] / "backend/data/visitor_terms/2026-12-08"
                texts = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in terms_dir.glob("*.json")}
                edition = "2026-12-08." + hashlib.sha256(json.dumps(texts, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
                assert page.locator('input[name="edition"]').input_value() == edition
                page.get_by_role("checkbox").check()
                with page.expect_response(lambda r: r.request.method == "POST" and r.url == ORIGIN + "/agreement") as receipt:
                    page.locator('button[value="accept"]').click()
                assert receipt.value.status == 303, f"Agreement submission: HTTP {receipt.value.status}"
                open_page(page, ORIGIN)
            picker = page.locator("select.language-choice")
            expect(picker).to_be_visible(timeout=60000)
            assert set(picker.locator("option").evaluate_all("options => options.map(option => option.value)")) == {"auto", *languages}
            for code in languages:
                picker.select_option(code)
                expect(page.locator("html")).to_have_attribute("lang", code)
                heading = catalogs[code].get("International Job Board", "International Job Board")
                expect(page.get_by_role("heading", name=heading, exact=True)).to_be_visible()
                tr = lambda message: catalogs[code].get(message, message)
                expect(page.get_by_role("searchbox", name=tr("Find a country or territory"))).to_be_visible(timeout=60000)
                expect(page.get_by_role("group", name=tr("Job filters"))).to_be_visible()
                # Read-only form inspection; never submit credentials on production.
                login = page.locator("header").get_by_role("button", name=tr("Log in"), exact=True)
                if login.count():
                    login.click()
                    dialog = page.get_by_role("dialog")
                    expect(dialog.get_by_label(tr("Email"), exact=True)).to_be_visible()
                    expect(dialog.get_by_label(tr("Password"), exact=True)).to_be_visible()
                    dialog.get_by_role("button", name=tr("Close"), exact=True).click()
                    print("LIVE login form:", code, flush=True)
                print("LIVE selector/home/search/filters:", code, flush=True)
            picker.select_option("vi")
            page.reload(wait_until="domcontentloaded", timeout=60000)
            expect(picker).to_have_value("vi", timeout=60000)
            expect(page.locator("html")).to_have_attribute("lang", "vi")
            print("LIVE manual Vietnamese persisted after reload", flush=True)
            search = page.locator(".country-search input")
            expect(search).to_be_visible(timeout=60000)
            search.fill("CZ")
            page.locator('a.country-card[href*="country=CZ"]').click(timeout=60000)
            expect(picker).to_have_value("vi")
            card = page.locator("article.job-card").first
            expect(card).to_be_visible(timeout=90000)
            title = card.locator(".job-title").inner_text()
            pay = card.locator(".pay")
            card_pay = pay.inner_text() if pay.count() else None
            response = open_detail(page, card, lambda r: "/api/jobs/" in r.url and "lang=vi" in r.url)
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
            dialog.get_by_role("button", name="Đóng", exact=True).click()
            check_market(page, "SE", "platsbanken")
            check_market(page, "TW", "taiwanjobs")
            check_previously_audited_ids(page)
            check_publisher_language_notice(page, catalogs)
        finally:
            context.close()
            browser.close()


if __name__ == "__main__":
    main()
