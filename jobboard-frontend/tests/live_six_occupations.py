"""Issue #258: bounded original-source and signed-out Vietnamese board checks.

No actual application, no publisher crawl, no job-specific production overrides.
The NC source check uses a single licensed government dataset request, without
saving descriptions or contact fields. Other publisher evidence is maintained
separately in docs/translation-provenance.jsonl.
"""
import argparse
import hashlib
import json
import re
import unicodedata
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import Request, urlopen

from playwright.sync_api import expect, sync_playwright
from live_reading_language import ORIGIN, open_page, open_detail, read_public
from live_eeas_sections import prepare
from live_exact_translation import expected_revision, title_of
from live_multilingual_audit import emit, assert_language, tr, wait_for_audit_revision

NC_ROOT = "https://drhfpnc.gouv.nc/sites/default/files/"
NC_DATA = "https://data.gouv.nc/api/explore/v2.1/catalog/datasets/avis-de-vacances-de-poste-avp-drhfpnc/records"
DFAT_KEY = "FA83F2A6-BBDB-B881-4D89-ED917FFBD96A"
# Case order prioritizes closing dates; the January 1 archivist precedes Hanoi.
CASES = (
    (177376, "NC", "drhfpnc", "Gestionnaire des carrières RH",
     "Chuyên viên quản lý quá trình công tác của nhân sự", NC_ROOT + "avp_65775-c1.pdf", ""),
    (177102, "CF", "eeascivilposts", "Nurse", "Điều dưỡng viên",
     "https://www.eeas.europa.eu/eeas/euam-rca-cfc-2-2026-call-contributions-european-union-advisory-mission-central-african-republic-euam_en", ""),
    (177377, "NC", "drhfpnc", "Gestionnaire recrutement", "Chuyên viên tuyển dụng",
     NC_ROOT + "avp_67097-c1.pdf", ""),
    (177375, "NC", "drhfpnc", "Archiviste", "Chuyên viên lưu trữ",
     NC_ROOT + "avp_63493-c1.pdf", ""),
    (172036, "VN", "dfatvn", "Senior Public Diplomacy Officer",
     "Cán bộ cấp cao phụ trách ngoại giao công chúng", None, "Hanoi"),
    (177097, "SX", "werkensx", "Objectmanager Sint Maarten",
     "Chuyên viên quản lý bất động sản – Sint Maarten",
     "https://www.werkenvoornederland.nl/vacatures/objectmanager-sint-maarten-RVB-2026-9013", ""),
)
NC_CASES = {
    65775: ("Gestionnaire des carrières RH", "2026-12-18",
            (r"carriere", r"dossier", r"administrati")),
    67097: ("Gestionnaire recrutement", "2026-12-25",
            (r"recrutement", r"candidatur|candidat")),
    63493: ("Archiviste", "2027-01-01",
            (r"archiv", r"class|collect|conserv|tri|versement")),
}


def folded(text):
    return "".join(c for c in unicodedata.normalize("NFD", text.casefold())
                   if not unicodedata.combining(c))


def check_nc_source():
    query = urlencode({"where": "id in (65775,67097,63493)", "limit": 3,
                       "select": "id,numero,libelleposte,lieutravail,acronymedirection,statut,datecloture,mission,activitesprincipales"})
    url = NC_DATA + "?" + query
    request = Request(url, headers={"Accept": "application/json",
                       "User-Agent": "iJobBoard translation QA (support@ijoboard.com)"})
    # No retry or alternate endpoint following a denial or rate limit.
    with urlopen(request, timeout=30) as response:
        payload = json.load(response)
    rows = payload["results"]
    assert payload["total_count"] == len(rows) == 3
    assert {r["id"] for r in rows} == set(NC_CASES)
    failures = []
    for row in rows:
        jid = row["id"]
        title, closes, markers = NC_CASES[jid]
        duties = " ".join(str(row.get(key) or "") for key in ("mission", "activitesprincipales"))
        observed = folded(duties)
        identity = (row["libelleposte"] == title and row["lieutravail"] == "Nouméa"
                    and row["acronymedirection"] == "DRHFPNC" and row["statut"] == "PUBLIE"
                    and row["datecloture"] == closes
                    and str(row.get("numero") or "").split("/")[0].endswith("-" + str(jid)))
        matched = [bool(re.search(marker, observed)) for marker in markers]
        emit("OCCUPATION NC SOURCE", id=jid, original=row["libelleposte"],
             deadline=row["datecloture"], identity=identity, duties_markers=matched,
             duties_sha256=hashlib.sha256(duties.encode()).hexdigest(), source=url)
        if not identity or not all(matched):
            failures.append(jid)
    assert not failures, f"NC identity or occupational duty evidence not verified: {failures}"


def canonical(url):
    p = urlparse(url or "")
    return p.scheme, p.netloc, p.path.rstrip("/")


def check_identity(row, case):
    jid, market, source, title, _, apply, _ = case
    assert row["id"] == jid and row["source"] == source and row["title"] == title
    if apply:
        assert canonical(row["apply_url"]) == canonical(apply), "publisher path changed"
    else:
        p = urlparse(row["apply_url"])
        assert p.scheme == "https" and p.netloc == "dfatcareers.nga.net.au"
        q = parse_qs(p.query)
        assert any(v.upper() == DFAT_KEY for k in ("jati", "jobid") for v in q.get(k, []))
    assert row.get("application_method") == "publisher"
    if jid == 177102:
        assert "CA 33" in (row.get("description") or ""), "mission post reference not corroborated"


def read_detail(page, jid):
    r = read_public(lambda: page.request.get(f"{ORIGIN}/api/jobs/{jid}?lang=vi", timeout=30000))
    assert r.ok, f"exact detail HTTP {r.status}; unverified"
    return r.json()


def matches_detail(response, jid):
    p = urlparse(response.url)
    return p.path == f"/api/jobs/{jid}" and parse_qs(p.query).get("lang") == ["vi"]


def locate_job(data, jid):
    matches = [(i, row) for i, row in enumerate(data.get("jobs", [])) if row.get("id") == jid]
    assert len(matches) <= 1, "duplicate vacancy on country page; unverified"
    return matches[0] if matches else None


def read_card(page, found, source, original):
    index, row = found
    assert row["source"] == source and row["title"] == original
    card = page.locator("article.job-card").nth(index)
    expect(card).to_be_visible(timeout=60000)
    title = card.locator(".job-title")
    expect(title).to_have_text(title_of(row), timeout=60000)
    return card, row, title.inner_text()


def check_case(page, case, baseline, revision, width, observed_revision):
    jid, market, source, original, expected, _, region = case
    page.set_viewport_size({"width": width, "height": 844})
    found = None
    for number in range(1, 4 if region else 2):
        params = {"country": market, "page": number}
        if region:
            params["region"] = region
        def listing(r):
            p = urlparse(r.url)
            q = parse_qs(p.query)
            return (p.path == "/api/jobs" and q.get("country") == [market]
                    and q.get("lang") == ["vi"] and q.get("page") == [str(number)]
                    and (not region or q.get("region") == [region]))
        with page.expect_response(listing, timeout=90000) as pending:
            open_page(page, ORIGIN + "/?" + urlencode(params))
        response = pending.value
        assert response.ok, f"country page HTTP {response.status}; unverified"
        data = response.json()
        found = locate_job(data, jid)
        if found or number >= data.get("pages", 1):
            break
    assert found, "exact vacancy missing from bounded country pages; unverified"
    results_url = page.url
    card, row, first_ui = read_card(page, found, source, original)
    first = title_of(row)
    detail = open_detail(page, card, lambda r: matches_detail(r, jid)).json()
    check_identity(detail, case)
    if source == "werkensx":
        # Record the actual public context of the prior failed title. Do not
        # infer an invented town, fetch private data or log the description.
        emit("OCCUPATION PROPERTY CONTEXT", id=jid, width=width,
             card={key: row.get(key) for key in ("source", "company", "country", "region")},
             detail={key: detail.get(key) for key in ("source", "company", "country", "region")},
             locations=detail.get("locations", []))
    dialog = page.get_by_role("dialog")
    heading = dialog.get_by_role("heading", level=2)
    expect(heading).to_have_text(title_of(detail), timeout=60000)
    settled = read_detail(page, jid)
    check_identity(settled, case)
    toggle = dialog.get_by_role("button", name=tr("vi", "Show original"), exact=True)
    toggled = False
    if toggle.count():
        toggle.click()
        expect(heading).to_have_text(original)
        dialog.get_by_role("button", name=tr("vi", "Show translation"), exact=True).click()
        expect(heading).to_have_text(title_of(detail), timeout=60000)
        toggled = True
    apply = dialog.get_by_role("link", name=tr("vi", "Apply on original site"))
    expect(apply).to_have_attribute("href", detail["apply_url"])
    shown_detail = heading.inner_text()
    dialog.get_by_role("button", name=tr("vi", "Close"), exact=True).click()
    # Closing a job opened from results may traverse browser history asynchronously.
    expect(dialog).not_to_be_visible(timeout=15000)
    expect(page).to_have_url(results_url, timeout=15000)
    with page.expect_response(listing, timeout=90000) as refreshed:
        page.reload(wait_until="domcontentloaded", timeout=60000)
    assert_language(page, "vi")
    response = refreshed.value
    assert response.ok, f"reloaded country page HTTP {response.status}; unverified"
    # The feed may have reordered since the first read. Never reuse the old index.
    found = locate_job(response.json(), jid)
    assert found, "exact vacancy missing from reloaded country page; unverified"
    _, reload_row, reload_ui = read_card(page, found, source, original)
    repeat = read_detail(page, jid)
    check_identity(repeat, case)
    rows = (row, detail, settled, repeat, reload_row)
    revisions = [r["translation"]["revision"] for r in rows]
    rendered = [first, title_of(detail), title_of(settled), title_of(repeat), title_of(reload_row)]
    emit("OCCUPATION BOARD", id=jid, source=source, original=original, width=width, baseline=baseline,
         revision=revisions, first_card=first_ui, first_detail=rendered[1], settled=rendered[2],
         reload=rendered[3], reload_card=reload_ui, displayed_detail=shown_detail, original_toggle=toggled,
         publisher_apply=detail["apply_url"], expected=expected,
         missing=[r["translation"].get("missing") for r in rows])
    assert len(set(revisions)) == 1, "deployment changed during case; unverified"
    assert all(r["translation"]["language"] == "vi" for r in rows)
    if observed_revision:
        assert revisions[0] == observed_revision, "deployment changed across cohort; unverified"
    if not baseline:
        assert revisions[0] == revision, "candidate not deployed"
        assert all(title == expected for title in rendered)
        assert first_ui == shown_detail == reload_ui == expected and toggled
        assert all("title" not in (r["translation"].get("missing") or []) and
                   not r["translation"].get("original_title_range") for r in rows)
    return revisions[0]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", action="store_true")
    parser.add_argument("--source-only", action="store_true")
    args = parser.parse_args()
    if args.source_only:
        check_nc_source()
        return
    revision = expected_revision()
    observed = None
    failures = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            for width in (390, 1366) if not args.baseline else (390,):
                context = browser.new_context(locale="en-US", viewport={"width": width, "height": 844})
                try:
                    page = context.new_page()
                    prepare(page)
                    if not args.baseline and observed is None:
                        wait_for_audit_revision(page, revision, (case[0] for case in CASES),
                                                attempts=10, delay=15, backoff=(5, 10))
                    for case in CASES:
                        try:
                            observed = check_case(page, case, args.baseline, revision, width, observed)
                        except Exception as exc:
                            failures.append((case[0], width, type(exc).__name__, str(exc)[:400]))
                            emit("OCCUPATION NOT VERIFIED", id=case[0], width=width, error=failures[-1][3])
                            if "deployment changed" in str(exc) or "candidate not deployed" in str(exc):
                                raise
                finally:
                    context.close()
        finally:
            browser.close()
    emit("OCCUPATION RESULT", baseline=args.baseline, revision=observed, failures=failures)
    assert not failures, "One or more exact occupation checks unverified"


if __name__ == "__main__":
    main()
