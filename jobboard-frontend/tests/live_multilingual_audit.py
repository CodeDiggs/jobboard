"""Bounded live applicant-language observations; semantic review is separate from UI assertions."""
import hashlib
import json
import re
from urllib.parse import parse_qs, urlencode, urlparse

from playwright.sync_api import expect, sync_playwright

from live_reading_language import ROOT, ORIGIN, open_page, read_public, publisher_check
from live_eeas_sections import CASES, REGION, canonical, prepare
from live_exact_translation import excerpt, title_of

LANGUAGES = json.loads((ROOT / "languages.json").read_text(encoding="utf-8"))
CATALOGS = {
    lang: {} if lang == "en" else json.loads(
        (ROOT / "messages" / (lang + ".json")).read_text(encoding="utf-8"))
    for lang in LANGUAGES
}
# Exact IDs previously matched to the official employer notices.
EEAS = {162672: next(case for case in CASES.values() if case.get("id") == 162672),
        162671: CASES["Secretary in the Trade & Agriculture Section"]}
ORIGINALS = {162672: "Policy Officer (Energy), Global Issues & Innovation (GIN) Section",
             162671: "Secretary in the Trade & Agriculture Section"}
CNC_ID = 162566
CNC_URL = "https://arbetsformedlingen.se/platsbanken/annonser/31830441"
# Evidence locators, not exhaustive synonyms or automatic semantic pass criteria.
MARKERS = {
    "en": ("mill", "turn", "preferred", "advantage"),
    "cs": ("fréz", "soustru", "výhod"),
    "de": ("fräs", "drehen", "vorteil", "wünsch"),
    "es": ("fres", "torne", "prefer", "valor"),
    "fr": ("frais", "tourn", "souhait", "atout"),
    "ms": ("pengilangan", "pengisaran", "pelarik", "pemesinan", "diutamakan"),
    "vi": ("phay", "tiện", "ưu tiên"),
    "ja": ("フライス", "旋削", "旋盤", "優遇", "歓迎"),
    "zh-Hans": ("铣", "车削", "车床", "优先"),
    "zh-Hant": ("銑", "車削", "車床", "優先"),
}
SOURCE_MARKERS = ("fräsning", "svarvning", "meriterande", "kontrollmätning")


def tr(lang, message):
    return CATALOGS[lang].get(message, message)


def emit(event, **fields):
    print(event, json.dumps(fields, ensure_ascii=False), flush=True)


def picker(page):
    return page.locator("select.language-choice")


def assert_language(page, lang):
    expect(picker(page)).to_have_value(lang, timeout=60000)
    expect(page.locator("html")).to_have_attribute("lang", lang, timeout=60000)


def check_home(page, lang):
    open_page(page, ORIGIN)
    picker(page).select_option(lang)
    assert_language(page, lang)
    for width, height in ((390, 844), (1366, 850)):
        page.set_viewport_size({"width": width, "height": height})
        expect(page.get_by_role("heading", name=tr(lang, "International Job Board"), exact=True)).to_be_visible()
        expect(page.get_by_role("searchbox", name=tr(lang, "Find a country or territory"))).to_be_visible()
        expect(page.get_by_role("group", name=tr(lang, "Job filters"))).to_be_visible()
        expect(page.locator('select[name="visa"] option[value="sponsored"]')).to_have_text(
            tr(lang, "Visa sponsorship offered"))
        # Read-only: no credentials entered, no live account requests submitted.
        login = page.locator("header").get_by_role("button", name=tr(lang, "Log in"), exact=True)
        form = False
        if login.count():
            expect(login).to_be_visible()
            login.click()
            dialog = page.get_by_role("dialog")
            expect(dialog.get_by_label(tr(lang, "Email"), exact=True)).to_be_visible()
            expect(dialog.get_by_label(tr(lang, "Password"), exact=True)).to_be_visible()
            dialog.get_by_role("button", name=tr(lang, "Close"), exact=True).click()
            form = True
        emit("LANG HOME", language=lang, width=width, login_form_observed=form,
             heading=tr(lang, "International Job Board"), visa_filter=tr(lang, "Visa sponsorship offered"))


def check_widget(page, lang):
    # Do not load or inspect a publisher-controlled frame or its vacancy text.
    open_page(page, ORIGIN + "/?country=KM")
    assert_language(page, lang)
    frame_language = lang if lang in ("fr", "es") else "en"
    language_name = page.evaluate(
        "([lang, frame]) => new Intl.DisplayNames(lang, {type:'language'}).of(frame)",
        [lang, frame_language])
    section = page.locator("section.publisher-collection").filter(
        has=page.locator('iframe.publisher-widget[src*="humanitairejobs.org"]'))
    notice = section.get_by_test_id("publisher-original-language")
    frame = section.locator('iframe.publisher-widget[src*="humanitairejobs.org"]')
    for width, height in ((390, 844), (1366, 850)):
        page.set_viewport_size({"width": width, "height": height})
        expect(notice).to_be_visible(timeout=60000)
        expect(notice).to_contain_text(tr(lang, "Publisher interface language: {language}.").replace(
            "{language}", language_name), timeout=60000)
        expect(notice).to_contain_text(tr(lang, "This collection is supplied by the publisher. Listing text may be in its original language."))
        expect(frame).to_have_attribute("src", re.compile(r"(?:\?|&)langue=" + frame_language + r"(?:&|$)"))
        query = parse_qs(urlparse(frame.get_attribute("src")).query)
        assert query.get("pays") == ["COM"] and query.get("langue") == [frame_language], "publisher locale or market changed"
        source = section.locator('a[href="https://humanitairejobs.org/en/country/comoros/"]')
        expect(source).to_be_visible()
        emit("LANG WIDGET", language=lang, width=width, notice=notice.inner_text(),
             frame_language=frame_language, country="COM", source_url=source.get_attribute("href"),
             restricted_text_not_read=True)


def listing_response(response, lang, number):
    parsed = urlparse(response.url)
    q = parse_qs(parsed.query)
    return (parsed.path == "/api/jobs" and q.get("country") == ["US"]
            and q.get("lang") == [lang] and q.get("page") == [str(number)])


def detail_response(response, lang, jid):
    parsed = urlparse(response.url)
    return parsed.path == f"/api/jobs/{jid}" and parse_qs(parsed.query).get("lang") == [lang]


def verify_eeas(page, row, lang):
    jid = row["id"]
    case = EEAS[jid]
    assert row["source"] == "eeasus" and row["title"] == ORIGINALS[jid], "source/title differs"
    card = page.locator("article.job-card").filter(has=page.get_by_role("button", name=title_of(row), exact=True))
    expect(card).to_have_count(1, timeout=60000)
    rendered = card.locator(".job-title").inner_text()
    with page.expect_response(lambda resp: detail_response(resp, lang, jid), timeout=120000) as pending:
        card.get_by_role("button", name=tr(lang, "View details")).click()
    response = pending.value
    if response.status in (502, 503, 504):
        with page.expect_response(lambda resp: detail_response(resp, lang, jid), timeout=120000) as retry:
            page.get_by_role("dialog").get_by_role("button", name=tr(lang, "Try again")).click()
        response = retry.value
    assert response.ok, f"detail HTTP {response.status}"
    detail = response.json()
    dialog = page.get_by_role("dialog")
    expect(dialog.get_by_role("heading", level=2)).to_be_visible()
    shown = dialog.get_by_role("heading", level=2).inner_text()
    translation = detail.get("translation") or {}
    assert detail["id"] == jid and detail["source"] == "eeasus" and detail["title"] == ORIGINALS[jid]
    assert canonical(detail.get("apply_url")) == canonical(case["url"])
    toggled = False
    if shown != detail["title"]:
        dialog.get_by_role("button", name=tr(lang, "Show original"), exact=True).click()
        expect(dialog.get_by_role("heading", level=2)).to_have_text(detail["title"])
        dialog.get_by_role("button", name=tr(lang, "Show translation"), exact=True).click()
        expect(dialog.get_by_role("heading", level=2)).to_have_text(shown)
        toggled = True
    expect(dialog.get_by_role("link", name=tr(lang, "Apply on original site"))).to_have_attribute(
        "href", detail["apply_url"], timeout=15000)
    emit("LANG EEAS", language=lang, width=page.viewport_size["width"], id=jid, original=detail["title"],
         card=rendered, detail=shown, api_title=title_of(detail), missing=translation.get("missing"),
         complete=translation.get("complete"), revision=translation.get("revision"),
         original_toggle=toggled, apply_url=detail["apply_url"],
         description_available=bool(detail.get("description")))
    dialog.get_by_role("button", name=tr(lang, "Close"), exact=True).click()
    assert shown == rendered == title_of(detail), "card/detail/API wording differs"
    assert translation.get("language") == lang, "unexpected detail language"
    assert translation.get("complete") and not translation.get("missing"), "incomplete title"
    if lang == "en":
        assert shown == detail["title"], "English source title changed"
    else:
        assert shown != detail["title"] and toggled, "title remains original"
    if lang == "vi":
        assert shown == case["vi"], "previously verified Vietnamese rule regressed"


def check_eeas(page, lang, errors):
    # Bounded regional pages only, no scanning the global job index.
    seen = set()
    for number in range(1, 4):
        url = ORIGIN + "/?" + urlencode({"country": "US", "region": REGION, "page": number})
        with page.expect_response(lambda resp: listing_response(resp, lang, number), timeout=120000) as pending:
            open_page(page, url)
        response = pending.value
        assert response.ok, f"listing HTTP {response.status}"
        assert_language(page, lang)
        data = response.json()
        for row in data.get("jobs", []):
            jid = row.get("id")
            if jid not in EEAS or jid in seen:
                continue
            seen.add(jid)
            try:
                verify_eeas(page, row, lang)
            except Exception as error:
                errors.append((lang, f"EEAS {jid}", type(error).__name__ + ": " + str(error)[:400]))
                close = page.get_by_role("dialog").get_by_role("button", name=tr(lang, "Close"), exact=True)
                if close.count():
                    close.click(timeout=10000)
        if seen == set(EEAS) or number >= data.get("pages", 1):
            break
    for jid in set(EEAS) - seen:
        errors.append((lang, f"EEAS {jid}", "not found in bounded region pages; unverified"))
    page.reload(wait_until="domcontentloaded", timeout=60000)
    assert_language(page, lang)
    emit("LANG PERSISTENCE", language=lang, reload=True, exact_ids_found=sorted(seen))


def digest(text):
    return hashlib.sha256((text or "").encode()).hexdigest()


def check_cnc(page, lang, source_state, errors):
    # Serial exact reads; retry only incomplete fields. Compare the original
    # against one official JobTech record, not against a different employer.
    url = f"{ORIGIN}/api/jobs/{CNC_ID}?lang={lang}"
    def read():
        return read_public(lambda: page.request.get(url, timeout=120000))
    response = read()
    if response.status == 404:
        errors.append((lang, "CNC", "listing unavailable; unverified"))
        return
    assert response.ok, f"CNC detail HTTP {response.status}"
    for attempt in range(2):
        row = response.json()
        assert row["id"] == CNC_ID and row["source"] == "platsbanken" and row.get("apply_url") == CNC_URL
        original = row.get("description") or ""
        identity = (row["title"], digest(original), row.get("salary_text"))
        if not source_state:
            source_state["identity"] = identity
            source_state["publisher"] = publisher_check(row)
        assert identity == source_state["identity"], "original source changed during cohort"
        translation = row.get("translation") or {}
        fields = translation.get("fields") or {}
        shown = fields.get("description") or original
        missing = translation.get("missing") or []
        ranges = translation.get("original_description_ranges") or []
        complete = bool(translation.get("complete")) and not missing and not ranges
        emit("LANG CNC", language=lang, id=CNC_ID, read="first" if attempt == 0 else "retry",
             original_title=row["title"], title=title_of(row), revision=translation.get("revision"),
             publisher=source_state["publisher"], original_sha256=identity[1],
             missing=missing, original_description_ranges=ranges, complete=complete,
             original_range_excerpt=[{"range": [a, b],
                 "text": shown[a:b][:400] if not re.search(r"@|https?://|(?<!\w)\+?\d(?:[ .()-]*\d){6,}(?!\w)", shown[a:b])
                 else "[contact-bearing excerpt omitted]"} for a, b in ranges],
             original_salary=row.get("salary_text"), translated_salary=fields.get("salary_text"),
             source_excerpt=excerpt(original, SOURCE_MARKERS),
             translated_excerpt=excerpt(shown, MARKERS[lang] + ("CNC",)),
             observed_markers=[marker for marker in MARKERS[lang] if marker.casefold() in shown.casefold()])
        assert translation.get("language") == lang, "unexpected CNC reading language"
        if complete:
            break
        if attempt == 0:
            response = read()
            assert response.ok, f"CNC retry HTTP {response.status}"
    if not complete:
        errors.append((lang, "CNC", "incomplete description after retry"))
    if source_state["publisher"].get("status") != "matched":
        errors.append((lang, "CNC", "official source not matched"))
    # Markers locate evidence for independent language reading; they are not
    # a proof of qualification, conjunction or technical sense.


def main():
    errors = []
    source_state = {}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(locale="en-US", viewport={"width": 390, "height": 844})
        try:
            page = context.new_page()
            page.route("https://humanitairejobs.org/widget/**", lambda route: route.abort())
            prepare(page)
            expect(picker(page)).to_be_visible(timeout=60000)
            assert set(picker(page).locator("option").evaluate_all(
                "options => options.map(option => option.value)")) == {"auto", *LANGUAGES}
            for i, lang in enumerate(LANGUAGES):
                for label, test in (
                    ("home", lambda: check_home(page, lang)),
                    ("widget", lambda: check_widget(page, lang)),
                    ("EEAS", lambda: check_eeas(page, lang, errors)),
                    ("CNC", lambda: check_cnc(page, lang, source_state, errors)),
                ):
                    try:
                        if label in ("widget", "EEAS"):
                            page.set_viewport_size({"width": 390, "height": 844} if i % 2 == 0 else
                                                   {"width": 1366, "height": 850})
                        test()
                    except Exception as error:
                        errors.append((lang, label, type(error).__name__ + ": " + str(error)[:400]))
                        emit("LANG UNVERIFIED", language=lang, check=label, error=errors[-1][2])
                emit("LANG COHORT", language=lang, failures=[e for e in errors if e[0] == lang])
            open_page(page, ORIGIN)
            picker(page).select_option("auto")
            expect(picker(page)).to_have_value("auto")
            page.reload(wait_until="domcontentloaded", timeout=60000)
            expect(picker(page)).to_have_value("auto", timeout=60000)
            emit("LANG AUTOMATIC", selected="auto", effective=page.locator("html").get_attribute("lang"),
                 real_location_not_simulated=True)
        finally:
            context.close()
            browser.close()
    emit("LANG RESULT", attempted_languages=list(LANGUAGES), errors=errors,
         semantics="Independent review of captured clauses still required")
    assert not errors, "One or more applicant checks were incomplete or unverified"


if __name__ == "__main__":
    main()
