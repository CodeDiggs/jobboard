"""Serial, bounded audit of published salary and eligibility on known CC0 listings."""
import argparse
import json
import re
from time import sleep
from decimal import Decimal
from urllib.parse import urlencode, urlparse, parse_qs

from babel.numbers import parse_decimal
from playwright.sync_api import expect, sync_playwright

from live_reading_language import ORIGIN, read_public, open_page, publisher_check
from live_eeas_sections import prepare, wait_for_revision
from live_exact_translation import BACKEND, expected_revision
from live_multilingual_audit import LANGUAGES, tr, picker, assert_language, digest, emit

PAY = {
    137425: ("monthly_base", "Fast månadslön, grundlön:", 31717267),
    137479: ("monthly_optional", "Fast månadslön, grundlön:", 31785844),
    148935: ("annual", "Årslön:", None),
    148864: ("unspecified", "Lønnsnivå.", None),
    137433: ("separate_cap", "Salary based on qualifications and experience.", None),
}
AUTH = {117913: 31782880, 103157: 31740933}
REVIEWED_AUTH = json.loads((BACKEND / "data/reviewed_visa_sentences.json").read_text(encoding="utf-8"))
AUTH_SOURCES = {
    117913: [s for s in REVIEWED_AUTH if s.startswith("Practical requirements:")],
    103157: [s for s in REVIEWED_AUTH if "Swedish citizen" in s or "Swedish citizenship" in s],
}
# Independent surface forms for periods and modality; deliberately not the
# production pay-period regex. A novel equivalent requires review, not a pass.
MONTH = {
    "en": r"monthly|(?:per|pr|a) month", "cs": r"měsíčn", "de": r"monatsgehalt|monatlich",
    "es": r"mensual|por mes", "fr": r"mensuel|par mois", "ms": r"bulanan|sebulan|setiap bulan",
    "vi": r"hằng tháng|hàng tháng|mỗi tháng|theo tháng", "ja": r"月給|月額",
    "zh-Hans": r"月薪|每月", "zh-Hant": r"月薪|每月",
}
YEAR = {
    "en": r"annual|yearly|per year", "cs": r"roční|za rok", "de": r"jahresgehalt|jährlich",
    "es": r"anual|por año", "fr": r"annuel|par an", "ms": r"tahunan|setahun",
    "vi": r"hằng năm|hàng năm|mỗi năm", "ja": r"年俸|年額|年収",
    "zh-Hans": r"年薪|每年", "zh-Hant": r"年薪|每年",
}
OTHER_PERIOD = re.compile(r"hourly|per hour|/hour|za hodinu|hodinov[áé]|pro Stunde|Stundenlohn|por hora|par heure|sejam|per jam|mỗi giờ|theo giờ|時給|時薪|时薪|每小时|每小時|weekly|per week|týden|wöchentlich|semanal|hebdomadaire|seminggu|mỗi tuần|週給|周薪|週薪|daily|per day|denně|täglich|diario|journalier|sehari|mỗi ngày|日給|日薪", re.I)
OPTIONAL = {
    "en": r"possible", "cs": r"případně", "de": r"kann", "es": r"puede",
    "fr": r"peut", "ms": r"kemungkinan", "vi": r"có thể", "ja": r"場合があります",
    "zh-Hans": r"可能", "zh-Hant": r"可能",
}
CAP = {
    "en": r"up to|maximum", "cs": r"maximum", "de": r"höchstbetrag", "es": r"máximo",
    "fr": r"maximum", "ms": r"maksimum", "vi": r"tối đa", "ja": r"上限",
    "zh-Hans": r"最高|上限", "zh-Hant": r"上限|最高",
}
NUM = re.compile(r"\d+(?:[ \u00a0\u202f.,]\d+)*")
LOCALES = {"zh-Hans": "zh_Hans", "zh-Hant": "zh_Hant"}


def published_numbers(value):
    # The audited source disclosures use spaces for grouping and a comma for
    # cents, even in the English-language monthly-cap sentence.
    return [Decimal(re.sub(r"[ \u00a0\u202f]", "", m[0]).replace(",", "."))
            for m in NUM.finditer(value)]


def numbers(value, locale):
    return [parse_decimal(m[0], locale=LOCALES.get(locale, locale)) for m in NUM.finditer(value)]


def find(pat, value):
    return re.search(pat, value, re.I) is not None


def read_detail(page, jid, lang):
    response = read_public(lambda: page.request.get(f"{ORIGIN}/api/jobs/{jid}?lang={lang}", timeout=120000))
    if response.status == 404:
        raise AssertionError("listing unavailable (404); not verified")
    assert response.ok, f"detail HTTP {response.status}"
    return response.json()


def check_identity(row, jid, revision, lang, identities):
    assert row.get("source") == "platsbanken" and row.get("id") == jid, "unexpected source"
    translation = row.get("translation") or {}
    assert translation.get("language") == lang and translation.get("revision") == revision, "unexpected deployed translation revision/language"
    expected_publisher = PAY[jid][2] if jid in PAY else AUTH[jid]
    if expected_publisher is not None:
        assert row.get("apply_url") == f"https://arbetsformedlingen.se/platsbanken/annonser/{expected_publisher}", "publisher ID changed"
    identity = (row["title"], digest(row.get("description")), row.get("salary_text"), row.get("apply_url"),
                row.get("visa_type"), tuple(sorted(row.get("support_facts") or [])))
    if jid not in identities:
        comparison = publisher_check(row)
        identities[jid] = (identity, comparison)
    original, comparison = identities[jid]
    assert identity == original, "publisher fields changed during audit"
    assert comparison.get("status") == "matched", f"official source not matched: {comparison}"
    return translation, comparison


def check_pay(page, jid, lang, revision, identities):
    row = read_detail(page, jid, lang)
    t, comparison = check_identity(row, jid, revision, lang, identities)
    original = row.get("salary_text") or ""
    kind, prefix, _ = PAY[jid]
    assert original.startswith(prefix), "publisher salary wording changed"
    value = (t.get("fields") or {}).get("salary_text") or original
    emit("PAY EXACT", id=jid, language=lang, revision=t["revision"], title=row["title"],
         publisher=comparison, source_url=row["apply_url"], kind=kind, original=original, translated=value,
         missing=t.get("missing"), source_sha=identities[jid][0][1])
    assert "salary_text" not in (t.get("missing") or []), "salary remains incomplete"
    original_amounts = published_numbers(original)
    target_amounts = published_numbers(value) if value == original else numbers(value, lang)
    assert original_amounts == target_amounts, "amount or order changed"
    currency = "EUR" if kind.startswith("monthly") else "NOK"
    assert currency in value, "currency changed"
    assert not OTHER_PERIOD.search(value), "invented hourly/daily/weekly period"
    monthly, yearly = find(MONTH[lang], value), find(YEAR[lang], value)
    assert monthly == (kind.startswith("monthly") or kind == "separate_cap"), "monthly period changed"
    assert yearly == (kind == "annual"), "annual period changed"
    if kind == "monthly_optional":
        assert "eventuella erfarenhetstillägg" in original, "source allowance condition changed"
        assert find(OPTIONAL[lang], value), "optional allowance no longer conditional"
    if kind == "monthly_base":
        assert "eventuella" not in original, "source now includes an optional allowance"
    if kind == "separate_cap":
        assert re.search(r"up to .+ NOK pr month\.", original), "source cap wording changed"
        amounts = list(NUM.finditer(value))
        assert len(amounts) == 3, "expected range plus separate cap"
        assert not find(MONTH[lang], value[:amounts[1].end()]), "monthly period assigned to earlier range"
        assert find(CAP[lang], value[amounts[1].end():]), "cap omitted or assigned to range"
    return row, value


def check_authorization(page, jid, lang, revision, identities):
    row = read_detail(page, jid, lang)
    t, comparison = check_identity(row, jid, revision, lang, identities)
    original = row.get("description") or ""
    clauses = [sentence for sentence in AUTH_SOURCES[jid] if sentence in original]
    assert clauses, "previously verified authorization source clause not present"
    for read in ("first", "retry"):
        value = (t.get("fields") or {}).get("description") or original
        expected = [s if lang == "en" else REVIEWED_AUTH[s][lang] for s in clauses]
        missing_clauses = [s for s in expected if s not in value]
        emit("AUTH EXACT", id=jid, language=lang, read=read, revision=t["revision"],
             source_url=row["apply_url"], publisher=comparison, source_sha=digest(original),
             original_clauses=clauses, expected_clauses=expected,
             matched_clauses=len(expected)-len(missing_clauses), missing=t.get("missing"),
             ranges=t.get("original_description_ranges") or [], support_facts=row.get("support_facts"),
             visa_type=row.get("visa_type"))
        if not missing_clauses:
            break
        if read == "first":
            row = read_detail(page, jid, lang)
            t, comparison = check_identity(row, jid, revision, lang, identities)
    assert not missing_clauses, "work-authorization or sponsorship clause differs; inspect source and target"
    assert "sponsored" not in (row.get("support_facts") or []), "conflicting sponsorship support label"
    # Other unrelated incomplete passages remain visible in evidence; this
    # assertion concerns the exact authorization clauses, not full prose.


def check_card(page, jid, row, value, revision, width):
    # Åland is a small market; bounded public pages only. Verify the same ID,
    # not a similarly named replacement listing.
    page.set_viewport_size({"width": width, "height": 844 if width == 390 else 850})
    country = row.get("country_code") or "AX"
    region = row.get("region") or ""
    for number in range(1, 5):
        url = ORIGIN + "/?" + urlencode({"country": country, "region": region, "page": number})
        def match(response):
            p = urlparse(response.url)
            q = parse_qs(p.query)
            return p.path == "/api/jobs" and q.get("country") == [country] and q.get("page") == [str(number)] and q.get("lang") == ["vi"]
        with page.expect_response(match, timeout=120000) as pending:
            open_page(page, url)
        response = pending.value
        assert response.ok, f"card page HTTP {response.status}"
        data = response.json()
        found = next(((i, item) for i, item in enumerate(data.get("jobs", [])) if item["id"] == jid), None)
        if found is None:
            if number >= data.get("pages", 1):
                break
            continue
        index, item = found
        assert item.get("salary_text") == row.get("salary_text"), "original card salary changed"
        assert (item.get("translation") or {}).get("revision") == revision
        card = page.locator("article.job-card").nth(index)
        expect(card.locator(".pay")).to_have_text(value, timeout=60000)
        with page.expect_response(lambda resp: urlparse(resp.url).path == f"/api/jobs/{jid}" and
                                  parse_qs(urlparse(resp.url).query).get("lang") == ["vi"], timeout=120000) as detail:
            card.get_by_role("button", name=tr("vi", "View details")).click()
        assert detail.value.ok, f"detail HTTP {detail.value.status}"
        actual = detail.value.json()
        assert actual["id"] == jid and actual.get("apply_url") == row["apply_url"]
        dialog = page.get_by_role("dialog")
        pay = dialog.locator(".job-facts dt").filter(has_text=re.compile("^Lương$")).locator("xpath=following-sibling::dd[1]")
        expect(pay).to_have_text(value)
        dialog.get_by_role("button", name=tr("vi", "Show original"), exact=True).click()
        expect(pay).to_have_text(row["salary_text"])
        dialog.get_by_role("button", name=tr("vi", "Show translation"), exact=True).click()
        expect(pay).to_have_text(value)
        login = dialog.get_by_role("button", name=tr("vi", "Create a free account to apply"), exact=True)
        publisher = dialog.get_by_role("link", name=tr("vi", "Apply on original site"))
        method = actual.get("application_method")
        emit("PAY APPLY OBSERVED", id=jid, method=method,
             publisher_link=publisher.count() == 1, login_control=login.count() == 1)
        if method == "publisher":
            expect(publisher).to_have_attribute("href", actual["apply_url"])
            expect(login).to_have_count(0)
        else:
            expect(login).to_be_visible()
            expect(publisher).to_have_count(0)
        dialog.get_by_role("button", name=tr("vi", "Close"), exact=True).click()
        assert_language(page, "vi")
        emit("PAY BROWSER", id=jid, width=width, country=country, value=value,
             original_restored=True, application_method=method, guest_route_verified=True,
             apply_url=row["apply_url"])
        return
    raise AssertionError("exact salary card not found in bounded market pages; not verified")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--gateway-recheck", action="store_true",
                        help="Recheck only the two exact Simplified Chinese reads interrupted in PR 187 release")
    parser.add_argument("--expected-revision",
                        help="Explicit released revision for a targeted historical gateway recheck")
    args = parser.parse_args()
    if args.expected_revision and not args.gateway_recheck:
        parser.error("--expected-revision requires --gateway-recheck")
    revision = args.expected_revision or expected_revision()
    languages = ("zh-Hans",) if args.gateway_recheck else ("vi", *[code for code in LANGUAGES if code != "vi"])
    identities, failures = {}, []
    emit("PAY AUTH EXPECTED REVISION", revision=revision)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(locale="en-US", viewport={"width": 390, "height": 844})
        try:
            page = context.new_page()
            for attempt in range(4):
                try:
                    prepare(page)
                    break
                except AssertionError as error:
                    if attempt == 3 or not re.search(r"HTTP (502|503|504)$", str(error)):
                        raise
                    sleep(20)
            # Do not count observations during rollout as semantic failures.
            wait_for_revision(page, revision)
            # Serial exact requests only; the real visitor agreement is honored.
            for lang in languages:
                for jid in ((137433,) if args.gateway_recheck else PAY if lang == "vi" else (137479, 148864, 137433)):
                    try:
                        row, value = check_pay(page, jid, lang, revision, identities)
                        if lang == "vi" and jid in (137425, 137479):
                            check_card(page, jid, row, value, revision, 390 if jid == 137425 else 1366)
                    except Exception as error:
                        failures.append((lang, jid, type(error).__name__ + ": " + str(error)[:350]))
                        emit("PAY AUTH NOT VERIFIED", language=lang, id=jid, reason=failures[-1][2])
                for jid in ((117913,) if args.gateway_recheck else AUTH):
                    try:
                        check_authorization(page, jid, lang, revision, identities)
                    except Exception as error:
                        failures.append((lang, jid, type(error).__name__ + ": " + str(error)[:350]))
                        emit("PAY AUTH NOT VERIFIED", language=lang, id=jid, reason=failures[-1][2])
        finally:
            context.close()
            browser.close()
    emit("PAY AUTH RESULT", languages=list(languages), exact_source_ids=sorted(identities),
         attempted_pay=1 if args.gateway_recheck else 32,
         attempted_authorization=1 if args.gateway_recheck else 20, failures=failures,
         semantics="Review original/translated pay and checked source clauses independently.")
    assert not failures, "One or more exact salary or work-authorization checks not verified"


if __name__ == "__main__":
    main()
