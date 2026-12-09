"""Bounded, read-only production check for exact source-matched vacancies (issue 147)."""
import hashlib
import json
import re
from pathlib import Path
from time import sleep
from urllib.parse import urlencode, urlparse, parse_qs

from playwright.sync_api import expect, sync_playwright
from live_reading_language import ROOT, ORIGIN, read_public, open_page, open_detail, publisher_check

# Known source phrases are assertions, not translation overrides.
CASES = {
    161061: (31829574, ("quản lý dự án", "Karlstad"), ("ưu tiên", "phát triển sản phẩm", "các dự án quốc tế", "hoặc"), ("meriterande", "produktutveckling", "internationella projekt")),
    137331: (31803206, ("phụ tá điều dưỡng", "Parkgården"), ("phụ tá điều dưỡng", "Parkgården", "Dalum"), ("Just nu söker vi en undersköterska", "Parkgården", "Dalum")),
    162470: (31830340, (), ("Bạn có muốn làm việc tại địa phương Mjölby không?", "Điều kiện ưu tiên:"), ("Vill du jobba i Mjölby Kommun?", "Vi ser det som meriterande om du har:")),
    162566: (31830441, (), ("ưu tiên", "cả về phay lẫn tiện", "gia công CNC", "thay dụng cụ cắt", "đo kiểm kích thước", "kiểm tra chi tiết trong quá trình gia công"), ("fräsning", "svarvning", "kontrollmätning")),
    156184: (31823528, (), ("ưu tiên", "tiện hoặc phay", "đào tạo kỹ thuật", "nhân viên vận hành máy CNC"), ("svarvning eller fräsning", "teknisk utbildning")),
}
BACKEND = ROOT.parents[2] / "backend"


def expected_revision():
    # Match translation_progress.revision without loading application/model dependencies.
    files = [
        *sorted((BACKEND / "utils").glob("*translation*.py")),
        *[BACKEND / "utils" / n for n in (
            "employment_terms.py", "published_fields.py", "qualification_terms.py",
            "specialist_terms.py", "swedish_assignments.py", "swedish_schedules.py",
            "taiwan_pay.py", "source_policy.py",
        )],
        BACKEND / "utils" / "translation_progress.py",
        *sorted((BACKEND / "data").glob("reviewed_*.json")),
        *[BACKEND / "data" / n for n in (
            "description_headings.json", "occupation_terms.json", "translation_models.json",
        )],
        *sorted(ROOT.glob("*.json")),
        *sorted((ROOT / "messages").glob("*.json")),
    ]
    digest = hashlib.sha256(b"public-translation-progress-v1")
    for path in files:
        digest.update(path.name.encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def get(page, url):
    return read_public(lambda: page.request.get(url, timeout=120000))


def wait_for_deployed_revision(page, revision):
    # Main can advance before deployment; stale translations are not evidence.
    # Retain the first matching response for that vacancy's first-read check.
    active = list(CASES)
    for attempt in range(12):
        if not active:
            break
        jid = active[0]
        try:
            response = page.request.get(f"{ORIGIN}/api/jobs/{jid}?lang=vi", timeout=30000)
            if response.ok:
                row = response.json()
                actual = (row.get("translation") or {}).get("revision")
                print("DEPLOYED REVISION", actual, "expected", revision, flush=True)
                if actual == revision:
                    return jid, row
            else:
                print("DEPLOYMENT PROBE HTTP", response.status, "id", jid, flush=True)
                if response.status == 404:
                    active.pop(0)
                    continue
        except Exception as error:
            print("DEPLOYMENT PROBE", type(error).__name__, flush=True)
        if attempt < 11:
            sleep(20)
    raise AssertionError("Expected translator revision not observed; deployment verification blocked")


def excerpt(text, markers):
    # Do not log the full ad or contact details. Keep bounded semantic clauses.
    results = []
    for part in re.split(r"(?<=[.!?])\s+|[\r\n]+", text):
        if (any(marker.casefold() in part.casefold() for marker in markers)
                and not re.search(r"@|https?://|(?<!\w)\+?\d(?:[ .()-]*\d){6,}(?!\w)", part)):
            results.append(part[:600])
            if len(results) == 6:
                break
    return results


def title_of(row):
    return (row.get("translation", {}).get("fields", {}).get("title") or row["title"])


def detail_check(row, jid, label, revision):
    publisher_id, title_terms, terms, source_terms = CASES[jid]
    t = row.get("translation") or {}
    fields = t.get("fields") or {}
    description = fields.get("description") or row.get("description") or ""
    original = row.get("description") or ""
    title = fields.get("title") or row["title"]
    errors = []
    if row.get("id") != jid or row.get("source") != "platsbanken":
        errors.append("incorrect listing identity")
    if row.get("apply_url") != f"https://arbetsformedlingen.se/platsbanken/annonser/{publisher_id}":
        errors.append("unexpected publisher URL")
    if t.get("language") != "vi" or t.get("revision") != revision:
        errors.append("unexpected reading language or translation revision")
    if t.get("missing") or t.get("original_description_ranges") or not t.get("complete"):
        errors.append("incomplete translation")
    if not original or not fields.get("description"):
        errors.append("no translated description")
    for term in title_terms:
        if term.casefold() not in title.casefold():
            errors.append("title missing: " + term)
    for term in source_terms:
        if term.casefold() not in original.casefold():
            errors.append("source differs: " + term)
    for term in terms:
        if term.casefold() not in description.casefold():
            errors.append("description missing: " + term)
    for term in ("công đức", "phay và quay", "quay hoặc phay", "Vill du jobba i Mjölby Kommun?"):
        if term.casefold() in description.casefold():
            errors.append("known false/untranslated meaning: " + term)
    print("EXACT DETAIL", json.dumps({
        "id": jid, "read": label, "revision": t.get("revision"),
        "source_url": row.get("apply_url"), "original_title": row.get("title"), "title": title,
        "missing": t.get("missing"), "original_description_ranges": t.get("original_description_ranges") or [],
        "original_description_sha256": hashlib.sha256(original.encode()).hexdigest(),
        "translated_description_sha256": hashlib.sha256(description.encode()).hexdigest(),
        "source_excerpt": excerpt(original, source_terms), "translated_excerpt": excerpt(description, terms),
        # Capture the relevant employer wording when a semantic assertion fails.
        # Keep the evidence bounded and omit contact-bearing clauses.
        "preference_source": excerpt(original, ("merit", "fördel", "önskvärd", "önskemål", "plus")) if errors else [],
        "suspect_translation": excerpt(description, ("công đức", "phay và quay", "quay hoặc phay")) if errors else [],
        "original_salary": row.get("salary_text"), "translated_salary": fields.get("salary_text"),
        "errors": errors,
    }, ensure_ascii=False), flush=True)
    return errors


def locate_card(page, jid, region):
    # Query unlocalized summaries only; use ID ordering and bounded probes.
    # First page can contain featured offers; a failed search is explicitly
    # unverified, never a pass. Refresh may shift the selected page.
    params = {"country": "SE", "region": region, "page_size": 100}
    def summary(number):
        url = ORIGIN + "/api/jobs?" + urlencode(dict(params, page=number))
        response = get(page, url)
        assert response.ok, f"summary page {number}: HTTP {response.status}"
        return response.json()
    first = summary(1)
    lo, hi, number, data = 2, first["pages"], 1, first
    for _ in range(12):
        rows = data.get("jobs", [])
        for index, row in enumerate(rows):
            if row["id"] == jid:
                return ((number - 1) * 100 + index) // 25 + 1
        if number != 1:
            ids = [row["id"] for row in rows]
            if not ids:
                break
            if jid > max(ids):
                hi = number - 1
            elif jid < min(ids):
                lo = number + 1
            else:
                break
        if lo > hi:
            break
        number = (lo + hi) // 2
        data = summary(number)
    raise AssertionError(f"job {jid}: exact card not found in bounded region search")


def matching_list(response, number):
    parsed = urlparse(response.url)
    query = parse_qs(parsed.query)
    return (parsed.path == "/api/jobs" and query.get("country") == ["SE"]
            and query.get("lang") == ["vi"] and query.get("page") == [str(number)])


def check_card_and_dialog(page, jid, row, revision):
    region = row.get("region") or ""
    number = locate_card(page, jid, region)
    for candidate in dict.fromkeys((number, max(1, number - 1), number + 1)):
        url = ORIGIN + "/?" + urlencode({"country": "SE", "region": region, "page": candidate})
        with page.expect_response(lambda response: matching_list(response, candidate), timeout=120000) as pending:
            open_page(page, url)
        response = pending.value
        assert response.ok, f"localized summaries HTTP {response.status}"
        rows = response.json().get("jobs", [])
        found = next(((i, item) for i, item in enumerate(rows) if item["id"] == jid), None)
        if found is not None:
            break
    else:
        raise AssertionError(f"{jid}: card moved or no longer available")
    i, summary = found
    card = page.locator("article.job-card").nth(i)
    title = title_of(row)
    expect(card.locator(".job-title")).to_have_text(title_of(summary), timeout=90000)
    card_title = card.locator(".job-title").inner_text()
    assert summary.get("translation", {}).get("revision") == revision, "card revision differs"
    assert not summary.get("translation", {}).get("missing"), "card translation incomplete"
    assert card_title == title, f"card and exact detail title differ for {jid}"
    response = open_detail(page, card, lambda r: urlparse(r.url).path == f"/api/jobs/{jid}" and parse_qs(urlparse(r.url).query).get("lang") == ["vi"])
    detail = response.json()
    errors = detail_check(detail, jid, "browser", revision)
    dialog = page.get_by_role("dialog")
    expect(dialog.get_by_role("heading", level=2)).to_have_text(title, timeout=90000)
    if detail.get("description"):
        expect(dialog.locator(".description")).to_have_text(detail["translation"]["fields"].get("description", detail["description"]), timeout=90000)
    dialog.get_by_role("button", name="Xem bản gốc", exact=True).click()
    expect(dialog.get_by_role("heading", level=2)).to_have_text(detail["title"])
    if detail.get("description"):
        expect(dialog.locator(".description")).to_have_text(detail["description"])
    dialog.get_by_role("button", name="Xem bản dịch", exact=True).click()
    expect(dialog.get_by_role("heading", level=2)).to_have_text(title)
    # The anonymous applicant must see the actual application policy. Do not
    # mistake an intentional sign-in gate for a missing publisher link.
    assert detail.get("apply_url") == row["apply_url"]
    if detail.get("application_method") == "publisher":
        apply = dialog.get_by_role("link", name=re.compile("Ứng tuyển trên trang đăng tin gốc"))
        expect(apply).to_have_attribute("href", row["apply_url"], timeout=15000)
        application_ui = "publisher_link_verified"
    else:
        sign_in = dialog.get_by_role("button", name="Đăng nhập để ứng tuyển", exact=True)
        expect(sign_in).to_be_visible(timeout=15000)
        expect(dialog.get_by_role("link", name=re.compile("Ứng tuyển trên trang đăng tin gốc"))).to_have_count(0)
        application_ui = "anonymous_sign_in_gate_verified; publisher URL matched in detail API"
    print("EXACT BROWSER", json.dumps({"id": jid, "viewport": page.viewport_size,
        "card_title": card_title, "detail_title": title, "original_toggle": True,
        "apply_url": row["apply_url"], "application_method": detail.get("application_method"),
        "application_ui": application_ui, "errors": errors}, ensure_ascii=False), flush=True)
    dialog.get_by_role("button", name="Đóng", exact=True).click()
    expect(page.locator("select.language-choice")).to_have_value("vi")
    return errors


def main():
    failures = []
    revision = expected_revision()
    print("EXPECTED TRANSLATOR REVISION", revision, flush=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context(locale="en-US", viewport={"width": 390, "height": 844})
        try:
            page = context.new_page()
            open_page(page, ORIGIN)
            if page.locator('form[action="/agreement"]').count():
                # Same reviewed edition and anonymous test acceptance as the existing smoke.
                terms_dir = BACKEND / "data" / "visitor_terms" / "2026-12-08"
                texts = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in terms_dir.glob("*.json")}
                edition = "2026-12-08." + hashlib.sha256(json.dumps(texts, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
                assert page.locator('input[name="edition"]').input_value() == edition, "unreviewed agreement edition"
                page.get_by_role("checkbox").check()
                with page.expect_response(lambda r: r.request.method == "POST" and r.url == ORIGIN + "/agreement") as receipt:
                    page.locator('button[value="accept"]').click()
                assert receipt.value.status == 303
                open_page(page, ORIGIN)
            page.locator("select.language-choice").select_option("vi")
            ready_id, ready_row = wait_for_deployed_revision(page, revision)
            for jid in CASES:
                errors = []
                try:
                    url = f"{ORIGIN}/api/jobs/{jid}?lang=vi"
                    if jid == ready_id:
                        row = ready_row
                    else:
                        first = get(page, url)
                        if first.status == 404:
                            failures.append((jid, "listing unavailable (404); not verified"))
                            print("EXACT UNAVAILABLE", jid, flush=True)
                            continue
                        assert first.ok, f"first detail: HTTP {first.status}"
                        row = first.json()
                    errors = detail_check(row, jid, "first", revision)
                    second = get(page, url)
                    assert second.ok, f"retry: HTTP {second.status}"
                    retry = second.json()
                    errors += detail_check(retry, jid, "retry", revision)
                    for key in ("title", "description", "salary_text", "apply_url"):
                        if row.get(key) != retry.get(key):
                            errors.append("original changed between reads: " + key)
                    publisher = publisher_check(retry)
                    print("EXACT PUBLISHER", jid, json.dumps(publisher), flush=True)
                    if publisher.get("status") != "matched":
                        errors.append("publisher comparison not matched")
                    page.set_viewport_size({"width": 1366, "height": 900} if jid in (162566, 156184) else {"width": 390, "height": 844})
                    errors += check_card_and_dialog(page, jid, retry, revision)
                    if errors:
                        failures.append((jid, errors))
                    else:
                        print("EXACT PASS", jid, flush=True)
                except Exception as error:
                    # Preserve semantic/API failures even if a later browser step fails.
                    errors.append(type(error).__name__ + ": " + str(error)[:500])
                    failures.append((jid, errors))
                    print("EXACT NOT VERIFIED", jid, json.dumps(errors, ensure_ascii=False), flush=True)
        finally:
            context.close()
            browser.close()
    print("EXACT RESULT", json.dumps({"attempted": len(CASES), "failures": failures}, ensure_ascii=False), flush=True)
    assert not failures, "One or more exact production cases were not verified"


if __name__ == "__main__":
    main()
