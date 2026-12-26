"""Browser regression for one language choice across markets. Build the frontend before running."""
import json
import os
import re
from urllib.parse import urlencode
from pathlib import Path
import sys
import tempfile
from threading import Thread
from time import time_ns
from unittest.mock import patch

from cryptography.fernet import Fernet
from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from extensions import db
from utils.countries import COUNTRIES
from models import Job, JobOrigin, SourceRefresh
from render_app import create_web_app
from utils import listing_translation

# Deterministic provider responses exercise real navigation, original controls, and database/HTTP paths.
TERMS = {
    "Mechanik motorových vozidel": "汽车维修技师",
    "Servisní technik": "服务技术员",
    "Juruteknik penyelenggaraan kilang": "工厂维修技术员",
    "Vacancy Notice: Fleet Coordinator": "招聘启事：车队协调员",
    "Praxe alespoň 3 roky.": "至少需要3年工作经验。",
}
SWEDISH_DESCRIPTION = "🙂 Intro. Unfortunately, we cannot assist with relocation or visa sponsorship.\n\nOther conditions."
CARE_SENTENCE = "På kvällen prövar vi lågaffektivt bemötande."
QUALIFICATION_SUBJECT = "Erfarenhet av service på robotcell 7"
QUALIFICATION_TEXT = "🚗 Körkort B är ett krav. " + QUALIFICATION_SUBJECT + " är meriterande, men inget krav."
FITTER_TITLE = "Erfaren elmontör för en ny verkstad"
FILLING_DUTY = "PLNĚNÍ nádob – SKLADNÍK/CE, 350 PLN, oprávnění C/CE."


def provider(batch, target):
    if target != "zh-Hans":
        return {text: text for text in batch}
    return {text: TERMS[text] for text in batch if text in TERMS}


def exercise_visitor_agreement(browser, origin, width):
    context = browser.new_context(locale="en-US", viewport={"width": width, "height": 740})
    page = context.new_page()
    requested = []
    page.on("request", lambda req: requested.append(req.url))
    target = origin + "/?country=CZ"
    try:
        # Guests browse first. The footer states the Terms, and signup is the click-through.
        page.goto(target)
        expect(page.get_by_text("Using this site means you accept the Terms of Use.")).to_be_visible()
        assert context.request.get(origin + "/api/jobs?country=CZ&page=1").ok
        # The explicit acceptance page itself calls no API.
        page.close()
        requested.clear()
        page = context.new_page()
        page.on("request", lambda req: requested.append(req.url))
        page.goto(origin + "/agreement?" + urlencode({"next": "/?country=CZ"}))
        dialog = page.get_by_role("dialog")
        expect(dialog.get_by_role("heading", level=1)).to_have_text("Terms of Use and Liability")
        expect(page.get_by_role("checkbox")).not_to_be_checked()
        page.keyboard.press("Escape")
        expect(dialog).to_be_visible()
        dialog.locator('button[value="accept"]').click()
        expect(page.get_by_role("checkbox")).to_be_focused()
        assert all(url.startswith(origin + "/") and "/api/" not in url for url in requested)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        dialog.locator('button[value="decline"]').click()
        expect(page.get_by_role("heading", name="You declined the agreement")).to_be_visible()
        assert context.request.post(origin + "/api/placements").status == 428
        page.get_by_role("link", name="Review the agreement").click()
        page.locator("details.languages summary").click()
        page.get_by_role("link", name="Tiếng Việt").click()
        expect(page.locator("html")).to_have_attribute("lang", "vi")
        page.locator("#full-terms summary").click()
        expect(page.get_by_role("heading", name="Dành cho doanh nghiệp đăng tin")).to_be_visible()
        page.get_by_role("checkbox").focus()
        page.keyboard.press("Space")
        page.keyboard.press("Tab")
        page.keyboard.press("Enter")
        expect(page).to_have_url(target)
        expect(page.locator("html")).to_have_attribute("lang", "vi")
        expect(page.locator("footer a[href='/terms']")).to_be_visible()
        page.reload()
        expect(page.locator("footer a[href='/terms']")).to_be_visible()
        page.locator("footer a[href='/terms']").click()
        expect(page.locator("#full-terms")).to_have_attribute("open", "")
        assert not page.get_by_role("checkbox").count()
        assert context.request.get(origin + "/api/jobs?country=CZ&page=1").ok
    finally:
        context.close()
    print("Passed visitor agreement, decline and deep-link return at width", width, flush=True)


def agreed_context(browser, origin, **options):
    context = browser.new_context(**options)
    terms = context.request.get(origin + "/terms?format=json").json()
    result = context.request.post(origin + "/agreement", data={
        "decision": "accept", "agree": True, "lang": terms["language"],
        "edition": terms["edition"], "challenge": terms["challenge"],
    })
    assert result.ok, result.status
    return context


def exercise(browser, origin, width):
    context = agreed_context(browser, origin, viewport={"width": width, "height": 850}, locale="en-US")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(origin)
        page.get_by_role("combobox", name="Reading language").select_option("zh-Hans")
        expect(page.get_by_role("heading", name="国际招聘网站")).to_be_visible()
        search = page.locator(".country-search input")
        search.fill("捷克")
        page.locator('a.country-card[href*="country=CZ"]').click()
        first = page.locator("article.job-card").filter(has=page.get_by_role("button", name="汽车维修技师"))
        first.get_by_role("button", name="查看原文").click()
        first = page.locator("article.job-card").filter(has=page.get_by_role("button", name="Mechanik motorových vozidel"))
        expect(page.get_by_role("button", name="服务技术员")).to_be_visible()
        first.get_by_role("button", name="查看详情").click()
        dialog = page.get_by_role("dialog")
        expect(dialog.get_by_text("Praxe alespoň 3 roky.")).to_be_visible()
        dialog.get_by_role("button", name="查看译文").click()
        expect(dialog.get_by_text("至少需要3年工作经验。")).to_be_visible()
        expect(dialog.get_by_role("link", name="前往原网站申请")).to_have_attribute("href", "https://example.org/apply")
        dialog.get_by_role("button", name="关闭").click()
        expect(page.get_by_role("button", name="汽车维修技师")).to_be_visible()
        page.get_by_role("button", name="国家", exact=True).click()
        search.fill("马来西亚")
        page.locator('a.country-card[href*="country=MY"]').click()
        expect(page.get_by_role("button", name="工厂维修技术员")).to_be_visible()
        page.get_by_role("button", name="招聘启事：车队协调员").click()
        notice = page.get_by_role("dialog")
        expect(notice.get_by_text("请查看发布方的原始招聘公告，了解职位描述。")).to_be_visible()
        expect(notice.get_by_role("link", name="前往原网站申请")).to_have_attribute("href", "https://example.org/publisher/4")
        notice.get_by_role("button", name="关闭").click()
        page.reload()
        expect(page.get_by_role("combobox", name="阅读语言")).to_have_value("zh-Hans")
        expect(page.get_by_role("button", name="工厂维修技术员")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "horizontal overflow"
        page.goto(origin + "/?view=employer")
        expect(page.get_by_role("heading", name="雇主和广告主专区")).to_be_visible()
        expect(page.get_by_text("可接收求职申请并下载简历的职位广告。")).to_be_visible()
        page.goto(origin + "/boards/poland/solid-jobs")
        expect(page.locator("html")).to_have_attribute("lang", "zh-Hans")
        assert not errors, errors
    finally:
        context.close()


def exercise_all_reading_languages(browser, origin):
    expected = {
        "en": ("Vacancy Notice: Driver", "TWD 196 hourly"),
        "cs": ("Volné místo: Řidič", "TWD 196 za hodinu"),
        "de": ("Stellenausschreibung: Fahrer", "TWD 196 pro Stunde"),
        "es": ("Oferta de empleo: Conductor", "TWD 196 por hora"),
        "fr": ("Offre d’emploi : Chauffeur", "TWD 196 par heure"),
        "ms": ("Jawatan kosong: Pemandu", "TWD 196 sejam"),
        "vi": ("Thông báo tuyển dụng: Tài xế", "196 TWD mỗi giờ"),
        "ja": ("募集職種：運転手", "時給 TWD 196"),
        "zh-Hans": ("招聘启事：司机", "每小时 TWD 196"),
        "zh-Hant": ("徵才公告：司機", "每小時 TWD 196"),
    }
    context = agreed_context(browser, origin, locale="en-US")
    try:
        page = context.new_page()
        page.goto(origin + "/?country=TW")
        picker = page.locator("select.language-choice")
        assert set(picker.locator("option").evaluate_all("options => options.map(option => option.value)")) == {"auto", *expected}
        for lang, (title, salary) in expected.items():
            catalog = {} if lang == "en" else json.loads(
                (ROOT / "jobboard-frontend" / "src" / "i18n" / "messages" / (lang + ".json")).read_text(encoding="utf-8"))
            localize = lambda message: catalog.get(message, message)
            picker.select_option(lang)
            expect(page.locator("html")).to_have_attribute("lang", lang)
            page.goto(origin)
            expect(picker).to_have_value(lang)
            expect(page.get_by_role("heading", name=localize("International Job Board"))).to_be_visible()
            expect(page.get_by_role("group", name=localize("Job filters"))).to_be_visible()
            search = page.get_by_role("searchbox", name=localize("Find a country or territory"))
            expect(search).to_have_attribute("placeholder", localize("Enter a name or country code"))
            search.fill("TW")
            page.locator('a.country-card[href*="country=TW"]').click()
            expect(page.locator('select[name="visa"] option[value="sponsored"]')).to_have_text(localize("Visa sponsorship offered"))
            card = page.locator("article.job-card")
            expect(card.get_by_role("button", name=title)).to_be_visible()
            expect(card.locator(".pay")).to_have_text(salary)
            if lang == "zh-Hans":
                expect(card.get_by_text("已核对的译文")).to_be_visible()
            card.get_by_role("button", name=title, exact=True).click()
            dialog = page.get_by_role("dialog")
            expect(dialog.get_by_role("heading", name=title, exact=True)).to_be_visible()
            expect(dialog.get_by_text(salary, exact=True)).to_be_visible()
            expected_description = ("Contract type: fixed term" if lang == "en" else
                                    localize("Contract type: {value}").format(value=localize("Fixed-term")))
            expect(dialog.locator(".description")).to_have_text(expected_description)
            expect(dialog.get_by_role("link", name=localize("Apply on original site"))).to_have_attribute(
                "href", "https://example.org/publisher/5")
            dialog.get_by_role("button", name=localize("Show original")).click()
            expect(dialog.locator(".description")).to_have_text("Contract type: fixed term")
            expect(dialog.get_by_text("TWD 196 時薪", exact=True)).to_be_visible()
            dialog.get_by_role("button", name=localize("Show translation")).click()
            expect(dialog.locator(".description")).to_have_text(expected_description)
            dialog.get_by_role("button", name=localize("Close"), exact=True).click()
            page.reload()
            expect(picker).to_have_value(lang)
            expect(page.get_by_role("button", name=title, exact=True)).to_be_visible()
        print("Passed navigation, search, filters, card and detail, hourly pay, originals and reload in all ten reading languages", flush=True)
    finally:
        context.close()


def exercise_populated_directory(browser, origin):
    for width in (1280, 390):
        context = agreed_context(browser, origin, locale="en-US", viewport={"width": width, "height": 850})
        try:
            page = context.new_page()
            def directory(route):
                rows = [{"code": code, "name": COUNTRIES[code].name, "aliases": [code], "count": count,
                         "boards": boards, "available_collection": credit, "has_domestic_source": False}
                        for code, count, boards, credit in (
                            ("GH", 0, [], "unvacancies.org"), ("BZ", 0, [], "Work in Belize"),
                            ("UG", 1, [], None), ("GL", 0, [], None),
                            ("IR", 0, [{"name": "Humanitaires Jobs", "url": "https://humanitairejobs.org/en/country/iran/"}], None))]
                if "visa=" in route.request.url:
                    for row in rows:
                        row.update(count=0, available_collection=None)
                route.fulfill(json=rows)
            page.route("**/api/countries?view=directory*", directory)
            page.goto(origin)
            cards = page.locator("a.country-card")
            expect(cards).to_have_count(3)
            expect(cards.filter(has_text="Work in Belize")).to_have_count(1)
            expect(cards.filter(has_text="unvacancies.org")).to_have_count(1)
            if width == 390:
                page.get_by_role("button", name="Locations").click()
            menu = page.get_by_role("navigation", name="Locations").filter(visible=True)
            expect(menu.get_by_role("link")).to_have_count(3)
            if width == 390:
                page.get_by_role("button", name="Close locations").click()
            page.locator(".country-search input").fill("Greenland")
            expect(cards).to_have_count(0)
            page.get_by_role("button", name="Clear filters").last.click()
            expect(cards).to_have_count(3)
            page.locator('select[name="visa"]').select_option("sponsored")
            expect(cards).to_have_count(0)
        finally:
            context.close()
    print("Passed populated-country navigation, search, reset and benefits on desktop and mobile", flush=True)


def exercise_vietnamese(browser, origin):
    context = agreed_context(browser, origin, locale="vi-VN", viewport={"width": 390, "height": 844})
    try:
        page = context.new_page()
        page.goto(origin)
        expect(page.locator("html")).to_have_attribute("lang", "vi")
        search = page.locator(".country-search input")
        for query, expected in (("duc", "DE"), ("an do", "IN"), ("dai loan", "TW"), ("Mỹ", "US"),
                                ("MY", "MY"), ("Áo", "AT"), ("AO", "AO"), ("thuỵ điển", "SE")):
            search.fill(query)
            expect(page.locator('a.country-card[href*="country=' + expected + '"]')).to_be_visible()
            if query in ("Mỹ", "MY", "Áo", "AO"):
                expect(page.locator("a.country-card")).to_have_count(1)
        search.fill("Séc")
        page.locator('a.country-card[href*="country=CZ"]').click()
        card = page.locator("article.job-card").filter(has=page.get_by_role("button", name="Nhân viên kho"))
        expect(card.locator(".pay")).to_have_text("40.000 – 55.000 CZK mỗi tháng")
        card.get_by_role("button", name="Xem bản gốc").click()
        original = page.locator("article.job-card").filter(has=page.get_by_role("button", name="Skladník/skladnice"))
        expect(original.locator(".pay")).to_have_text("CZK 40,000 – 55,000 monthly")
        expect(page.locator('select[name="visa"] option[value="sponsored"]')).to_have_text("Nhà tuyển dụng có bảo lãnh thị thực")
        page.goto(origin + "/?country=SE")
        page.get_by_role("button", name="Kỹ sư thí nghiệm hệ thống điện và tự động hóa trạm biến áp").click()
        description = page.get_by_role("dialog").locator(".description")
        expect(description).to_contain_text("Ngôn ngữ: tiếng Thụy Điển và tiếng Anh")
        expect(description).to_contain_text("làm trực tiếp tại cơ sở, không có chế độ làm việc từ xa")
        expect(description).to_contain_text("ít nhất 4 năm")
        page.get_by_role("dialog").get_by_role("button", name="Xem bản gốc").click()
        expect(description).to_contain_text("Språk: Svenska och engelska")
        expect(page.locator("select.language-choice")).to_have_value("auto")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        print("Passed Vietnamese country searches, currency, visa filters, job requirements and originals at 390px", flush=True)
    finally:
        context.close()


def exercise_slow_listing_refresh(browser, origin):
    context = agreed_context(browser, origin, locale="en-US")
    try:
        page = context.new_page()
        page.add_init_script("""
            window.EventSource = class {
                constructor() { window.testStream = this; }
                close() {}
            };
            const fetchFromSite = window.fetch.bind(window);
            window.jobReads = [];
            window.fetch = async (input, init) => {
                const url = new URL(input, location.href);
                if (url.pathname !== "/api/jobs") return fetchFromSite(input, init);
                const first = window.jobReads.length === 0;
                await new Promise(release => window.jobReads.push({release, signal: init.signal}));
                const jobs = first ? [{id: 301, title: "Fixture vacancy", country: "Czechia"}] : [];
                return Response.json({jobs, total: jobs.length, page: 1, pages: 1});
            };
        """)
        page.route("**/api/listing-version", lambda route: route.fulfill(json={"revision": "ready"}))
        page.goto(origin)
        page.locator('a.country-card[href*="country=CZ"]').click()
        page.wait_for_function("window.jobReads.length > 0")
        for revision in ("one", "two", "three"):
            page.evaluate("""async revision => {
                window.testStream.onmessage({data: revision});
                await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
            }""", revision)
        assert page.evaluate("window.jobReads.length === 1 && !window.jobReads[0].signal.aborted")
        page.evaluate("window.jobReads[0].release()")
        page.wait_for_function("window.jobReads.length === 2")
        expect(page.get_by_role("heading", name="Fixture vacancy")).to_have_count(1)
        page.evaluate("window.jobReads[1].release()")
        expect(page.locator("article.job-card")).to_have_count(0)
        assert page.evaluate("window.jobReads.length") == 2
    finally:
        context.close()


def exercise_refresh_translation_progress(browser, origin):
    context = agreed_context(browser, origin, locale="zh-CN", viewport={"width": 1366, "height": 850})
    try:
        page = context.new_page()
        page.add_init_script("Object.defineProperty(window, 'Translator', {value: undefined}); Object.defineProperty(window, 'EventSource', {value: undefined});")
        version = ["first"]
        mode = ["complete"]
        def listing_version(route):
            route.fulfill(status=200, content_type="application/json", body=json.dumps({"revision": version[0]}))
        def page_response(route):
            response = route.fetch()
            data = response.json()
            for row in data["jobs"]:
                if row["id"] != 1:
                    continue
                if mode[0] != "complete":
                    row["translation"].update(fields={}, complete=False, missing=["title"], reviewed=False)
                if mode[0] == "changed":
                    row["title"] = "Changed publisher title"
                elif mode[0] == "new-policy":
                    row["translation"]["revision"] = "different-policy"
            route.fulfill(response=response, json=data)
        page.route("**/api/listing-version", listing_version)
        page.route("**/api/jobs?*", page_response)
        page.goto(origin + "/?country=CZ")
        card = page.locator("article.job-card").filter(has=page.get_by_role("button", name="汽车维修技师", exact=True))
        expect(card).to_be_visible()
        for state, expected in (("partial", "汽车维修技师"), ("new-policy", "Mechanik motorových vozidel"),
                                ("complete", "汽车维修技师"), ("changed", "Changed publisher title")):
            mode[0] = state
            version[0] = state
            with page.expect_response(lambda r: "/api/jobs?" in r.url, timeout=30000):
                page.evaluate("window.dispatchEvent(new Event('online'))")
            expect(page.get_by_role("button", name=expected, exact=True)).to_be_visible()
    finally:
        page.unroute_all(behavior="wait")
        context.close()
    print("Passed translation retention across listing refreshes and invalidation on changed originals or policy", flush=True)


def exercise_detail_carry(browser, origin):
    for updated in (False, True):
        context = agreed_context(browser, origin, locale="zh-CN")
        try:
            page = context.new_page()
            page.add_init_script("Object.defineProperty(window, 'Translator', { value: undefined });")
            def partial_detail(route):
                response = route.fetch()
                data = response.json()
                data['translation']['fields'].pop('title', None)
                data['translation'].update(complete=False, reviewed=False, missing=['title'])
                if updated:
                    data['title'] = 'Updated job title'
                route.fulfill(response=response, json=data)
            page.route("**/api/jobs/1?*", partial_detail)
            page.goto(origin + "/?country=CZ")
            page.get_by_role("button", name="汽车维修技师").click()
            dialog = page.get_by_role("dialog")
            expect(dialog.get_by_text("至少需要3年工作经验。")).to_be_visible()
            expect(dialog.get_by_role("heading", name="Updated job title" if updated else "汽车维修技师")).to_be_visible()
            if updated:
                expect(dialog.locator(".listing-language small")).to_contain_text("职位名称")
        finally:
            context.close()
    print("Passed summary-to-detail title carry and changed publisher title", flush=True)


def exercise_location_language(browser, origin):
    context = agreed_context(browser, origin, locale="en-US", extra_http_headers={"CF-IPCountry": "VN"},
                                  viewport={"width": 390, "height": 844})
    try:
        page = context.new_page()
        page.goto(origin + "/?country=CZ")
        picker = page.locator("select.language-choice")
        expect(picker.locator("option:checked")).to_have_text("Tự động (Tiếng Việt)")
        expect(page.get_by_role("button", name="Nhân viên kho")).to_be_visible()
        assert not any(cookie["name"] == "ijoboard.language" for cookie in context.cookies())
        # An explicit selection of the current automatic language also pins it while traveling.
        picker.select_option("vi")
        context.set_extra_http_headers({"CF-IPCountry": "JP"})
        page.goto(origin + "/?country=TW")
        expect(picker).to_have_value("vi")
        expect(page.get_by_role("button", name="Thông báo tuyển dụng: Tài xế")).to_be_visible()
        page.goto(origin + "/boards/technology/CL")
        expect(page.locator("html")).to_have_attribute("lang", "vi")
        page.locator("select[name=lang]").select_option("auto")
        expect(page.locator("html")).to_have_attribute("lang", "ja")
        page.goto(origin + "/?country=CZ")
        expect(picker.locator("option:checked")).to_have_text("自動（日本語）")
        picker.select_option("zh-Hans")
        expect(page.get_by_role("button", name="汽车维修技师")).to_be_visible()
        picker.select_option("auto")
        page.reload()
        expect(page.locator("html")).to_have_attribute("lang", "ja")
        expect(picker).to_have_value("auto")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        print("Passed automatic country language, manual override while traveling and reset on both interfaces", flush=True)
    finally:
        context.close()


def exercise_device_fallback(browser, origin):
    context = agreed_context(browser, origin, locale="zh-CN")
    try:
        page = context.new_page()
        # Test the installed-model branch on hosts without downloaded browser language packs.
        models = """
          Object.defineProperty(window, 'LanguageDetector', { configurable: true, value: {
            availability: async () => 'available',
            create: async () => ({ detect: async text => [{
              detectedLanguage: /^(På kvällen|Erfaren elmontör)/.test(text) ? 'sv' : text.startsWith('PLNĚNÍ') ? 'cs' :
                text.startsWith('Vacancy') || text.startsWith('🌱') ? 'en' : 'ms', confidence: 0.99
            }] })
          }});
          Object.defineProperty(window, 'Translator', { configurable: true, value: {
            availability: async () => 'available',
            create: async () => ({ translate: async text => terms[text] ?? text, destroy() {} })
          }});
        """
        device_terms = {**TERMS, "🙂 Intro.": "🙂 岗位介绍。", SWEDISH_DESCRIPTION: "我们无法提供签证担保。"}
        page.add_init_script("(() => { const terms = " + json.dumps(device_terms) + ";" + models + " })();")
        page.goto(origin + "/?country=MY")
        # Device translation starts when a card comes near the screen; the job search box sits above the list.
        page.locator(".job-grid").scroll_into_view_if_needed()
        expect(page.get_by_role("button", name="工厂维修技术员")).to_be_visible()
        expect(page.get_by_role("button", name="招聘启事：车队协调员")).to_be_visible()
        card = page.locator("article.job-card").filter(has=page.get_by_role("button", name="工厂维修技术员"))
        card.get_by_role("button", name="查看原文").click()
        expect(page.get_by_role("button", name="Juruteknik penyelenggaraan kilang")).to_be_visible()
        print("Passed installed-model fallback with simulated browser APIs", flush=True)
        page.goto(origin + "/?country=SE")
        page.locator("article.job-card").filter(has=page.get_by_role("button", name="厨师", exact=True)).get_by_role("button", name="查看详情").click()
        dialog = page.get_by_role("dialog")
        expect(dialog.locator(".listing-language small")).to_contain_text("以下内容仍含原文：职位描述")
        expect(dialog.locator(".description")).to_contain_text("🙂 岗位介绍。")
        expect(dialog.locator(".description")).to_contain_text("Other conditions.")
        expect(dialog.locator(".description")).to_contain_text("我们无法提供搬迁协助或签证担保")
        dialog.get_by_role("button", name="查看原文").click()
        expect(dialog.locator(".description")).to_have_text(SWEDISH_DESCRIPTION)
        print("Passed partial sponsorship translation and original with an installed browser model", flush=True)
        page.close()
        page = context.new_page()
        device_terms["Other conditions."] = "其他条件。"
        page.add_init_script("(() => { const terms = " + json.dumps(device_terms) + ";" + models + " })();")
        page.goto(origin + "/?country=SE")
        page.locator("article.job-card").filter(has=page.get_by_role("button", name="厨师", exact=True)).get_by_role("button", name="查看详情").click()
        dialog = page.get_by_role("dialog")
        expect(dialog.locator(".description")).to_have_text("🙂 岗位介绍。 很遗憾，我们无法提供搬迁协助或签证担保。\n\n其他条件。")
        expect(dialog.locator(".listing-language small")).to_have_text("机器翻译")
        print("Passed completion of independent original passages without replacing the checked visa condition", flush=True)
    finally:
        context.close()

    context = agreed_context(browser, origin, locale="vi-VN", viewport={"width": 390, "height": 844})
    try:
        page = context.new_page()
        role = "🌱 Orchard logistics coordinator"
        translated = "🌱 Điều phối viên hậu cần vườn cây"
        original_title = "Maternity cover – " + role
        rendered_title = translated + " · Thay người nghỉ thai sản"
        bad_care = "Buổi tối, chúng tôi áp dụng điều trị năm thấp."
        terms = {role: translated, CARE_SENTENCE: bad_care}
        page.add_init_script("(() => { const terms = " + json.dumps(terms) + ";" + models + " })();")
        page.goto(origin + "/?country=IE")
        card = page.locator("article.job-card").first
        card.scroll_into_view_if_needed()
        expect(card.get_by_role("button", name=rendered_title)).to_be_visible()
        expect(card.locator(".listing-language small")).to_have_text("Bản dịch máy")
        card.get_by_role("button", name=rendered_title).click()
        dialog = page.get_by_role("dialog")
        expect(dialog.get_by_role("heading", name=rendered_title)).to_be_visible()
        expect(dialog.locator(".description")).to_have_text("Loại hợp đồng: Có thời hạn")
        dialog.get_by_role("button", name="Xem bản gốc").click()
        expect(dialog.get_by_role("heading", name=original_title)).to_be_visible()
        expect(dialog.locator(".description")).to_have_text("Contract type: fixed term")
        print("Passed device translation of an unseen occupation with independently translated contract terms", flush=True)
        page.goto(origin + "/?country=SE&region=Uppsala")
        page.locator("article.job-card").first.get_by_role("button", name="Xem chi tiết").click()
        dialog = page.get_by_role("dialog")
        expect(dialog.locator(".description")).to_have_text(
            "Chúng tôi áp dụng phương pháp hướng dẫn có cấu trúc, dễ hiểu. " + CARE_SENTENCE)
        expect(dialog.locator(".listing-language small")).to_contain_text("Còn nguyên văn")
        expect(dialog.locator(".description")).not_to_contain_text(bad_care)
        dialog.get_by_role("button", name="Xem bản gốc").click()
        expect(dialog.locator(".description")).to_have_text("Vi arbetar med tydliggörande pedagogik. " + CARE_SENTENCE)
        dialog.get_by_role("button", name="Đóng").click()
        page = context.new_page()
        terms[CARE_SENTENCE] = "Buổi tối, chúng tôi thử cách ứng xử bình tĩnh để giảm căng thẳng."
        page.add_init_script("(() => { const terms = " + json.dumps(terms) + ";" + models + " })();")
        page.goto(origin + "/?country=SE&region=Uppsala")
        page.locator("article.job-card").first.get_by_role("button", name="Xem chi tiết").click()
        expect(page.get_by_role("dialog").locator(".description")).to_contain_text(terms[CARE_SENTENCE])
        expect(page.get_by_role("dialog").locator(".listing-language small")).to_have_text("Bản dịch máy")
        print("Passed browser rejection of a mistranslated care method and acceptance of a faithful alternative", flush=True)
        good_title = "Thợ lắp thiết bị điện có kinh nghiệm cho xưởng mới"
        good_body = "Chiết rót vào bình – nhân viên kho, 350 PLN, bằng lái hạng C/CE."
        for title, body, show_title, show_body in (
                ("Máy đo điện cho xưởng mới", good_body, FITTER_TITLE, good_body),
                (good_title, good_body.replace("PLN", "EUR"), good_title, FILLING_DUTY),
                (good_title, good_body.replace("C/CE", "CE"), good_title, FILLING_DUTY),
                (good_title, good_body, good_title, good_body)):
            page.close()
            page = context.new_page()
            terms = {FITTER_TITLE: title, FILLING_DUTY: body}
            page.add_init_script("(() => { const terms = " + json.dumps(terms) + ";" + models + " })();")
            page.goto(origin + "/?country=DK")
            card = page.locator("article.job-card").first
            card.scroll_into_view_if_needed()
            expect(card.locator(".job-title")).to_have_text(show_title)
            card.get_by_role("button", name="Xem chi tiết").click()
            dialog = page.get_by_role("dialog")
            expect(dialog.get_by_role("heading")).to_have_text(show_title)
            expect(dialog.locator(".description")).to_have_text(show_body)
            badge = dialog.locator(".listing-language small")
            if title == good_title and body == good_body:
                expect(badge).to_have_text("Bản dịch máy")
            else:
                expect(badge).to_contain_text("Còn nguyên văn")
            dialog.get_by_role("button", name="Xem bản gốc").click()
            expect(dialog.get_by_role("heading")).to_have_text(FITTER_TITLE)
            expect(dialog.locator(".description")).to_have_text(FILLING_DUTY)
        print("Passed electrical occupation meaning and real currency codes across mobile cards and details", flush=True)
    finally:
        context.close()
    context = agreed_context(browser, origin, locale="zh-TW")
    try:
        page = context.new_page()
        page.add_init_script("Object.defineProperty(window, 'Translator', { value: undefined });")
        page.goto(origin + "/?country=MY")
        expect(page.locator("html")).to_have_attribute("lang", "zh-Hant")
        expect(page.get_by_role("button", name="Juruteknik penyelenggaraan kilang")).to_be_visible()
        expect(page.locator(".listing-language small").first).to_contain_text("原文")
        expect(page.get_by_role("heading", level=1)).to_contain_text("馬來西亞")
        print("Passed original-text fallback and Traditional Chinese device default", flush=True)
    finally:
        context.close()


def exercise_qualifications(browser, origin):
    translated = "kinh nghiệm bảo dưỡng trạm rô-bốt 7"
    prefix = "🚗 Bắt buộc: bằng lái xe hạng B. Ưu tiên nhưng không bắt buộc: "
    for accepted, answer in ((False, "Bắt buộc phải có " + translated), (True, translated)):
        context = agreed_context(browser, origin, locale="vi-VN", viewport={"width": 390, "height": 844})
        try:
            page = context.new_page()
            page.add_init_script("""
                window.qualificationRequests = [];
                Object.defineProperty(window, 'LanguageDetector', {value: undefined});
                Object.defineProperty(window, 'Translator', {value: {
                  availability: async () => 'available',
                  create: async pair => ({
                    translate: async text => {
                      window.qualificationRequests.push([pair.sourceLanguage, pair.targetLanguage, text]);
                      return """ + json.dumps(answer) + """;
                    }, destroy() {}
                  })
                }});
            """)
            page.goto(origin + "/?country=FI")
            page.locator("article.job-card").first.get_by_role("button", name="Xem chi tiết").click()
            dialog = page.get_by_role("dialog")
            page.wait_for_function("window.qualificationRequests.length > 0")
            wording = translated if accepted else QUALIFICATION_SUBJECT
            expect(dialog.locator(".description")).to_have_text(prefix + wording + ".")
            badge = dialog.locator(".listing-language small")
            if accepted:
                expect(badge).to_have_text("Bản dịch máy")
            else:
                expect(badge).to_contain_text("Còn nguyên văn")
            assert page.evaluate("window.qualificationRequests") == [["sv", "vi", QUALIFICATION_SUBJECT]]
            dialog.get_by_role("button", name="Xem bản gốc").click()
            expect(dialog.locator(".description")).to_have_text(QUALIFICATION_TEXT)
        finally:
            context.close()
    print("Passed independent qualification subjects, conflicting model output, original and reading language on mobile", flush=True)


def exercise_occupation_qualifier(browser, origin):
    original = "Elmontör sökes för Nordverk (heltid)"
    for answer, phrase in (("cho Nordbank", "för Nordverk"), ("cho Nordverk", "cho Nordverk")):
        context = agreed_context(browser, origin, locale="vi-VN", viewport={"width": 390, "height": 844})
        try:
            page = context.new_page()
            page.add_init_script("""
                window.calls = [];
                Object.defineProperty(window, 'LanguageDetector', {value: undefined});
                Object.defineProperty(window, 'Translator', {value: {
                  availability: async () => 'available',
                  create: async pair => ({translate: async text => {
                    window.calls.push([pair.sourceLanguage, pair.targetLanguage, text]);
                    return """ + json.dumps(answer) + """;
                  }, destroy() {}})
                }});
            """)
            page.goto(origin + "/?country=NO&region=Oslo")
            card = page.locator("article.job-card").first
            card.scroll_into_view_if_needed()
            title = "Tuyển dụng: Thợ lắp thiết bị điện · " + phrase + " · Toàn thời gian"
            page.wait_for_function("window.calls.length > 0")
            expect(card.locator(".job-title")).to_have_text(title)
            card.get_by_role("button", name="Xem chi tiết").click()
            dialog = page.get_by_role("dialog")
            expect(dialog.get_by_role("heading")).to_have_text(title)
            badge = dialog.locator(".listing-language small")
            if phrase == answer:
                expect(badge).to_have_text("Bản dịch máy")
            else:
                expect(badge).to_contain_text("Còn nguyên văn")
            assert all(call == ["sv", "vi", "för Nordverk"] for call in page.evaluate("window.calls"))
            dialog.get_by_role("button", name="Xem bản gốc").click()
            expect(dialog.get_by_role("heading")).to_have_text(original)
        finally:
            context.close()
    print("Passed independent title qualifiers, named workplace and original across card and detail", flush=True)


def exercise_seasonal_staffing(browser, origin):
    source = "Teamet erbjuder sommaruppdrag under 6 veckor."
    good = "Nhóm có đợt làm việc mùa hè kéo dài 6 tuần."
    for answer in ("Công việc của nhóm gồm các bài tập mùa hè trong 6 tuần.", good):
        context = agreed_context(browser, origin, locale="vi-VN", viewport={"width": 390, "height": 844})
        try:
            page = context.new_page()
            page.add_init_script("""
                window.seasonalCalls = [];
                Object.defineProperty(window, 'LanguageDetector', {value: {availability: async () => 'available',
                  create: async () => ({detect: async () => [{detectedLanguage: 'sv', confidence: 1}]})}});
                Object.defineProperty(window, 'Translator', {value: {availability: async () => 'available',
                  create: async () => ({translate: async text => {window.seasonalCalls.push(text);
                    return """ + json.dumps(answer) + """;}, destroy() {}})}});
            """)
            page.goto(origin + "/?country=IS&region=Reykjav%C3%ADk")
            card = page.locator("article.job-card").first
            title = "Tuyển dụng: Thợ lắp thiết bị điện · Đợt làm việc mùa thu · Nơi làm việc: Lund"
            expect(card.locator(".job-title")).to_have_text(title)
            card.get_by_role("button", name="Xem chi tiết").click()
            dialog = page.get_by_role("dialog")
            expect(dialog.get_by_role("heading")).to_have_text(title)
            page.wait_for_function("window.seasonalCalls.length > 0")
            expect(dialog.locator(".description")).to_have_text(good if answer == good else source)
            dialog.get_by_role("button", name="Xem bản gốc").click()
            expect(dialog.locator(".description")).to_have_text(source)
        finally:
            context.close()
    print("Passed seasonal work in titles and model-translated job descriptions on mobile", flush=True)


def exercise_pay_bounds(browser, origin):
    context = agreed_context(browser, origin, locale="vi-VN", viewport={"width": 390, "height": 844})
    try:
        page = context.new_page()
        page.goto(origin + "/?country=SK&region=Trnava")
        for known, original in (("Từ 60.000 CZK mỗi tháng", "From CZK 60,000 monthly"),
                                ("Tối đa 113.500 USD mỗi năm", "Up to USD 113,500 Annual")):
            card = page.locator("article.job-card").filter(has=page.locator(".pay", has_text=known))
            expect(card.locator(".pay")).to_have_text(known)
            card.get_by_role("button", name="Xem chi tiết").click()
            dialog = page.get_by_role("dialog")
            expect(dialog.get_by_text(known, exact=True)).to_be_visible()
            dialog.get_by_role("button", name="Xem bản gốc").click()
            expect(dialog.get_by_text(original, exact=True)).to_be_visible()
            dialog.get_by_role("button", name="Đóng", exact=True).click()
    finally:
        context.close()
    print("Passed minimum and maximum salary on mobile cards, details and originals", flush=True)


def exercise_shift_schedule(browser, origin):
    source = "I gruppen för dagtid ingår inga nattpass."
    good = "Nhóm làm ban ngày không có ca đêm."
    rota = "Lịch làm việc: 75 % · Chế độ ba ca (ban ngày, buổi tối và ban đêm) · Làm việc cuối tuần cách tuần"
    for answer in ("Nhóm làm ban ngày có cả ca đêm.", good):
        context = agreed_context(browser, origin, locale="vi-VN", viewport={"width": 390, "height": 844})
        try:
            page = context.new_page()
            page.add_init_script("""
                window.shiftCalls = [];
                Object.defineProperty(window, 'LanguageDetector', {value: {availability: async () => 'available',
                  create: async () => ({detect: async () => [{detectedLanguage: 'sv', confidence: 1}]})}});
                Object.defineProperty(window, 'Translator', {value: {availability: async () => 'available',
                  create: async () => ({translate: async text => {window.shiftCalls.push(text);
                    return """ + json.dumps(answer) + """;}, destroy() {}})}});
            """)
            page.goto(origin + "/?country=BA&region=Sarajevo")
            card = page.locator("article.job-card").first
            title = "Tuyển dụng: Nhân viên vận hành máy CNC · Nơi làm việc: Na Uy"
            expect(card.locator(".job-title")).to_have_text(title)
            card.get_by_role("button", name="Xem chi tiết").click()
            dialog = page.get_by_role("dialog")
            expect(dialog.get_by_role("heading")).to_have_text(title)
            page.wait_for_function("window.shiftCalls.length > 0")
            body = dialog.locator(".description")
            expect(body).to_contain_text(rota)
            expect(body).to_contain_text(good if answer == good else source)
            dialog.get_by_role("button", name="Xem bản gốc").click()
            expect(body).to_contain_text("varannan helg")
            expect(body).to_contain_text(source)
        finally:
            context.close()
    print("Passed shift rotations, alternate weekends and negative conditions on mobile", flush=True)


def exercise_named_workplace_and_machine_tasks(browser, origin):
    context = agreed_context(browser, origin, locale="vi-VN", viewport={"width": 390, "height": 844})
    try:
        page = context.new_page()
        with page.expect_response(lambda r: "/api/jobs?" in r.url and "region=Dalum" in r.url and "lang=vi" in r.url) as result:
            page.goto(origin + "/?country=SE&region=Dalum")
        rows = result.value.json()["jobs"]
        assert len(rows) == 2
        assert all(not row.get("description") and row["translation"]["complete"] for row in rows)
        for row in rows:
            title = row["translation"]["fields"]["title"]
            card = page.locator("article.job-card").filter(has=page.get_by_role("button", name=title, exact=True))
            card.get_by_role("button", name="Xem chi tiết").click()
            dialog = page.get_by_role("dialog")
            expect(dialog.get_by_role("heading")).to_have_text(title)
            description = dialog.locator(".description")
            if row["id"] == 40:
                expect(description).to_contain_text("Parkgården ở Dalum")
                expect(description).to_contain_text("đang tuyển phụ tá điều dưỡng")
            else:
                expect(description).to_contain_text("gia công CNC")
                expect(description).to_contain_text("đo kiểm kích thước")
            expect(dialog.locator(".listing-language small")).to_have_text("Bản dịch đã được rà soát")
            dialog.get_by_role("button", name="Xem bản gốc").click()
            expect(dialog.get_by_role("heading")).to_have_text(row["title"])
            dialog.get_by_role("button", name="Đóng", exact=True).click()
    finally:
        context.close()
    print("Passed corroborated facility names and CNC duties across original and Vietnamese cards and details", flush=True)


def exercise_device_machine_tool_code(browser, origin):
    source = "Vi provar Cnc-maskiner inför leverans."
    translated = "Chúng tôi chạy thử máy CNC trước khi giao hàng."
    for candidate in (translated, translated.replace(" CNC", ""), translated.replace("CNC", "CNC CNC")):
        context = agreed_context(browser, origin, locale="vi-VN", viewport={"width": 390, "height": 844})
        try:
            page = context.new_page()
            page.add_init_script("""
                window.cncInputs = [];
                Object.defineProperty(window, 'LanguageDetector', {value: {availability: async () => 'available',
                  create: async () => ({detect: async () => [{detectedLanguage: 'sv', confidence: 1}]})}});
                Object.defineProperty(window, 'Translator', {value: {availability: async () => 'available',
                  create: async () => ({translate: async text => {window.cncInputs.push(text);
                    return """ + json.dumps(candidate) + """;}, destroy() {}})}});
            """)
            page.goto(origin + "/?country=SE&region=%C3%96rebro+l%C3%A4n")
            card = page.locator("article.job-card").first
            expect(card.locator(".job-title")).to_have_text("Nhân viên vận hành máy CNC")
            card.get_by_role("button", name="Xem chi tiết").click()
            dialog = page.get_by_role("dialog")
            page.wait_for_function("text => window.cncInputs.includes(text)", arg=source)
            expect(dialog.locator(".description")).to_have_text(translated if candidate == translated else source)
            dialog.get_by_role("button", name="Xem bản gốc").click()
            expect(dialog.locator(".description")).to_have_text(source)
        finally:
            context.close()
    print("Passed publisher CNC capitalization, missing codes and duplicate codes in the browser translator", flush=True)


def exercise_device_pay_periods(browser, origin, cases=None):
    # Unknown-format salary strings from different languages; the device
    # model must not silently substitute, swap or invent a payment interval.
    cases = cases or (
        ("US", "Tài xế", "30 USD per hour plus bonus", "30 USD mỗi tháng cộng tiền thưởng", "30 USD mỗi giờ cộng tiền thưởng"),
        ("FR", "Kỹ thuật viên bảo trì", "40 EUR par mois avec prime", "40 EUR mỗi giờ cộng tiền thưởng", "40 EUR mỗi tháng cộng tiền thưởng"),
    )
    examples = {original: (wrong, right) for _, _, original, wrong, right in cases}
    for faithful in (False, True):
        context = agreed_context(browser, origin, locale="vi-VN", viewport={"width": 390, "height": 844})
        try:
            page = context.new_page()
            terms = {source: choices[int(faithful)] for source, choices in examples.items()}
            page.add_init_script("(() => { const terms = " + json.dumps(terms) + """
                ; Object.defineProperty(window, 'LanguageDetector', {value: {
                    availability: async () => 'available', create: async () => ({
                        detect: async text => [{detectedLanguage: text.includes('par mois') ? 'fr' : 'en', confidence: 0.99}]
                    })
                }});
                Object.defineProperty(window, 'Translator', {value: {
                    availability: async () => 'available', create: async () => ({
                        translate: async text => terms[text] ?? text, destroy() {}
                    })
                }});
            })();""")
            page.goto(origin + "/?country=US")
            picker = page.locator("select.language-choice")
            picker.select_option("vi")
            for country, title, original, _, _ in cases:
                page.goto(origin + "/?country=" + country)
                expected = terms[original] if faithful else original
                card = page.locator("article.job-card").filter(has=page.get_by_role("button", name=title, exact=True))
                card.scroll_into_view_if_needed()
                expect(card.locator(".pay")).to_have_text(expected)
                card.get_by_role("button", name="Xem chi tiết").click()
                dialog = page.get_by_role("dialog")
                expect(dialog.get_by_text(expected, exact=True)).to_be_visible()
                if faithful:
                    expect(dialog.locator(".listing-language small")).to_have_text("Bản dịch máy")
                else:
                    expect(dialog.locator(".listing-language small")).to_contain_text("Còn nguyên văn")
                dialog.get_by_role("button", name="Xem bản gốc").click()
                expect(dialog.get_by_text(original, exact=True)).to_be_visible()
                dialog.get_by_role("button", name="Đóng", exact=True).click()
            page.reload()
            expect(picker).to_have_value("vi")
            expect(page.get_by_role("button", name=cases[-1][1], exact=True)).to_be_visible()
        finally:
            context.close()
    print(f"Passed rejected and faithful browser pay periods on {len(cases)} cards and their details", flush=True)


def exercise_device_sponsorship_polarity(browser, origin):
    examples = (
        ("AT", "Tài xế", "We offer visa sponsorship.",
         "Nhà tuyển dụng có bảo lãnh thị thực.", "Nhà tuyển dụng không bảo lãnh thị thực."),
        ("CH", "Kỹ thuật viên bảo trì", "Nous ne proposons pas de parrainage de visa.",
         "Nhà tuyển dụng không bảo lãnh thị thực.", "Nhà tuyển dụng có bảo lãnh thị thực."),
        ("LU", "Tài xế", "Training is available.",
         "Có chương trình đào tạo.", "Nhà tuyển dụng có bảo lãnh thị thực."),
    )
    for faithful in (False, True):
        context = agreed_context(browser, origin, locale="vi-VN", viewport={"width": 390, "height": 844})
        try:
            page = context.new_page()
            terms = {original: good if faithful else bad for _, _, original, good, bad in examples}
            page.add_init_script("(() => { const terms = " + json.dumps(terms) + """
                ; Object.defineProperty(window, 'LanguageDetector', {value: {
                    availability: async () => 'available', create: async () => ({
                        detect: async text => [{detectedLanguage: text.startsWith('Nous') ? 'fr' : 'en', confidence: 0.99}]
                    })
                }});
                Object.defineProperty(window, 'Translator', {value: {
                    availability: async () => 'available', create: async () => ({
                        translate: async text => terms[text] ?? text, destroy() {}
                    })
                }});
            })();""")
            for country, title, original, good, _ in examples:
                page.goto(origin + "/?country=" + country)
                card = page.locator("article.job-card").filter(has=page.get_by_role("button", name=title, exact=True))
                card.get_by_role("button", name="Xem chi tiết").click()
                dialog = page.get_by_role("dialog")
                expect(dialog.locator(".description")).to_have_text(good if faithful else original)
                if faithful:
                    expect(dialog.locator(".listing-language small")).to_have_text("Bản dịch máy")
                else:
                    expect(dialog.locator(".listing-language small")).to_contain_text("Còn nguyên văn")
                dialog.get_by_role("button", name="Xem bản gốc").click()
                expect(dialog.locator(".description")).to_have_text(original)
                dialog.get_by_role("button", name="Đóng", exact=True).click()
        finally:
            context.close()
    print("Passed affirmative and negative visa sponsorship across two browser-model fixtures", flush=True)


def exercise_localized_forms(browser, origin):
    # No real account is used. Route interception supplies a deterministic
    # server error so every locale's visible validation feedback is exercised.
    context = agreed_context(browser, origin, locale="en-US", viewport={"width": 1366, "height": 850})
    try:
        page = context.new_page()
        mock_message = ["Invalid credentials"]
        page.route("**/api/login", lambda route: route.fulfill(
            status=401, content_type="application/json", body=json.dumps({"message": mock_message[0]})))
        page.goto(origin)
        picker = page.locator("select.language-choice")
        languages = json.loads((ROOT / "jobboard-frontend" / "src" / "i18n" / "languages.json").read_text(encoding="utf-8"))
        for language in languages:
            catalog = {} if language == "en" else json.loads(
                (ROOT / "jobboard-frontend" / "src" / "i18n" / "messages" / (language + ".json")).read_text(encoding="utf-8"))
            tr = lambda message: catalog.get(message, message)
            picker.select_option(language)
            page.locator("header").get_by_role("button", name=tr("Log in"), exact=True).click()
            dialog = page.get_by_role("dialog")
            expect(dialog.get_by_role("heading", name=tr("Log in"))).to_be_visible()
            dialog.get_by_label(tr("Email"), exact=True).fill("translation-fixture@example.invalid")
            dialog.get_by_label(tr("Password"), exact=True).fill("fixture-only")
            for message in ("Invalid credentials", "Account features are closed during the public preview.",
                            "Storage is temporarily busy or unavailable. Please retry."):
                mock_message[0] = message
                dialog.get_by_role("button", name=tr("Log in"), exact=True).click()
                expect(dialog.get_by_role("alert")).to_have_text(tr(message))
            dialog.get_by_role("button", name=tr("New here? Create an account")).click()
            expect(dialog.get_by_role("heading", name=tr("Create an account"))).to_be_visible()
            expect(dialog.get_by_label(tr("Account type")).locator("option[value=seeker]")).to_have_text(tr("Job seeker"))
            expect(dialog.get_by_label(tr("Account type")).locator("option[value=employer]")).to_have_text(tr("Employer or advertiser"))
            expect(dialog.get_by_label(tr("Password"), exact=True)).to_have_attribute("placeholder", tr("At least 12 characters"))
            dialog.get_by_role("button", name=tr("Back to log in")).click()
            dialog.get_by_role("button", name=tr("Use a recovery code")).click()
            expect(dialog.get_by_role("heading", name=tr("Reset password"))).to_be_visible()
            expect(dialog.get_by_label(tr("Recovery code"))).to_be_visible()
            expect(dialog.get_by_label(tr("New password"))).to_be_visible()
            dialog.get_by_role("button", name=tr("Close"), exact=True).click()
        print("Passed login, registration, reset and API error feedback in all ten reading languages", flush=True)
    finally:
        context.close()


def exercise_localized_country_in_workplace(browser, origin):
    context = agreed_context(browser, origin, locale="en-US")
    try:
        page = context.new_page()
        page.goto(origin + "/?country=CA")
        picker = page.locator("select.language-choice")
        languages = json.loads((ROOT / "jobboard-frontend" / "src" / "i18n" / "languages.json").read_text(encoding="utf-8"))
        for language in languages:
            catalog = {} if language == "en" else json.loads(
                (ROOT / "jobboard-frontend" / "src" / "i18n" / "messages" / (language + ".json")).read_text(encoding="utf-8"))
            tr = lambda message: catalog.get(message, message)
            picker.select_option(language)
            for code, city in (("CA", "Toronto"), ("AU", "Sydney")):
                page.goto(origin + "/?country=" + code)
                card = page.locator("article.job-card").first
                expected_country = page.evaluate("([lang, code]) => new Intl.DisplayNames(lang, {type:'region'}).of(code)", [language, code])
                expected = city + ", " + expected_country
                expect(card.locator(".location")).to_have_text(expected)
                card.get_by_role("button", name=tr("View details")).click()
                dialog = page.get_by_role("dialog")
                expect(dialog.get_by_text(expected, exact=True)).to_be_visible()
                dialog.get_by_role("button", name=tr("Close"), exact=True).click()
        print("Passed two comma-delimited publisher workplace names on card and detail in all ten languages", flush=True)
    finally:
        context.close()


def exercise_structured_publisher_titles(browser, origin):
    context = agreed_context(browser, origin, locale="vi-VN", viewport={"width": 390, "height": 844})
    try:
        page = context.new_page()
        examples = (
            ("SE", "Kỹ thuật viên chẩn đoán hình ảnh · Đợt công tác tại tỉnh Halland", "Röntgensjuksköterska – uppdrag i Hallands län"),
            ("SE", "Điều dưỡng phòng mổ · Đợt công tác tại tỉnh Stockholm", "Operationssjuksköterska – uppdrag i Stockholms län"),
            ("TW", "Nhân viên bảo vệ · Ca ngày/ca đêm · Cửa hàng bách hóa · Buổi tuyển dụng ngày 12/10 (tháng/ngày) tại Trạm dịch vụ việc làm Bangka", "《12/10艋舺站小徵》日班／夜班 保全員 (百貨)"),
            ("TW", "Nhân viên bảo vệ · Ca ngày/ca đêm · Taipei Dome (Đài Bắc) · Buổi tuyển dụng ngày 12/10 (tháng/ngày) tại Trạm dịch vụ việc làm Bangka", "《12/10艋舺站小徵》日班／夜班 保全員 (大巨蛋)"),
        )
        for country, title, original in examples:
            page.goto(origin + "/?country=" + country)
            card = page.locator("article.job-card").filter(has=page.get_by_role("button", name=title, exact=True))
            expect(card).to_be_visible()
            card.get_by_role("button", name="Xem chi tiết").click()
            dialog = page.get_by_role("dialog")
            expect(dialog.get_by_role("heading", name=title, exact=True)).to_be_visible()
            dialog.get_by_role("button", name="Xem bản gốc").click()
            expect(dialog.get_by_role("heading", name=original, exact=True)).to_be_visible()
            dialog.get_by_role("button", name="Đóng", exact=True).click()
        print("Passed real-title Swedish and Taiwanese structures on four Vietnamese cards and details", flush=True)
    finally:
        context.close()


def exercise_description_headings(browser, origin):
    context = agreed_context(browser, origin, locale="vi-VN", viewport={"width": 390, "height": 844})
    try:
        page = context.new_page()
        page.add_init_script("Object.defineProperty(window, 'Translator', {value: undefined});")
        page.goto(origin + "/?country=IS")
        for role, original, rendered in (
            ("Tài xế", "Arbetsuppgifter:\nEn okänd arbetsuppgift.\nSå ansöker du:",
             "Nhiệm vụ công việc:\nEn okänd arbetsuppgift.\nCách ứng tuyển:"),
            ("Nhân viên kho", "Vos missions :\nUne tâche non reconnue.\nComment postuler :",
             "Nhiệm vụ công việc:\nUne tâche non reconnue.\nCách ứng tuyển:"),
        ):
            card = page.locator("article.job-card").filter(has=page.get_by_role("button", name=role, exact=True))
            card.get_by_role("button", name="Xem chi tiết").click()
            dialog = page.get_by_role("dialog")
            expect(dialog.locator(".description")).to_have_text(rendered)
            expect(dialog.locator(".listing-language small")).to_contain_text("Còn nguyên văn")
            dialog.get_by_role("button", name="Xem bản gốc", exact=True).click()
            expect(dialog.locator(".description")).to_have_text(original)
            dialog.get_by_role("button", name="Đóng", exact=True).click()
    finally:
        context.close()
    print("Passed independently translated Swedish and French description headings and original toggles", flush=True)


def exercise_french_vehicle_titles(browser, origin):
    context = agreed_context(browser, origin, locale="en-US", viewport={"width": 390, "height": 844})
    try:
        page = context.new_page()
        page.add_init_script("Object.defineProperty(window, 'Translator', {value: undefined});")
        for language, role in (
            ("vi", "Thợ sửa xe hạng nặng"),
            ("zh-Hans", "重型车辆维修技师"),
        ):
            # Get exact labels from the same catalog, not assumptions about wording.
            catalog = json.loads((ROOT / "jobboard-frontend" / "src" / "i18n" / "messages" / (language + ".json")).read_text(encoding="utf-8"))
            page.goto(origin)
            page.locator("select.language-choice").select_option(language)
            for country, original, employer in (("RE", "Mécanicien PL - SDIS de La Réunion", "SDIS de La Réunion"),
                                                 ("GP", "Mécanicienne PL - SDIS de la Guadeloupe", "SDIS de la Guadeloupe")):
                page.goto(origin + "/?country=" + country)
                title = role + " · " + employer
                card = page.locator("article.job-card").filter(has=page.get_by_role("button", name=title, exact=True))
                expect(card).to_be_visible()
                card.get_by_role("button", name=catalog["View details"]).click()
                dialog = page.get_by_role("dialog")
                expect(dialog.get_by_role("heading", name=title, exact=True)).to_be_visible()
                dialog.get_by_role("button", name=catalog["Show original"], exact=True).click()
                expect(dialog.get_by_role("heading", name=original, exact=True)).to_be_visible()
                dialog.get_by_role("button", name=catalog["Close"], exact=True).click()
    finally:
        context.close()
    print("Passed French heavy-vehicle roles on two cards and details in Vietnamese and Simplified Chinese", flush=True)


def exercise_publisher_language_notice(browser, origin):
    context = agreed_context(browser, origin, locale="en-US", viewport={"width": 390, "height": 844})
    try:
        page = context.new_page()
        # Do not fetch the external publisher's frame in a deterministic test.
        page.route("https://humanitairejobs.org/widget/**", lambda route: route.fulfill(
            status=200, content_type="text/html", body="<p>Publisher fixture</p>"))
        def directory(route):
            response = route.fetch()
            data = response.json()
            for row in data:
                if row["code"] == "KM":
                    row["aliases"] = [*row.get("aliases", []), "COM"]
                    row["boards"] = [{"name": "Humanitaires Jobs", "url": "https://humanitairejobs.org/en/country/comoros/"}]
            route.fulfill(response=response, json=data)
        page.route("**/api/countries?view=directory*", directory)
        page.goto(origin + "/?country=KM")
        picker = page.locator("select.language-choice")
        for lang in ("vi", "zh-Hans", "fr", "es"):
            picker.select_option(lang)
            catalog = json.loads((ROOT / "jobboard-frontend" / "src" / "i18n" / "messages" / (lang + ".json")).read_text(encoding="utf-8"))
            interface = lang if lang in ("fr", "es") else "en"
            name = page.evaluate("([lang, code]) => new Intl.DisplayNames(lang, {type: 'language'}).of(code)", [lang, interface])
            notice = page.get_by_test_id("publisher-original-language")
            expect(notice).to_contain_text(catalog["Publisher interface language: {language}."].replace("{language}", name))
            expect(notice).to_contain_text(catalog["This collection is supplied by the publisher. Listing text may be in its original language."])
            expect(page.locator("iframe.publisher-widget")).to_have_attribute("src", re.compile(r"langue=" + interface))
    finally:
        context.close()
    print("Passed original-language explanation and supported publisher frame languages", flush=True)


def exercise_partial_title_and_description(browser, origin, width):
    context = agreed_context(browser, origin, locale="vi-VN", viewport={"width": width, "height": 844})
    try:
        page = context.new_page()
        page.add_init_script("Object.defineProperty(window, 'Translator', {value: undefined})")
        page.goto(origin + "/?country=BQ")
        for title, original, description, original_description, missing in (
            ("Học viên cảnh sát · KPCN", "KPCN Aspirant Agenten", "Een onbekende aanvullende voorwaarde.",
             "Een onbekende aanvullende voorwaarde.", "Mô tả công việc"),
            ("Onbekende functie bij de dienst", "Onbekende functie bij de dienst", "Ứng viên phải có quốc tịch Hà Lan.",
             "Het Nederlanderschap.", "Tên vị trí tuyển dụng"),
        ):
            card = page.locator("article.job-card").filter(has=page.get_by_role("button", name=title, exact=True))
            card.get_by_role("button", name="Xem chi tiết").click()
            dialog = page.get_by_role("dialog")
            expect(dialog.locator(".description")).to_have_text(description)
            expect(dialog.get_by_role("heading", level=2)).to_have_text(title)
            expect(dialog.locator(".listing-language small")).to_contain_text(missing)
            dialog.get_by_role("button", name="Xem bản gốc", exact=True).click()
            expect(dialog.get_by_role("heading", level=2)).to_have_text(original)
            expect(dialog.locator(".description")).to_have_text(original_description)
            dialog.get_by_role("button", name="Xem bản dịch", exact=True).click()
            expect(dialog.locator(".description")).to_have_text(description)
            dialog.get_by_role("button", name="Đóng", exact=True).click()
    finally:
        context.close()
    print(f"Passed title-only and description-only translation on the same cards and details at {width}px", flush=True)


def exercise_dutch_language_qualifiers(browser, origin):
    context = agreed_context(browser, origin, locale="en-US", viewport={"width": 390, "height": 844})
    try:
        page = context.new_page()
        page.add_init_script("Object.defineProperty(window, 'Translator', {value: undefined});")
        for language, expected in (
            ("vi", ("Chuyên viên chính sách cấp cao · Bản tiếng Anh",
                    "Chuyên viên chính sách cấp cao · Bản tiếng Hà Lan")),
            ("zh-Hans", ("高级政策专员 · 英文版", "高级政策专员 · 荷兰语版")),
        ):
            catalog = json.loads((ROOT / "jobboard-frontend" / "src" / "i18n" / "messages" / (language + ".json")).read_text(encoding="utf-8"))
            page.goto(origin)
            page.locator("select.language-choice").select_option(language)
            for (country, original), title in zip((("SX", "Senior Policy Officer (Engels)"),
                                                 ("CW", "Senior beleidsmedewerker (Nederlands)")), expected):
                page.goto(origin + "/?country=" + country)
                card = page.locator("article.job-card").filter(has=page.get_by_role("button", name=title, exact=True))
                expect(card).to_be_visible()
                card.get_by_role("button", name=catalog["View details"]).click()
                dialog = page.get_by_role("dialog")
                expect(dialog.get_by_role("heading", name=title, exact=True)).to_be_visible()
                dialog.get_by_role("button", name=catalog["Show original"], exact=True).click()
                expect(dialog.get_by_role("heading", name=original, exact=True)).to_be_visible()
                dialog.get_by_role("button", name=catalog["Close"], exact=True).click()
    finally:
        context.close()
    print("Passed mixed-language Dutch posting qualifiers in two cards and details, Vietnamese and Simplified Chinese", flush=True)


def run():
    with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {
        "DATABASE_URL": "sqlite:///" + str(Path(folder) / "browser.db"), "JOBBOARD_ENV": "production",
        "JOBBOARD_PUBLIC_PREVIEW": "false", "JWT_SECRET_KEY": Fernet.generate_key().decode(),
        "RESUME_ENCRYPTION_KEY": Fernet.generate_key().decode(),
    }):
        app = create_web_app()
        # This browser run exercises the machine-translation labels, so it opts in
        # to model titles, descriptions, pay and visa text.
        app.config.update(TRANSLATOR_KEY="fixture", LOCAL_TRANSLATION_ENABLED=False, PUBLIC_PREVIEW=True,
                          MACHINE_TRANSLATED_TITLES=True, MACHINE_TRANSLATED_DESCRIPTIONS=True,
                          MACHINE_TRANSLATED_PAY_AND_VISA=True)
        with app.app_context():
            db.session.add_all([
                # These markets exercise search aliases in the populated-country directory.
                *(Job(id=1001 + index, title="Local vacancy", country=COUNTRIES[code].name, region="")
                  for index, code in enumerate(("DE", "IN", "AO"))),
                Job(id=1, title="Mechanik motorových vozidel", country="Czechia", region="Praha",
                    description="Praxe alespoň 3 roky.", apply_url="https://example.org/apply"),
                Job(id=2, title="Servisní technik", country="Czechia", region="Brno"),
                Job(id=3, title="Juruteknik penyelenggaraan kilang", country="Malaysia", region="Kuala Lumpur"),
                Job(id=4, title="Vacancy Notice: Fleet Coordinator", country="Malaysia", region="Kuala Lumpur",
                    apply_url="https://example.org/publisher/4"),
                Job(id=5, title="Vacancy Notice: Driver", country="Taiwan", region="Taipei",
                    description="Contract type: fixed term", apply_url="https://example.org/publisher/5",
                    origin=JobOrigin(source="taiwanjobs", external_id="5", salary_text="TWD 196 時薪", active=True)),
                Job(id=6, title="Kock", country="Sweden", region="Stockholm", description=SWEDISH_DESCRIPTION,
                    origin=JobOrigin(source="platsbanken", external_id="6", active=True)),
                Job(id=7, title="Skladník/skladnice", country="Czechia", region="Praha",
                    origin=JobOrigin(source="uradprace", external_id="7", salary_text="CZK 40,000 – 55,000 monthly", active=True)),
                Job(id=8, title="Testingenjör Elkraft & Stationsautomation - Test Engineer - Electrical", country="Sweden",
                    region="Västerås", description="Språk: Svenska och engelska\nArbetsmodell: På plats – inget distansarbete\nMinst 4 års erfarenhet av transmissions- och distributionsprojekt.",
                    origin=JobOrigin(source="platsbanken", company="Hykmann Global Business Solutions AB", external_id="8", active=True)),
                Job(id=9, title="Maternity cover – 🌱 Orchard logistics coordinator", country="Ireland", region="Cork",
                    description="Contract type: fixed term", apply_url="https://example.org/apply/9"),
                Job(id=10, title="Physiotherapist", country="Sweden", region="Uppsala",
                    description="Vi arbetar med tydliggörande pedagogik. " + CARE_SENTENCE),
                Job(id=11, title="Maintenance technician", country="Finland", region="Nyland",
                    description=QUALIFICATION_TEXT),
                Job(id=12, title=FITTER_TITLE, country="Denmark", region="Odense", description=FILLING_DUTY),
                Job(id=13, title="Elmontör sökes för Nordverk (heltid)", country="Norway", region="Oslo"),
                Job(id=14, title="Elmontör sökes för höstuppdrag i Lund", country="Iceland", region="Reykjavík",
                    description="Teamet erbjuder sommaruppdrag under 6 veckor."),
                Job(id=15, title="Accountant", country="Slovakia", region="Trnava",
                    origin=JobOrigin(source="uradprace", external_id="15", salary_text="From CZK 60,000 monthly", active=True)),
                Job(id=16, title="Analyst", country="Slovakia", region="Trnava",
                    origin=JobOrigin(source="nycjobs", external_id="16", salary_text="Up to USD 113,500 Annual", active=True)),
                Job(id=17, title="CNC-operatörer sökes till Norge", country="Bosnia and Herzegovina", region="Sarajevo",
                    description="Arbetsschema: 75 % tjänst, treskift (dag, kväll och natt), varannan helg\nI gruppen för dagtid ingår inga nattpass."),
                Job(id=18, title="Driver", country="USA", region="New York", description="Contract type: fixed term",
                    origin=JobOrigin(source="usajobs", external_id="18", salary_text="30 USD per hour plus bonus", active=True)),
                Job(id=19, title="Technicien de maintenance", country="France", region="Paris", description="Type de contrat: CDD",
                    origin=JobOrigin(source="choisirpublic", external_id="19", salary_text="40 EUR par mois avec prime", active=True)),
                Job(id=20, title="Driver", country="Austria", region="Vienna", description="We offer visa sponsorship."),
                Job(id=21, title="Maintenance technician", country="Switzerland", region="Geneva",
                    description="Nous ne proposons pas de parrainage de visa."),
                Job(id=22, title="Driver", country="Luxembourg", region="Luxembourg", description="Training is available."),
                Job(id=23, title="Driver", country="Canada", region="Toronto, Canada", description="Contract type: fixed term"),
                Job(id=24, title="Driver", country="Australia", region="Sydney, Australia", description="Contract type: fixed term"),
            ])
            db.session.commit()
        with patch.object(listing_translation, "fetch_batch", side_effect=provider), sync_playwright() as playwright:
            server = make_server("127.0.0.1", 0, app, threaded=True)
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                origin = f"http://127.0.0.1:{server.server_port}"
                browser = playwright.chromium.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE"))
                try:
                    for width in (1366, 360):
                        exercise_visitor_agreement(browser, origin, width)
                        exercise(browser, origin, width)
                        print(f"Passed reading-language journey at {width}px", flush=True)
                    exercise_all_reading_languages(browser, origin)
                    with patch.dict(app.config, {"PUBLIC_PREVIEW": False}):
                        exercise_localized_forms(browser, origin)
                    exercise_localized_country_in_workplace(browser, origin)
                    exercise_detail_carry(browser, origin)
                    exercise_slow_listing_refresh(browser, origin)
                    exercise_refresh_translation_progress(browser, origin)
                    exercise_populated_directory(browser, origin)
                    exercise_vietnamese(browser, origin)
                    exercise_location_language(browser, origin)
                    app.config["TRANSLATOR_KEY"] = ""
                    exercise_device_fallback(browser, origin)
                    exercise_device_pay_periods(browser, origin)
                    exercise_device_sponsorship_polarity(browser, origin)
                    exercise_qualifications(browser, origin)
                    exercise_occupation_qualifier(browser, origin)
                    exercise_seasonal_staffing(browser, origin)
                    exercise_pay_bounds(browser, origin)
                    exercise_shift_schedule(browser, origin)
                    with app.app_context():
                        db.session.add_all([
                            Job(id=25, title="Röntgensjuksköterska – uppdrag i Hallands län", country="Sweden", region="Halland",
                                origin=JobOrigin(source="platsbanken", external_id="25", active=True)),
                            Job(id=26, title="Operationssjuksköterska – uppdrag i Stockholms län", country="Sweden", region="Stockholm",
                                origin=JobOrigin(source="platsbanken", external_id="26", active=True)),
                            Job(id=27, title="《12/10艋舺站小徵》日班／夜班 保全員 (百貨)", country="Taiwan", region="Taipei",
                                origin=JobOrigin(source="taiwanjobs", external_id="27", salary_text="From TWD 45,480 月薪", active=True)),
                            Job(id=28, title="《12/10艋舺站小徵》日班／夜班 保全員 (大巨蛋)", country="Taiwan", region="Taipei",
                                origin=JobOrigin(source="taiwanjobs", external_id="28", salary_text="From TWD 47,000 月薪", active=True)),
                        ])
                        db.session.commit()
                    exercise_structured_publisher_titles(browser, origin)
                    with app.app_context():
                        db.session.add_all([
                            Job(id=29, title="Driver", country="Iceland", region="Reykjavík",
                                description="Arbetsuppgifter:\nEn okänd arbetsuppgift.\nSå ansöker du:"),
                            Job(id=30, title="Warehouse worker", country="Iceland", region="Reykjavík",
                                description="Vos missions :\nUne tâche non reconnue.\nComment postuler :"),
                        ])
                        db.session.commit()
                    exercise_description_headings(browser, origin)
                    with app.app_context():
                        db.session.add_all([
                            Job(id=31, title="Mécanicien PL - SDIS de La Réunion", country="Réunion", region="",
                                origin=JobOrigin(source="choisirpublic", external_id="31", active=True)),
                            Job(id=32, title="Mécanicienne PL - SDIS de la Guadeloupe", country="Guadeloupe", region="",
                                origin=JobOrigin(source="choisirpublic", external_id="32", active=True)),
                        ])
                        db.session.commit()
                    exercise_french_vehicle_titles(browser, origin)
                    exercise_publisher_language_notice(browser, origin)
                    with app.app_context():
                        db.session.add_all([
                            SourceRefresh(source="werkensx", started_ns=time_ns()),
                            Job(id=33, title="Senior Policy Officer (Engels)", country=COUNTRIES["SX"].name, region="",
                                origin=JobOrigin(source="werkensx", external_id="33", active=True)),
                            Job(id=34, title="Senior beleidsmedewerker (Nederlands)", country="Curaçao", region="",
                                origin=JobOrigin(source="werkencw", external_id="34", active=True)),
                            Job(id=35, title="Accountant", country="USA", region="New York",
                                origin=JobOrigin(source="usajobs", external_id="35", active=True,
                                    salary_text="30 USD per hour; 5000 USD per month")),
                            Job(id=36, title="Electrician", country="France", region="Paris",
                                origin=JobOrigin(source="choisirpublic", external_id="36", active=True,
                                    salary_text="40 EUR par heure; 4000 EUR par mois")),
                            Job(id=37, title="KPCN Aspirant Agenten", country=COUNTRIES["BQ"].name, region="",
                                description="Een onbekende aanvullende voorwaarde.",
                                origin=JobOrigin(source="rcnbq", external_id="37", active=True)),
                            Job(id=38, title="Onbekende functie bij de dienst", country=COUNTRIES["BQ"].name, region="",
                                description="Het Nederlanderschap.",
                                origin=JobOrigin(source="rcnbq", external_id="38", active=True)),
                            Job(id=39, title="Cnc-operatör", country=COUNTRIES["SE"].name, region="Örebro län",
                                description="Vi provar Cnc-maskiner inför leverans.",
                                origin=JobOrigin(source="platsbanken", external_id="39", active=True)),
                            Job(id=40, title="Undersköterska sökes till Parkgården", country=COUNTRIES["SE"].name, region="Dalum",
                                description="Just nu söker vi en undersköterska till Parkgården i Dalum.",
                                origin=JobOrigin(source="platsbanken", external_id="40", active=True)),
                            Job(id=41, title="Cnc-operatör", country=COUNTRIES["SE"].name, region="Dalum",
                                description="Arbetet omfattar bland annat CNC-bearbetning och kontrollmätning.",
                                origin=JobOrigin(source="platsbanken", external_id="41", active=True)),
                            Job(id=42, title="Driver", country=COUNTRIES["NO"].name, region="Oslo",
                                origin=JobOrigin(source="platsbanken", external_id="42", active=True,
                                    salary_text="5000 EUR plus bonus")),
                            Job(id=43, title="Accountant", country=COUNTRIES["SE"].name, region="Stockholm",
                                origin=JobOrigin(source="platsbanken", external_id="43", active=True,
                                    salary_text="200 NOK; 40000 NOK pr month")),
                            Job(id=44, title="Electrician", country=COUNTRIES["DK"].name, region="Odense",
                                origin=JobOrigin(source="platsbanken", external_id="44", active=True,
                                    salary_text="30 EUR; 5000 EUR per month")),
                        ])
                        db.session.commit()
                    exercise_dutch_language_qualifiers(browser, origin)
                    exercise_device_machine_tool_code(browser, origin)
                    exercise_named_workplace_and_machine_tasks(browser, origin)
                    for width in (390, 1366):
                        exercise_partial_title_and_description(browser, origin, width)
                    exercise_device_pay_periods(browser, origin, (
                        ("US", "Kế toán viên", "30 USD per hour; 5000 USD per month",
                         "30 USD mỗi tháng; 5000 USD mỗi giờ", "30 USD mỗi giờ; 5000 USD mỗi tháng"),
                        ("FR", "Thợ điện", "40 EUR par heure; 4000 EUR par mois",
                         "40 EUR mỗi tháng; 4000 EUR mỗi giờ", "40 EUR mỗi giờ; 4000 EUR mỗi tháng"),
                        ("NO", "Tài xế", "5000 EUR plus bonus",
                         "5000 EUR hằng tháng cộng tiền thưởng", "5000 EUR cộng tiền thưởng"),
                        ("SE", "Kế toán viên", "200 NOK; 40000 NOK pr month",
                         "200 NOK hằng tháng; 40000 NOK", "200 NOK; 40000 NOK hằng tháng"),
                        ("DK", "Thợ điện", "30 EUR; 5000 EUR per month",
                         "30 EUR hằng tháng; 5000 EUR hằng tháng", "30 EUR; 5000 EUR hằng tháng"),
                    ))
                finally:
                    browser.close()
            finally:
                server.shutdown()
                server.server_close()
                thread.join()


if __name__ == "__main__":
    run()
