"""Read-only diagnostic for incomplete fields in source-matched listings.

Workflow success means observations were collected, not that every field is
translated. Preserve separate coverage, source and availability outcomes.
"""
import re
from time import monotonic, sleep

from playwright.sync_api import sync_playwright

from live_reading_language import ORIGIN, read_public, publisher_check
from live_eeas_sections import prepare, wait_for_revision
from live_exact_translation import expected_revision
from live_multilingual_audit import LANGUAGES, digest, emit
from live_pay_authorization import check_identity, AUTH_SOURCES, REVIEWED_AUTH, published_numbers, numbers

CASES = {
    137433: 31726605,
    103157: 31740933,
}
# Same identity through first/retry; compare previous published title and pay
# only when the original source fields have not changed.
CONTACT = re.compile(r"@|https?://|(?<!\w)\+?\d(?:[ .()-]*\d){6,}(?!\w)", re.I)


def bounded(value, limit=400):
    # Reveal only the known label, never the email/phone/address itself.
    if re.fullmatch(r"(?i:Email):[ \t]*[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,24}", value.strip()):
        return "Email: [address omitted]"
    if CONTACT.search(value):
        return "[contact-bearing excerpt omitted]"
    return value[:limit]


def snapshot(row, lang, jid, read, revision, identities, elapsed):
    t, comparison = check_identity(row, jid, revision, lang, identities)
    fields = t.get("fields") or {}
    original = row.get("description") or ""
    shown = fields.get("description") or original
    title = fields.get("title") or row["title"]
    missing = t.get("missing") or []
    ranges = t.get("original_description_ranges") or []
    # Offsets are into the rendered string. Do not treat an unreported span
    # as a translated field, or print an entire unbounded description.
    assert all(0 <= a < b <= len(shown) for a, b in ranges), "invalid original-description offsets"
    residual = [bounded(shown[a:b]) for a, b in ranges[:6]]
    if "description" in missing and not ranges:
        residual = [bounded(original)]
    original_title_range = t.get("original_title_range")
    if original_title_range:
        a, b = original_title_range
        assert 0 <= a < b <= len(title), "invalid original-title offsets"
    pay = fields.get("salary_text") or row.get("salary_text") or ""
    original_pay = row.get("salary_text") or ""
    protected = {}
    if jid == 137433:
        assert "salary_text" not in missing, "previously verified salary regressed"
        assert published_numbers(original_pay) == (published_numbers(pay) if pay == original_pay else numbers(pay, lang)), "salary figures changed"
        protected["salary"] = pay
    if jid == 103157:
        clauses = [s for s in AUTH_SOURCES[jid] if s in original]
        assert clauses, "previously checked authorization clause absent"
        expected = [s if lang == "en" else REVIEWED_AUTH[s][lang] for s in clauses]
        assert all(s in shown for s in expected), "authorization clause regressed"
        assert "sponsored" not in (row.get("support_facts") or []), "conflicting sponsorship label"
        protected["authorization"] = "matched"
    complete = bool(t.get("complete")) and not missing and not ranges
    emit("COVERAGE READ", id=jid, language=lang, read=read, elapsed_seconds=round(elapsed, 2),
         revision=t.get("revision"), source_url=row.get("apply_url"), publisher=comparison,
         source_sha=digest(original), original_title=bounded(row["title"]), title=bounded(title),
         title_unchanged=title == row["title"], company=bounded(row.get("company") or ""),
         original_title_range=original_title_range, missing=missing, complete=complete,
         original_description_ranges=ranges, untranslated_chars=sum(b-a for a,b in ranges) if ranges else
         len(original) if "description" in missing else 0,
         residual=residual, original_excerpt=bounded(original, 300),
         translated_excerpt=bounded(shown, 300), protected=protected)
    return complete


def main():
    revision = expected_revision()
    identities = {}
    outcomes, errors = [], []
    emit("COVERAGE EXPECTED", revision=revision)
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
            wait_for_revision(page, revision)
            # Serial reads, limited to exact IDs. No new publisher requests
            # beyond the one official-source comparison per listing.
            for jid in CASES:
                for lang in ("vi", "en", "zh-Hans", "zh-Hant"):
                    first_complete = None
                    try:
                        for label in ("first", "retry"):
                            start = monotonic()
                            response = read_public(lambda: page.request.get(
                                f"{ORIGIN}/api/jobs/{jid}?lang={lang}", timeout=120000))
                            if response.status == 404:
                                outcomes.append((jid, lang, "unavailable"))
                                emit("COVERAGE UNAVAILABLE", id=jid, language=lang, read=label)
                                break
                            assert response.ok, f"detail HTTP {response.status}"
                            row = response.json()
                            assert row.get("apply_url") == f"https://arbetsformedlingen.se/platsbanken/annonser/{CASES[jid]}"
                            complete = snapshot(row, lang, jid, label, revision, identities, monotonic()-start)
                            if label == "first":
                                first_complete = complete
                                if complete:
                                    outcomes.append((jid, lang, "first_complete"))
                                    break
                            else:
                                outcomes.append((jid, lang, "retry_complete" if complete else "persistent_missing"))
                    except Exception as error:
                        errors.append((jid, lang, type(error).__name__ + ": " + str(error)[:300]))
                        emit("COVERAGE NOT VERIFIED", id=jid, language=lang, reason=errors[-1][2])
        finally:
            context.close()
            browser.close()
    emit("COVERAGE RESULT", attempted=8, observed=outcomes, errors=errors,
         purpose="diagnostic evidence only; persistent_missing is not a translation pass")
    assert not errors, "One or more diagnostics could not be verified"
    assert len(outcomes) == 8, "incomplete diagnostic coverage"


if __name__ == "__main__":
    main()
