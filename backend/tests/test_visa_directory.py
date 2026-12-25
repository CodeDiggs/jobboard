import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

from agreed_client import agreed_client
from app import create_app
from routes.visa_directory import TRANSLATIONS, UI
from utils.countries import COUNTRIES
from utils.visa_monitor import (GUIDES, apply_failure, apply_success, empty_state,
                                fingerprint, snapshot, pdf_snapshot, load_state, save_state, CheckFailure, run_due)


def display_order(claims):
    """Claims keyed by topic in the order the guide page shows them: work first."""
    return {c["topic"]: c for c in sorted(claims, key=lambda c: c["topic"] != "work")}


class VisaMonitorTests(unittest.TestCase):
    def setUp(self):
        self.state = empty_state()
        self.source = GUIDES["GB"]["sources"][0]
        self.claim = GUIDES["GB"]["claims"][0]
        self.now = 1796774400
        self.before = "a" * 64
        self.after = "b" * 64
        self.entry = dict(country="GB", source=self.source["id"], claim=self.claim["id"],
                          before=self.before, after=self.after, affected="Fixture applicants",
                          summary="Fixture change, never publish to production",
                          heading="Fixture heading", url=self.source["url"], announced="2026-12-01",
                          effective="2027-01-01", replacements={self.claim["id"]: {"en": "Fixture new rule"}},
                          reviewed="2026-12-09")

    def test_baseline_unknown_review_and_exact_approved_transition(self):
        self.assertEqual(apply_success(self.state, "GB", self.source, {"digest": self.before, "fee": "135"}, self.now), "baseline")
        self.assertEqual(self.state["updates"], {})
        self.assertEqual(apply_success(self.state, "GB", self.source, self.after, self.now + 1, []), "review")
        self.assertEqual(self.state["updates"], {})
        self.assertEqual(apply_success(self.state, "GB", self.source, self.after, self.now + 2, [self.entry]), "published")
        self.assertEqual(apply_success(self.state, "GB", self.source, self.after, self.now + 3, [self.entry]), "unchanged")
        self.assertEqual(len(self.state["updates"]), 1)
        self.assertEqual(self.state["overrides"][self.claim["id"]][-1]["text"], self.entry["replacements"][self.claim["id"]])

    def test_formatting_edits_do_not_change_digest(self):
        text = "Standard Visitor eligibility depends on the applicant and the purpose of their journey. Check the official conditions."
        a = "<main><p>" + text + "</p></main>"
        b = "<main><div class='new'><p>Standard Visitor  eligibility depends on the applicant and the purpose of their journey. \nCheck the official conditions.</p></div><nav>new menu</nav></main>"
        self.assertEqual(fingerprint(a, "Standard Visitor"), fingerprint(b, "Standard Visitor"))
        self.assertNotEqual(fingerprint(a, "Standard Visitor"), fingerprint(a.replace("journey", "stay"), "Standard Visitor"))

    def test_isolated_official_fee_change_is_automatic(self):
        body = ("<main><p>Standard Visitor information for people planning their journey. "
                "A Standard Visitor visa costs £135 for up to 6 months.</p></main>")
        before = snapshot(body, "Standard Visitor", "gb-visitor")
        after = snapshot(body.replace("£135", "£140"), "Standard Visitor", "gb-visitor")
        self.assertEqual(apply_success(self.state, "GB", self.source, before, self.now), "baseline")
        self.assertEqual(apply_success(self.state, "GB", self.source, after, self.now + 1), "published")
        self.assertEqual(apply_success(self.state, "GB", self.source, after, self.now + 2), "unchanged")
        self.assertEqual(len(self.state["updates"]), 1)
        item = next(iter(self.state["updates"].values()))
        self.assertIsNone(item["effective"])
        self.assertIn("£140", self.state["overrides"]["gb-entry"][-1]["text"]["en"])
        self.assertIn("140 bảng Anh", self.state["overrides"]["gb-entry"][-1]["text"]["vi"])
        ambiguous = snapshot(body.replace("£135", "£145").replace("journey", "stay"),
                             "Standard Visitor", "gb-visitor")
        self.assertEqual(apply_success(self.state, "GB", self.source, ambiguous, self.now + 3), "review")
        self.assertEqual(len(self.state["updates"]), 1)

    def visitor_price(self, amount):
        body = ("<main><p>Standard Visitor information for people planning their journey. "
                f"A Standard Visitor visa costs £{amount} for up to 6 months.</p></main>")
        return snapshot(body, "Standard Visitor", "gb-visitor")

    def test_ambiguous_visitor_fee_keeps_the_baseline_and_claim(self):
        for amount in ("1,,40", "1,40", "140,", "0135", "0140", "0", "0.00", "140.5", "135.00"):
            with self.subTest(amount=amount):
                state = empty_state()
                before, after = self.visitor_price("135"), self.visitor_price(amount)
                self.assertEqual(apply_success(state, "GB", self.source, before, self.now), "baseline")
                self.assertEqual(apply_success(state, "GB", self.source, after, self.now + 1), "review")
                row = state["sources"]["gb-visitor"]
                self.assertEqual((row["baseline"], row["pending"]), (before["digest"], after["digest"]))
                self.assertFalse(state["updates"])
                self.assertFalse(state["overrides"])
                self.assertEqual(apply_success(state, "GB", self.source, before, self.now + 2), "unchanged")
                self.assertNotIn("pending", row)

    def test_visitor_fee_needs_a_real_matching_context_digest(self):
        for context in (None, "", "unverified"):
            with self.subTest(context=context):
                state = empty_state()
                before, after = self.visitor_price("135"), self.visitor_price("140")
                for snapshot_data in (before, after):
                    if context is None:
                        snapshot_data.pop("context")
                    else:
                        snapshot_data["context"] = context
                apply_success(state, "GB", self.source, before, self.now)
                self.assertEqual(apply_success(state, "GB", self.source, after, self.now + 1), "review")
                self.assertFalse(state["updates"])

    def test_visitor_fee_localizes_pence_and_rejects_regrouping(self):
        apply_success(self.state, "GB", self.source, self.visitor_price("135"), self.now)
        for step, (price, expected) in enumerate((("1,140.50", "published"), ("1140.50", "review"),
                                                  ("140.50", "published"), ("135", "published")), 1):
            self.assertEqual(apply_success(self.state, "GB", self.source, self.visitor_price(price),
                                           self.now + step), expected)
        versions = self.state["overrides"]["gb-entry"]
        self.assertEqual(len(versions), 3)
        for version, en, vi in zip(versions, ("£1,140.50", "£140.50", "£135"),
                                   ("1.140,50 bảng Anh", "140,50 bảng Anh", "135 bảng Anh")):
            self.assertIn(en, version["text"]["en"])
            self.assertIn(vi, version["text"]["vi"])

    def test_visitor_fee_does_not_replace_part_of_a_different_price(self):
        claim = next(c for c in GUIDES["GB"]["claims"] if c["id"] == "gb-entry")
        for lang, token, other in (("en", "£135", "£1350"), ("en", "£135", "£135.50"),
                                   ("vi", "135 bảng Anh", "1.135 bảng Anh")):
            with self.subTest(other=other), patch.dict(claim["text"], {lang: claim["text"][lang].replace(token, other)}):
                state = empty_state()
                apply_success(state, "GB", self.source, self.visitor_price("135"), self.now)
                self.assertEqual(apply_success(state, "GB", self.source, self.visitor_price("140"),
                                               self.now + 1), "review")
                self.assertFalse(state["overrides"])

    def test_repeated_automatic_fee_change_is_a_new_occurrence(self):
        body = ("<main><p>Standard Visitor information for people planning their journey. "
                "A Standard Visitor visa costs £135 for up to 6 months.</p></main>")
        low = snapshot(body, "Standard Visitor", "gb-visitor")
        high = snapshot(body.replace("£135", "£140"), "Standard Visitor", "gb-visitor")
        self.assertEqual(apply_success(self.state, "GB", self.source, low, self.now), "baseline")
        for index, observation in enumerate((high, low, high, low, high), 1):
            self.assertEqual(apply_success(self.state, "GB", self.source, observation,
                                           self.now + index * 2), "published")
            self.assertEqual(apply_success(self.state, "GB", self.source, observation,
                                           self.now + index * 2 + 1), "unchanged")
            self.assertEqual(len(self.state["updates"]), index)
            text = self.state["overrides"]["gb-entry"][-1]["text"]
            self.assertIn("£" + observation["fee"], text["en"])
            self.assertIn(observation["fee"] + " bảng Anh", text["vi"])
        self.assertEqual(len({v["event"] for v in self.state["overrides"]["gb-entry"]}), 5)

    def test_legacy_gb_event_ids_survive_restart_and_recurrence(self):
        body = ("<main><p>Standard Visitor information for people planning their journey. "
                "A Standard Visitor visa costs £135 for up to 6 months.</p></main>")
        low = snapshot(body, "Standard Visitor", "gb-visitor")
        high = snapshot(body.replace("£135", "£140"), "Standard Visitor", "gb-visitor")
        apply_success(self.state, "GB", self.source, low, self.now)
        apply_success(self.state, "GB", self.source, high, self.now + 1)
        apply_success(self.state, "GB", self.source, low, self.now + 2)
        original = set(self.state["updates"])
        self.state["sources"][self.source["id"]].pop("last_event")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.json"
            save_state(path, self.state)
            restored = load_state(path)
            self.assertEqual(apply_success(restored, "GB", self.source, high, self.now + 3), "published")
            self.assertTrue(original < set(restored["updates"]))
            self.assertEqual(len(restored["updates"]), 3)
            save_state(path, restored)
            again = load_state(path)
            self.assertEqual(apply_success(again, "GB", self.source, high, self.now + 4), "unchanged")
            self.assertEqual(len(again["updates"]), 3)

    def test_repeated_editorial_transition_requires_fresh_occurrence_approval(self):
        entry = dict(self.entry, effective=None)
        back = dict(entry, before=self.after, after=self.before, summary="Fixture restored rule",
                    replacements={self.claim["id"]: self.claim["text"]})
        apply_success(self.state, "GB", self.source, {"digest": self.before, "fee": "135"}, self.now)
        self.assertEqual(apply_success(self.state, "GB", self.source, self.after,
                                       self.now + 1, [entry]), "published")
        self.assertEqual(apply_success(self.state, "GB", self.source, self.before,
                                       self.now + 2, [back]), "published")
        row = self.state["sources"][self.source["id"]]
        self.assertEqual(apply_success(self.state, "GB", self.source, self.after,
                                       self.now + 3, [entry, back]), "review")
        self.assertEqual(row["baseline"], self.before)
        self.assertEqual(len(self.state["updates"]), 2)
        wrong = dict(entry, previous_event="not-current")
        self.assertEqual(apply_success(self.state, "GB", self.source, self.after,
                                       self.now + 4, [entry, wrong]), "review")
        fresh = dict(entry, previous_event=row["last_event"], summary="Fixture new occurrence")
        self.assertEqual(apply_success(self.state, "GB", self.source, self.after,
                                       self.now + 5, [entry, fresh]), "published")
        self.assertEqual(apply_success(self.state, "GB", self.source, self.after,
                                       self.now + 6, [entry, fresh]), "unchanged")
        self.assertEqual(len(self.state["updates"]), 3)
        self.assertEqual(self.state["overrides"][self.claim["id"]][-1]["text"],
                         fresh["replacements"][self.claim["id"]])

    def test_reviewed_form_content_and_required_passages(self):
        body = ("<body><main>Navigation shell</main><form><article>"
                "<h2>Official exemptions</h2><p>Passport holders must meet the entry "
                "conditions and immigration requirements listed for their country.</p>"
                "</article><button>Submit</button></form></body>")
        with self.assertRaises(ValueError):
            snapshot(body, "Official exemptions")
        before = snapshot(body, "Official exemptions", root_selector="body",
                          keep_forms=True, required=["immigration requirements"])
        self.assertEqual(before, snapshot(body.replace("Submit", "Continue"),
                         "Official exemptions", root_selector="body", keep_forms=True,
                         required=["immigration requirements"]))
        self.assertNotEqual(before, snapshot(body.replace("Passport holders", "Residents"),
                            "Official exemptions", root_selector="body", keep_forms=True,
                            required=["immigration requirements"]))
        with self.assertRaises(ValueError):
            snapshot(body, "Official exemptions", root_selector="body",
                     keep_forms=True, required=["Missing substantive passage"])

    def test_schiphol_rule_body_does_not_depend_on_a_removed_heading(self):
        source = next(s for s in GUIDES["NL"]["sources"] if s["id"] == "nl-transit-rule-body")
        # Synthetic CMS fixture, not an assertion about the production DOM.
        body = ("<body><form><article><button>I have an airport transit visa</button>"
                "<p>" + source["anchor"] + ".</p><p>You must leave the transit zone "
                "if you need to " + source["required"][0] + " or transfer to an "
                + source["required"][1] + ".</p></article></form></body>")
        kwargs = dict(root_selector=source["root_selector"], keep_forms=source["keep_forms"])
        with self.assertRaisesRegex(ValueError, r"required\[0\]"):
            snapshot(body, "you cannot go through passport control", required=[
                "I have an airport transit visa", "collect your own luggage"], **kwargs)
        observed = snapshot(body, source["anchor"], required=source["required"], **kwargs)
        for passage, replacement, diagnostic in (
                ("cannot go through passport control", "can go through passport control", "anchor"),
                (source["required"][0], "collect a boarding pass", r"required\[0\]"),
                (source["required"][1], "onward flight outside Schengen", r"required\[1\]")):
            with self.subTest(passage=passage):
                with self.assertRaisesRegex(ValueError, diagnostic):
                    snapshot(body.replace(passage, replacement), source["anchor"],
                             required=source["required"], **kwargs)
        with self.assertRaisesRegex(ValueError, "insufficient document text"):
            snapshot("<body>Service unavailable</body>", source["anchor"], **kwargs)
        previous = dict(source, id="nl-transit-body")
        apply_failure(self.state, "NL", previous, ValueError("expected official passage not found"), self.now)
        failure = dict(self.state["sources"][previous["id"]])
        self.assertEqual(apply_success(self.state, "NL", source, observed, self.now + 1), "baseline")
        self.assertEqual(self.state["sources"][previous["id"]], failure)
        self.assertEqual(self.state["updates"], {})
        self.assertEqual(self.state["overrides"], {})

    def test_new_law_sources_establish_baselines_without_notices(self):
        ids = {
            "AU": {"au-bridging-2026-law", "au-onshore-charge-2026-law", "au-student-reform-2026-law"},
            "VN": {"vn-exemption-325-government"},
        }
        for code, selected in ids.items():
            sources = [source for source in GUIDES[code]["sources"] if source["id"] in selected]
            self.assertEqual({source["id"] for source in sources}, selected)
            for source in sources:
                self.assertNotEqual(source.get("monitoring"), "manual")
                fixture = "<body><main><p>" + " ".join([source["anchor"], *source["required"]]) +                     " This is a synthetic validation fixture, not legal evidence.</p></main></body>"
                observed = snapshot(fixture, source["anchor"], source["id"],
                                    root_selector=source.get("root_selector"),
                                    keep_forms=source.get("keep_forms", False),
                                    required=source["required"])
                self.assertEqual(apply_success(self.state, code, source, observed, self.now), "baseline")
                self.assertEqual(apply_success(self.state, code, source, observed, self.now + 1), "unchanged")
        self.assertEqual(self.state["updates"], {})
        self.assertEqual(self.state["overrides"], {})
        self.assertEqual(self.state["verified"], {})

    def test_pdf_text_and_metadata_changes(self):
        from unittest.mock import Mock
        text = "Official permit requirements. Workers must obtain authorization before they begin employment in this country."
        reader = Mock(is_encrypted=False, pages=[Mock()])
        reader.pages[0].extract_text.return_value = text
        with patch("pypdf.PdfReader", return_value=reader):
            before = pdf_snapshot(b"%PDF-1.7 original", "Official permit")
            reader.pages[0].extract_text.return_value = text.replace("Workers must", "Workers  must\n")
            self.assertEqual(before, pdf_snapshot(b"%PDF-1.7 metadata changed", "Official permit"))
            reader.pages[0].extract_text.return_value = text.replace("authorization", "a work permit")
            self.assertNotEqual(before, pdf_snapshot(b"%PDF-1.7 amended", "Official permit"))
            with self.assertRaises(ValueError):
                pdf_snapshot(b"%PDF-1.7 unrelated", "Unrelated law")
        with self.assertRaises(ValueError):
            pdf_snapshot(b"<html>error</html>", "Official permit")

    def test_failed_check_keeps_last_verified_guide_and_feed(self):
        apply_success(self.state, "GB", self.source, {"digest": self.before, "fee": "135"}, self.now)
        apply_success(self.state, "GB", self.source, self.after, self.now + 1, [self.entry])
        row = self.state["sources"][self.source["id"]]
        before = row["last_success"]
        apply_failure(self.state, "GB", self.source, CheckFailure("HTTP 429", 7200), self.now + 2)
        self.assertEqual(row["last_success"], before)
        self.assertEqual(row["baseline"], self.after)
        self.assertGreaterEqual(row["next_due"], self.now + 7202)
        self.assertEqual(len(self.state["updates"]), 1)
        self.assertEqual(self.state["overrides"][self.claim["id"]][-1]["text"], self.entry["replacements"][self.claim["id"]])

    def test_access_holds_and_cooldowns_across_runs(self):
        from email.utils import formatdate
        from unittest.mock import MagicMock
        for status in (401, 403, 429, 503):
            for on_robots in (False, True):
                with self.subTest(status=status, robots=on_robots), tempfile.TemporaryDirectory() as tmp:
                    path = Path(tmp) / "monitor.json"
                    a = dict(id="a", url="https://example.invalid/a", anchor="Rule")
                    b = dict(id="b", url="https://EXAMPLE.invalid:443/b", anchor="Rule")
                    c = dict(id="c", url="https://example.invalid/c", anchor="Rule")
                    other = dict(id="other", url="https://other.invalid/d", anchor="Rule")
                    guides = {"GB": {"sources": [a]}, "IE": {"sources": [b, c, other]}}
                    state = empty_state()
                    for src in (a, b):
                        apply_success(state, "GB" if src is a else "IE", src, self.before, self.now - 86400)
                    apply_success(state, "IE", b, self.after, self.now - 86100, [])
                    history = state["sources"]["b"].copy()
                    save_state(path, state)
                    calls = []
                    retry = (formatdate(self.now + 7200, usegmt=True) if on_robots else " 7200 ")
                    recovered = False

                    def response(url, **kwargs):
                        calls.append(url)
                        self.assertFalse(kwargs["allow_redirects"])
                        robots = url.endswith("/robots.txt")
                        blocked = not recovered and "other.invalid" not in url and robots == on_robots
                        r = MagicMock(status_code=status if blocked else 404 if robots else 200,
                                      headers={"Retry-After": retry, "Content-Type": "text/html"})
                        r.__enter__.return_value = r
                        r.iter_content.return_value = [b"<main>" + b"Rule " * 25 + b"</main>"]
                        return r

                    with patch.dict(GUIDES, guides, clear=True), patch("requests.Session.get", side_effect=response), \
                            patch("utils.visa_monitor.time.sleep"), patch("utils.visa_monitor.time.time",
                                                                        return_value=self.now + 0.25):
                        run_due(path, clock=lambda: self.now)
                        expected = ["https://example.invalid/robots.txt"] + ([] if on_robots else [a["url"]])
                        self.assertEqual(calls, expected + ["https://other.invalid/robots.txt", other["url"]])
                        calls.clear()
                        for delta in (300, 7199):
                            run_due(path, clock=lambda: self.now + delta)
                        self.assertEqual(calls, [])
                        saved = load_state(path)
                        self.assertEqual(saved["sources"]["a"]["error"], f"HTTP {status}")
                        self.assertEqual(saved["sources"]["a"]["baseline"], self.before)
                        self.assertEqual(saved["sources"]["b"], history)
                        self.assertNotIn("c", saved["sources"])
                        self.assertEqual(saved["updates"], {})
                        self.assertEqual(saved["overrides"], {})
                        recovered = True
                        if status in (401, 403):
                            run_due(path, clock=lambda: self.now + 30 * 86400)
                            self.assertEqual(calls, ["https://other.invalid/robots.txt", other["url"]])
                            self.assertEqual(load_state(path)["sources"]["a"], saved["sources"]["a"])
                        else:
                            run_due(path, clock=lambda: self.now + 7200)
                            self.assertEqual(calls, ["https://example.invalid/robots.txt", a["url"], b["url"], c["url"]])
                            self.assertEqual(load_state(path)["updates"], {})

    def test_legacy_holds_use_latest_deadline_and_refusals_win(self):
        from utils.visa_monitor import origin_holds
        host = "https://example.invalid"
        for key, reason, delay in (("long", "HTTP 429", 8000), ("short", "HTTP 503", 4200),
                                   ("redirect", "HTTP 302", 86400), ("path", "robots.txt disallows access", 86400)):
            apply_failure(self.state, "GB", dict(id=key, url=f"{host}/{key}"), CheckFailure(reason, delay), self.now)
        self.assertEqual(origin_holds(self.state, self.now)[host]["until"], self.now + 8000)
        self.assertEqual(origin_holds(self.state, self.now + 8000), {})
        apply_failure(self.state, "GB", dict(id="deny", url=host + "/denied"), CheckFailure("HTTP 403"), self.now)
        for _ in range(2):
            self.assertEqual(origin_holds(self.state, self.now)[host], dict(reason="HTTP 403", until=None))
            self.state["sources"] = dict(reversed(list(self.state["sources"].items())))

    def test_vietnam_exemption_list_ignores_view_counter(self):
        # VISA-20261223-189: the body-wide v2 profile hashed the page's view
        # counter (66.2k -> 66.3k) and raised a false review on 23 Dec 2026.
        from utils.visa_monitor import snapshot
        source = {s["id"]: s for s in GUIDES["VN"]["sources"]}["vn-exemptions-v3"]
        page = ('<html><body><div class="toolbar"><div class="count">{views}</div><span>09:35 | 23/11/2026</span></div>'
                '<div class="main-content"><div class="article-content"><p>DANH MỤC MIỄN THỊ THỰC</p>'
                '<p>I. MIỄN THỊ THỰC SONG PHƯƠNG: Việt Nam đã ký các hiệp định miễn thị thực với hơn 90 nước.</p>'
                '<p>II. MIỄN THỊ THỰC ĐƠN PHƯƠNG: {rule} Phú Quốc 30 ngày. Khánh Hòa, Cam Ranh.</p></div></div>'
                '<aside>Tin liên quan {views}</aside></body></html>')
        def digest(views, rule="Công dân 12 nước được miễn thị thực 45 ngày."):
            return snapshot(page.format(views=views, rule=rule), source["anchor"], source["id"],
                            root_selector=source["root_selector"], keep_forms=source.get("keep_forms", False),
                            required=source["required"])["digest"]
        self.assertEqual(digest("66.2k"), digest("66.3k"))
        self.assertNotEqual(digest("66.2k"), digest("66.2k", rule="Công dân 14 nước được miễn thị thực 45 ngày."))

    def test_swedish_pages_ignore_the_agency_news_list(self):
        # VISA-20261223-190: Migration Agency pages end with a shared "News"
        # list. Hashing all of <main> raised reviews when a news item changed.
        from utils.visa_monitor import snapshot
        sources = [s for s in GUIDES["SE"]["sources"] if s.get("root_selector") == "div.mv-mitten"]
        self.assertEqual(len(sources), 9)
        self.assertTrue(all(s["id"].endswith("-v2") for s in sources))
        retired = {"se-visitor", "se-long-visit", "se-business-exempt", "se-jobseeker", "se-graduate",
                   "se-employer-visit", "se-study", "se-employee", "se-employer"}
        ids = {s["id"] for s in GUIDES["SE"]["sources"]}
        self.assertFalse(retired & ids)
        for claim in GUIDES["SE"]["claims"]:
            self.assertFalse(retired & set(claim["sources"]), claim["id"])
        for source in sources:
            body = " ".join([source["anchor"], *source.get("required", []), "{rule}"])
            page = ('<html><body><main><div class="mv-toppen">Title</div>'
                    '<div class="mv-mitten"><p>' + body.replace("{", "{{").replace("}", "}}").replace("{{rule}}", "{rule}") +
                    ' The agency explains the rules for this permit in detail here.</p></div>'
                    '<div class="mv-botten">News {news}</div></main></body></html>')
            def digest(news, rule="Salary SEK 34,470."):
                return snapshot(page.format(news=news, rule=rule), source["anchor"], source["id"],
                                root_selector=source["root_selector"], required=source.get("required", ()))["digest"]
            self.assertEqual(digest("2026-12-04 Item"), digest("2026-12-22 Other item"), source["id"])
            self.assertNotEqual(digest("x"), digest("x", rule="Salary SEK 36,000."), source["id"])

    def test_vietnam_fee_table_ignores_related_article_lists(self):
        # VISA-20261223-192: the page body has "Đọc nhiều" lists and a
        # feedback counter; only the article content is hashed now.
        from utils.visa_monitor import snapshot
        source = {s["id"]: s for s in GUIDES["VN"]["sources"]}["vn-fees-28-government-table-v2"]
        page = ('<html><body class="detail-page"><div class="sidebar">Đọc nhiều {side}</div>'
                '<div class="detail-content afcbc-body"><p>Phí cấp thị thực và các giấy tờ khác</p>'
                '<p>Cấp thị thực có giá trị một lần {fee} USD/chiếc. Loại có giá trị không quá 90 ngày 50 USD/chiếc.</p>'
                '<p>Thông tư 28/2026/TT-BTC có hiệu lực thi hành từ ngày 01/4/2026.</p></div>'
                '<div>Nội dung này, đã nhận được {side} góp ý</div></body></html>')
        def digest(side, fee="25"):
            return snapshot(page.format(side=side, fee=fee), source["anchor"], source["id"],
                            root_selector=source["root_selector"], required=source["required"])["digest"]
        self.assertEqual(digest("0"), digest("7"))
        self.assertNotEqual(digest("0"), digest("0", fee="30"))

    def test_documented_access_review_releases_only_earlier_refusals(self):
        from utils import visa_monitor
        from utils.visa_monitor import origin_holds, stamp
        host = "https://denied.invalid"
        source = dict(id="deny", url=host + "/page")
        apply_failure(self.state, "GB", source, CheckFailure("HTTP 403"), self.now)
        held = dict(reason="HTTP 403", until=None)
        self.assertEqual(origin_holds(self.state, self.now, {})[host], held)
        review = {host: {"reviewed": stamp(self.now + 60), "record": "VISA-TEST-001", "decision": "permitted"}}
        for incomplete in ({host: dict(review[host], decision="refused")}, {host: dict(review[host], record="")},
                           {host: dict(review[host], reviewed=stamp(self.now - 60))}, {"https://other.invalid": review[host]}):
            self.assertEqual(origin_holds(self.state, self.now + 120, incomplete)[host], held)
        self.assertEqual(origin_holds(self.state, self.now + 120, review), {})
        # A pause is not an access decision and is never released by a review.
        apply_failure(self.state, "GB", dict(id="pause", url=host + "/busy"), CheckFailure("HTTP 503", 4000), self.now + 90)
        self.assertEqual(origin_holds(self.state, self.now + 120, review)[host]["reason"], "HTTP 503")
        del self.state["sources"]["pause"]
        # A refusal after the review holds the origin again, in the row and the persisted record.
        with patch.dict(visa_monitor.ACCESS_REVIEWS, review, clear=True):
            apply_failure(self.state, "GB", source, CheckFailure("HTTP 403"), self.now + 3600)
            self.assertEqual(self.state["origin_holds"][host]["recorded"], stamp(self.now + 3600))
            self.assertEqual(origin_holds(self.state, self.now + 3700)[host], held)
            del self.state["sources"]["deny"]
            self.assertEqual(origin_holds(self.state, self.now + 3700)[host], held)

    def test_refusal_survives_source_moving_to_another_host(self):
        # IJB-SRE-0173: reusing a refused source ID on another host must not
        # release the original host, whether the new host succeeds or pauses.
        for status in (401, 403):
            for replacement in ("success", 503):
                with self.subTest(status=status, replacement=replacement), tempfile.TemporaryDirectory() as tmp:
                    path = Path(tmp) / "monitor.json"
                    a = dict(id="a", url="https://denied.invalid/a", anchor="Rule")
                    sibling = dict(id="sibling", url="https://denied.invalid/b", anchor="Rule")
                    moved = dict(a, url="https://new.invalid/a")
                    calls = []

                    def fetch(session, source, cache):
                        calls.append(source["url"])
                        if source["url"].startswith("https://denied.invalid/"):
                            raise CheckFailure(f"HTTP {status}", 86400, block_host=True)
                        if replacement == 503:
                            raise CheckFailure("HTTP 503", 3600, block_host=True)
                        return self.before

                    with patch.dict(GUIDES, {"IE": {"sources": [a, sibling]}}, clear=True):
                        run_due(path, clock=lambda: self.now, fetch=fetch)
                    self.assertEqual(calls, [a["url"]])
                    calls.clear()
                    with patch.dict(GUIDES, {"IE": {"sources": [moved, sibling]}}, clear=True):
                        # Same run as the replacement's result, then later runs after restarts.
                        for delta in (86400, 86700, 30 * 86400):
                            run_due(path, clock=lambda: self.now + delta, fetch=fetch)
                    self.assertNotIn(sibling["url"], calls)
                    self.assertEqual(calls[0], moved["url"])
                    saved = load_state(path)
                    hold = saved["origin_holds"]["https://denied.invalid"]
                    self.assertEqual((hold["reason"], hold["until"], hold["source"], hold["url"]),
                                     (f"HTTP {status}", None, "a", a["url"]))
                    self.assertNotIn("sibling", saved["sources"])
                    if replacement == 503:
                        self.assertEqual(saved["origin_holds"]["https://new.invalid"]["reason"], "HTTP 503")
                    else:
                        self.assertEqual(saved["sources"]["a"]["url"], moved["url"])
                        self.assertNotIn("https://new.invalid", saved["origin_holds"])

    def test_recorded_holds_are_never_weakened_and_old_state_loads(self):
        from utils.visa_monitor import origin_holds
        host = "https://example.invalid"
        src = dict(id="x", url=host + "/x")
        apply_failure(self.state, "GB", src, CheckFailure("HTTP 403"), self.now)
        apply_failure(self.state, "GB", src, CheckFailure("HTTP 429", 60), self.now + 1)
        apply_success(self.state, "GB", dict(src, url="https://elsewhere.invalid/x"), self.before, self.now + 2)
        self.assertEqual(origin_holds(self.state, self.now + 400 * 86400)[host], dict(reason="HTTP 403", until=None))
        state = empty_state()
        apply_failure(state, "GB", src, CheckFailure("HTTP 503", 20000), self.now)
        apply_failure(state, "GB", src, CheckFailure("HTTP 429", 60), self.now + 10)
        self.assertEqual(state["origin_holds"][host]["until"], self.now + 20000)
        self.assertEqual(origin_holds(state, self.now + 20000), {})
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "monitor.json"
            path.write_text(json.dumps(empty_state()), encoding="utf-8")
            self.assertNotIn("origin_holds", load_state(path))
            path.write_text(json.dumps(dict(empty_state(), origin_holds=[])), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_state(path)

    def test_persistent_baselines_and_daily_due_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "monitor.json"
            calls = []
            def fetch(session, source, cache):
                calls.append(source["id"])
                return self.before
            run_due(path, clock=lambda: self.now, fetch=fetch)
            active_ids = {s["id"] for guide in GUIDES.values() for s in guide["sources"]
                          if s.get("monitoring") != "manual"}
            manual_ids = {s["id"] for guide in GUIDES.values() for s in guide["sources"]
                          if s.get("monitoring") == "manual"}
            self.assertEqual(set(calls), active_ids)
            self.assertEqual(len(calls), len(active_ids))
            self.assertTrue(manual_ids)
            self.assertFalse(manual_ids.intersection(calls))
            state = load_state(path)
            self.assertEqual(state["updates"], {})
            run_due(path, clock=lambda: self.now + 30, fetch=fetch)
            self.assertEqual(len(calls), len(state["sources"]))
            save_state(path, state)
            self.assertEqual(load_state(path), state)


class VisaDirectoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
                               "VISA_STATE_PATH": str(Path(self.temp.name) / "state.json")})
        self.client = agreed_client(self.app)

    def test_visitor_fee_review_and_repeat_after_restart_in_guide_updates_and_atom(self):
        from bs4 import BeautifulSoup
        from routes.visa_directory import UI
        path = Path(self.app.config["VISA_STATE_PATH"])
        guest = self.app.test_client()
        source = next(s for s in GUIDES["GB"]["sources"] if s["id"] == "gb-visitor")
        ns = {"a": "http://www.w3.org/2005/Atom"}
        body = ("<main><p>Standard Visitor information for people planning their journey. "
                "A Standard Visitor visa costs £{} for up to 6 months.</p></main>")

        def observe(value, outcome, step):
            state = load_state(path)
            data = snapshot(body.format(value), source["anchor"], source["id"])
            self.assertEqual(apply_success(state, "GB", source, data, 1796774400 + step), outcome)
            save_state(path, state)

        def check(en, vi, events):
            for lang, expected in (("en", en), ("vi", vi), ("de", en)):
                page = self.client.post("/boards/visas/language", follow_redirects=True,
                                        data={"mode": "guide", "code": "GB", "lang": lang})
                self.assertEqual(page.status_code, 200)
                doc = BeautifulSoup(page.data, "html.parser", from_encoding="utf-8")
                claim = doc.select_one("article#gb-entry p[lang]")
                self.assertEqual(claim["lang"], "vi" if lang == "vi" else "en")
                self.assertIn(expected, claim.get_text())
                if lang == "de":
                    self.assertIn(UI[lang]["fallback"], doc.get_text())
                updates = self.client.get("/boards/visas/updates?country=GB")
                notices = BeautifulSoup(updates.data, "html.parser", from_encoding="utf-8")
                self.assertEqual(len(notices.select("article")), len(events))
                if events:
                    self.assertIn(events[0], notices.select_one("article p[lang=en]").get_text())
                    if lang != "en":
                        self.assertIn(UI[lang]["fallback"], notices.get_text())
            for query in ("", "?country=GB", "?country=DK"):
                response = guest.get("/visa-updates.atom" + query)
                self.assertEqual(response.mimetype, "application/atom+xml")
                feed = ET.fromstring(response.data)
                self.assertEqual(feed.findtext("a:id", namespaces=ns), "https://ijoboard.com/visa-updates.atom" + query)
                entries = feed.findall("a:entry", ns)
                expected = [] if query == "?country=DK" else events
                self.assertEqual(len(entries), len(expected))
                self.assertEqual(len({e.findtext("a:id", namespaces=ns) for e in entries}), len(entries))
                for entry, change in zip(entries, expected):
                    self.assertIn(change, entry.findtext("a:summary", namespaces=ns))
                    self.assertEqual(entry.find("a:link", ns).get("href"), source["url"])
                    self.assertEqual(entry.find("a:category", ns).get("term"), "GB")

        observe("135", "baseline", 0)
        for step, invalid in enumerate(("1,,40", "135.00", "0135", "140,", "140,"), 1):
            observe(invalid, "review", step)
        check("£135", "135 bảng Anh", [])
        observe("1,140.50", "published", 6)
        observe("1,140.50", "unchanged", 7)
        observe("1140.50", "review", 8)
        check("£1,140.50", "1.140,50 bảng Anh", ["£135 to £1,140.50"])
        observe("135", "published", 9)
        observe("1,140.50", "published", 10)
        observe("1,140.50", "unchanged", 11)
        check("£1,140.50", "1.140,50 bảng Anh",
              ["£135 to £1,140.50", "£1,140.50 to £135", "£135 to £1,140.50"])

    def test_reconciles_country_directory_and_distinct_territory(self):
        with patch("requests.Session.request", side_effect=AssertionError("Browsing must never contact authorities")):
            data = self.client.get("/api/visa-directory").get_json()
            self.assertEqual({r["code"] for r in data["destinations"]}, set(COUNTRIES))
            self.assertEqual(data["verified"], len(GUIDES))
            self.assertTrue({"GB", "HK", "VN", "NZ", "AU", "CA", "US", "JP", "IE", "DE", "NL", "SE", "FI", "NO"} <= set(GUIDES))
            self.assertEqual(len(data["destinations"]), 250)
            gb = self.client.get("/boards/visas/GB")
            hk = self.client.get("/boards/visas/HK")
            self.assertEqual(gb.status_code, 200)
            self.assertIn(b"gov.uk/check-uk-visa", gb.data)
            self.assertEqual(hk.status_code, 200)
            self.assertIn(b"immd.gov.hk", hk.data)
            self.assertIn(UI["en"]["pending"].encode(), self.client.get("/boards/visas/BR").data)
            vn = self.client.get("/boards/visas/VN")
            self.assertEqual(vn.status_code, 200)
            self.assertIn(b"393/2026", vn.data)
            self.assertIn(b"evisa.xuatnhapcanh.gov.vn", vn.data)
            for code, authority, license_url in (("NZ", b"immigration.govt.nz", b"creativecommons.org/licenses/by/3.0/nz/"),
                                                  ("AU", b"immi.homeaffairs.gov.au", b"creativecommons.org/licenses/by/3.0/au/")):
                page = self.client.get("/boards/visas/" + code)
                self.assertEqual(page.status_code, 200)
                self.assertIn(authority, page.data)
                self.assertIn(license_url, page.data)
                self.assertIn(b"No account or login required.", page.data)
            for code, authority, distinctive in (
                    ("CA", b"laws-lois.justice.gc.ca", b"24 hours"),
                    ("US", b"travel.state.gov", b"10998")):
                response = self.client.get("/boards/visas/" + code)
                self.assertEqual(response.status_code, 200)
                self.assertIn(authority, response.data)
                self.assertIn(distinctive, response.data)
                self.assertIn(b"No account or login required.", response.data)
            se = self.client.get("/boards/visas/SE")
            self.assertEqual(se.status_code, 200)
            for expected in (b"SEK 34,470", b"SEK 28,725", b"15 hours per week",
                             b"11 June 2026", b"1 December 2026", b"at most nine months",
                             b"migrationsverket.se/en/about-the-swedish-migration-agency/about-the-website.html",
                             b"No account or login required."):
                self.assertIn(expected, se.data)
            nl = self.client.get("/boards/visas/NL")
            self.assertEqual(nl.status_code, 200)
            self.assertIn(b"orientation-year", nl.data)
            self.assertIn(b"EUR 5,942", nl.data)
            self.assertIn(b"16 hours weekly", nl.data)
            self.assertIn(b"ind.nl/en/proclaimer", nl.data)
            self.assertIn(b"No account or login required.", nl.data)
            self.assertIn(b"119260401102312629.htm", vn.data)
            de = self.client.get("/boards/visas/DE")
            self.assertEqual(de.status_code, 200)
            self.assertIn(b"Chancenkarte", de.data)
            self.assertIn(b"EUR 50,700", de.data)
            self.assertIn(b"EUR 45,934.20", de.data)
            self.assertIn(b"EUR 53,100", de.data)
            self.assertIn(b"EUR 48,108.60", de.data)
            self.assertIn(b"until 31 December 2026", de.data)
            self.assertIn(b"from 1 January 2027", de.data)
            self.assertIn(b"gesetze-im-internet.de/hinweise.html", de.data)
            self.assertIn(b"No account or login required.", de.data)
            jp = self.client.get("/boards/visas/JP")
            self.assertEqual(jp.status_code, 200)
            self.assertIn(b"JPY 15,000", jp.data)
            self.assertIn(b"J-Find", jp.data)
            self.assertIn(b"Public Data License", jp.data)
            ireland = self.client.get("/boards/visas/IE")
            self.assertEqual(ireland.status_code, 200)
            self.assertIn(b"EUR 36,605", ireland.data)
            self.assertIn(b"EUR 40,904", ireland.data)
            self.assertIn(b"14-day period", ireland.data)
            self.assertIn(b"Highly Skilled Job Interview Authorisation", ireland.data)
            self.assertIn(b"28/2026/TT-BTC", vn.data)
            self.assertIn(b"229/NQ-CP", vn.data)
            au_page = self.client.get("/boards/visas/AU")
            self.assertIn(b"28 November 2026", au_page.data)
            self.assertIn(b"8503", au_page.data)
            self.assertIn(b"F2026L01503", au_page.data)
            for expected in (b"F2026L01690", b"5 December 2026", b"F2026L01347",
                             b"2 October 2026", b"F2026L01607", b"A$1,500"):
                self.assertIn(expected, au_page.data)
            self.assertIn(b"325/NQ-CP", vn.data)
            self.assertIn(b"325_nq-cp_12102026-signed.signed.pdf#page=2", vn.data)
            self.assertIn(b"31 December 2027", vn.data)
            self.assertIn(b"Cam Ranh International Airport", vn.data)
            for code, values in (
                    ("AU", ("05/12/2026", "02/10/2026", "1.500 đô la Úc")),
                    ("VN", ("31/12/2027", "Cam Ranh", "Khánh Hòa"))):
                self.client.post("/boards/visas/language",
                                 data={"lang": "vi", "mode": "guide", "code": code})
                localized = self.client.get("/boards/visas/" + code)
                for value in values:
                    self.assertIn(value.encode(), localized.data)
            self.client.post("/boards/visas/language",
                             data={"lang": "en", "mode": "guide", "code": "AU"})
            self.assertIn(b"legislation.gov.au/terms-of-use", au_page.data)
            fi = self.client.get("/boards/visas/FI")
            self.assertEqual(fi.status_code, 200)
            for expected in (b"EUR 1,600", b"30 hours per week", b"719/2018",
                             b"1336/2025", b"EUR 950", b"31 December 2026",
                             UI["en"]["manual"].encode(), b"direct HTML returned only a navigation shell"):
                self.assertIn(expected, fi.data)
            self.assertNotIn(b"Automated access denied; manual verification required", fi.data)
            self.assertNotIn(UI["en"]["pending"].encode(), fi.data)
            self.client.post("/boards/visas/language", data={"lang": "vi", "mode": "guide", "code": "FI"})
            localized = self.client.get("/boards/visas/FI")
            for value in ("1.600 EUR", "30 giờ", "Phần Lan", UI["vi"]["manual"]):
                self.assertIn(value.encode(), localized.data)
            self.client.post("/boards/visas/language", data={"lang": "en", "mode": "guide", "code": "FI"})
            no = self.client.get("/boards/visas/NO")
            self.assertEqual(no.status_code, 200)
            for expected in (b"6-29a", b"NOK 341,373", b"NOK 28,448", b"up to six months",
                             b"up to one year in total", b"20 hours", b"NOK 545,400", b"NOK 624,700",
                             b"NOK 6,300", b"four-word code", b"Svalbard and Jan Mayen",
                             UI["en"]["manual"].encode()):
                self.assertIn(expected, no.data)
            self.assertNotIn(b"NOK 155,034", no.data)
            self.assertNotIn(b"NOK 170,688", no.data)
            self.assertNotIn(UI["en"]["pending"].encode(), no.data)
            dk = self.client.get("/boards/visas/DK")
            self.assertEqual(dk.status_code, 200)
            for expected in (b"1 October 2026", b"up to one year", b"up to three years",
                             b"DKK 552,000", b"DKK 7,426", b"90 hours per month",
                             b"DKK 6,810", b"DKK 840", b"Greenland", b"Faroe Islands"):
                self.assertIn(expected, dk.data)
            for territory in ("GL", "FO"):
                self.assertNotIn(territory, GUIDES)
                self.assertIn(UI["en"]["pending"].encode(), self.client.get("/boards/visas/" + territory).data)
            self.client.post("/boards/visas/language", data={"lang": "vi", "mode": "guide", "code": "DK"})
            localized = self.client.get("/boards/visas/DK")
            for value in ("01/10/2026", "552.000 DKK", "90 giờ/tháng", "Đan Mạch"):
                self.assertIn(value.encode(), localized.data)
            self.client.post("/boards/visas/language", data={"lang": "en", "mode": "guide", "code": "DK"})
            self.assertEqual({s["id"] for s in GUIDES["DK"]["sources"] if s.get("monitoring") != "manual"}, {"dk-schengen"})
            dk_claims = {c["topic"]: c["text"] for c in GUIDES["DK"]["claims"]}
            self.assertIn("in-kind benefits do not count", dk_claims["work"]["en"])
            self.assertIn("phúc lợi bằng hiện vật không được tính", dk_claims["work"]["vi"])
            self.assertIn("2 May 2025", dk_claims["search"]["en"])
            self.assertIn("children under 18", dk_claims["study"]["en"])
            dk_sources = {s["id"]: s for s in GUIDES["DK"]["sources"]}
            self.assertTrue(dk_sources["dk-business"]["url"].endswith("/Business-visits"))
            self.assertIn("Study---3-years-job-seeking?anchor=canyouapply", dk_sources["dk-grad-search"]["url"])
            self.assertNotIn("SJ", GUIDES)
            self.assertIn(UI["en"]["pending"].encode(), self.client.get("/boards/visas/SJ").data)
            self.client.post("/boards/visas/language", data={"lang": "vi", "mode": "guide", "code": "NO"})
            localized = self.client.get("/boards/visas/NO")
            for value in ("Na Uy", "341.373 NOK", "20 giờ", "sáu tháng", UI["vi"]["manual"]):
                self.assertIn(value.encode(), localized.data)
            self.client.post("/boards/visas/language", data={"lang": "en", "mode": "guide", "code": "NO"})
            nz = self.client.get("/boards/visas/NZ")
            for expected in (b"1 June 2026", b"1 December 2026", b"Global Workforce Seasonal",
                             b"Amendment-Circular-2026-12.pdf#page=8"):
                self.assertIn(expected, nz.data)
            self.assertNotIn("AX", GUIDES)
            self.assertIn(UI["en"]["pending"].encode(), self.client.get("/boards/visas/AX").data)
            for guide in GUIDES.values():
                source_ids = {s["id"] for s in guide["sources"]}
                self.assertEqual({c["topic"] for c in guide["claims"]}, {"visit", "business", "search", "transit", "study", "work", "fees"})
                for claim in guide["claims"]:
                    self.assertTrue(set(claim["sources"]) <= source_ids)
                    self.assertTrue(claim["text"]["en"] and claim["text"]["vi"])
            self.assertIn(b"#page=22", vn.data)
            self.assertIn(b"No account or login required.", vn.data)
            self.assertIn(b"/eng/services/fee-tables/", hk.data)
            self.assertIn(b"/eng/useful_information/dont-employ-illegal.html", hk.data)
            self.assertIn(b"HK", self.client.get("/boards/visas?q=Hong+Kong").data)
            self.assertEqual(self.client.get("/boards/visas/ZZ").status_code, 404)

    def test_singapore_guide_keeps_pass_rules_and_guest_access(self):
        from bs4 import BeautifulSoup
        from routes.visa_directory import UI

        claims = display_order(GUIDES["SG"]["claims"])
        sources = {s["id"]: s for s in GUIDES["SG"]["sources"]}
        self.assertEqual(set(claims), {"visit", "business", "search", "transit", "study", "work", "fees"})
        self.assertEqual(len(sources), 9)
        self.assertEqual({key for c in claims.values() for key in c["sources"]}, set(sources))
        self.assertTrue(all(s.get("monitoring") == "manual" and s["monitoring_reason"] for s in sources.values()))
        self.assertTrue(all(s["url"].startswith(("https://www.ica.gov.sg/", "https://www.mom.gov.sg/"))
                            for s in sources.values()))
        for lang, phrases in {
            "en": {"visit": ("SG Arrival Card", "3 days", "e-Pass"), "business": ("90 days", "offence"),
                   "search": ("no job-seeker visa", "Do not start work"), "transit": ("Visa Free Transit Facility",),
                   "study": ("16 hours", "Exchange students"),
                   "work": ("$5,600", "$6,000", "1 Jan 2027", "$3,300", "$3,600", "1 Jan 2028", "approved source countries"),
                   "fees": ("$105", "$225", "$30")},
            "vi": {"visit": ("SG Arrival Card", "3 ngày", "e-Pass"), "business": ("90 ngày", "vi phạm"),
                   "search": ("không có thị thực tìm việc",), "transit": ("VFTF",),
                   "study": ("16 giờ", "Sinh viên trao đổi"),
                   "work": ("5.600", "6.000", "1/1/2027", "3.300", "3.600", "1/1/2028", "Work Permit"),
                   "fees": ("105", "225", "30 đô")},
        }.items():
            for topic, tokens in phrases.items():
                for token in tokens:
                    self.assertIn(token, claims[topic]["text"][lang])

        with patch("requests.Session.request", side_effect=AssertionError("No authority requests")):
            for lang in UI:
                page = self.client.post("/boards/visas/language", follow_redirects=True,
                                        data={"lang": lang, "mode": "guide", "code": "SG"})
                self.assertEqual(page.status_code, 200)
                doc = BeautifulSoup(page.get_data(as_text=True), "html.parser")
                content = lang if lang in ("en", "vi") else "en"
                self.assertEqual(UI[lang]["fallback"] in doc.get_text(), lang != content)
                self.assertEqual(len(doc.select("article")), 7)
                for article, claim in zip(doc.select("article"), claims.values()):
                    self.assertEqual(article.find("p", lang=content).get_text(), claim["text"][content])
                    self.assertEqual({a["href"] for a in article.select("a[href]")},
                                     {sources[key]["url"] for key in claim["sources"]})
                rows = doc.select("main section li")
                self.assertEqual(len(rows), 9)
                self.assertTrue(all(UI[lang]["manual"] in row.get_text() for row in rows))
            response = self.app.test_client().get("/visa-updates.atom?country=SG")
            self.assertEqual(response.status_code, 200)
            self.assertFalse(ET.fromstring(response.data).findall("{http://www.w3.org/2005/Atom}entry"))

    def test_taiwan_guide_keeps_authorization_and_work_rules(self):
        from bs4 import BeautifulSoup
        from routes.visa_directory import UI

        claims = display_order(GUIDES["TW"]["claims"])
        sources = {s["id"]: s for s in GUIDES["TW"]["sources"]}
        self.assertEqual(set(claims), {"visit", "business", "search", "transit", "study", "work", "fees"})
        self.assertEqual(len(sources), 9)
        self.assertEqual({key for c in claims.values() for key in c["sources"]}, set(sources))
        self.assertTrue(all(s.get("monitoring") == "manual" and s["monitoring_reason"] for s in sources.values()))
        for lang, phrases in {
            "en": {"visit": ("Travel Authorization Certificate", "3 months", "14 days", "Japanese and Korean", "blue-collar", "does not allow work"),
                   "business": ("Article 43",), "search": ("NT$47,971", "1,500", "NT$100,000", "not for working"),
                   "transit": ("international transit area",), "study": ("20 a week", "Article 50", "Article 43"),
                   "work": ("Article 46", "three years", "12 years", "more than six months"),
                   "fees": ("NT$1,600", "NT$3,200", "NT$2,200", "not refunded", "US passport holders", "NT$6,290 (US$185)", "NT$10,710 (US$315)", "7 December 2026")},
            "vi": {"visit": ("3 tháng", "14 ngày", "Nhật Bản hoặc Hàn Quốc", "lao động phổ thông", "không cho phép đi làm"),
                   "business": ("Điều 43",), "search": ("47.971", "1.500", "100.000"),
                   "transit": ("khu vực quá cảnh quốc tế",), "study": ("20 giờ", "Điều 50"),
                   "work": ("Điều 46", "ba năm", "12 năm", "trên sáu tháng"),
                   "fees": ("1.600", "3.200", "2.200", "hộ chiếu Mỹ", "6.290", "10.710")},
        }.items():
            for topic, tokens in phrases.items():
                for token in tokens:
                    self.assertIn(token, claims[topic]["text"][lang])
        self.assertNotIn("30 days", claims["visit"]["text"]["en"])
        self.assertNotIn("30 ngày", claims["visit"]["text"]["vi"])

        with patch("requests.Session.request", side_effect=AssertionError("No authority requests")):
            for lang in UI:
                page = self.client.post("/boards/visas/language", follow_redirects=True,
                                        data={"lang": lang, "mode": "guide", "code": "TW"})
                self.assertEqual(page.status_code, 200)
                doc = BeautifulSoup(page.get_data(as_text=True), "html.parser")
                translated = TRANSLATIONS.get(lang, {})
                content = lang if lang in ("en", "vi") or translated else "en"
                self.assertEqual(UI[lang]["fallback"] in doc.get_text(), lang not in ("en", "vi") and not translated)
                self.assertEqual(UI[lang]["translatedAll"] in doc.get_text(), bool(translated))
                self.assertEqual(len(doc.select("article")), 7)
                for article, claim in zip(doc.select("article"), claims.values()):
                    expected = translated[claim["id"]]["text"] if translated else claim["text"][content]
                    self.assertEqual(article.find("p", lang=content).get_text(), expected)
                    self.assertEqual({a["href"] for a in article.select("a[href]")},
                                     {sources[key]["url"] for key in claim["sources"]})
                rows = doc.select("main section li")
                self.assertEqual(len(rows), 9)
                self.assertTrue(all(UI[lang]["manual"] in row.get_text() for row in rows))
            response = self.app.test_client().get("/visa-updates.atom?country=TW")
            self.assertEqual(response.status_code, 200)
            self.assertFalse(ET.fromstring(response.data).findall("{http://www.w3.org/2005/Atom}entry"))

    def test_malaysia_guide_keeps_entry_and_worker_rules(self):
        from bs4 import BeautifulSoup
        from routes.visa_directory import UI

        claims = display_order(GUIDES["MY"]["claims"])
        sources = {s["id"]: s for s in GUIDES["MY"]["sources"]}
        self.assertEqual(set(claims), {"visit", "business", "search", "transit", "study", "work", "fees"})
        self.assertEqual(len(sources), 6)
        self.assertEqual({key for c in claims.values() for key in c["sources"]}, set(sources))
        self.assertTrue(all(s.get("monitoring") == "manual" and s["monitoring_reason"] for s in sources.values()))
        for lang, phrases in {
            "en": {"visit": ("less than one month", "Digital Arrival Card", "three days"), "business": ("does not cover employment",),
                   "search": ("Expatriate Committee", "Do not start work"), "transit": ("three days",),
                   "study": ("20 hours", "Front desk"), "work": ("permitted source countries", "VDR", "FOMEMA", "30 days", "12 months"),
                   "fees": ("RM60", "RM90")},
            "vi": {"visit": ("dưới một tháng", "MDAC", "ba ngày"), "business": ("không cho phép đi làm",),
                   "search": ("Expatriate Committee",), "transit": ("ba ngày",),
                   "study": ("20 giờ", "lễ tân"), "work": ("danh sách nguồn lao động", "VDR", "FOMEMA", "30 ngày", "12 tháng"),
                   "fees": ("60 ringgit", "90 ringgit")},
        }.items():
            for topic, tokens in phrases.items():
                for token in tokens:
                    self.assertIn(token, claims[topic]["text"][lang])

        with patch("requests.Session.request", side_effect=AssertionError("No authority requests")):
            for lang in UI:
                page = self.client.post("/boards/visas/language", follow_redirects=True,
                                        data={"lang": lang, "mode": "guide", "code": "MY"})
                self.assertEqual(page.status_code, 200)
                doc = BeautifulSoup(page.get_data(as_text=True), "html.parser")
                content = lang if lang in ("en", "vi") else "en"
                self.assertEqual(UI[lang]["fallback"] in doc.get_text(), lang != content)
                self.assertEqual(len(doc.select("article")), 7)
                for article, claim in zip(doc.select("article"), claims.values()):
                    self.assertEqual(article.find("p", lang=content).get_text(), claim["text"][content])
                    self.assertEqual({a["href"] for a in article.select("a[href]")},
                                     {sources[key]["url"] for key in claim["sources"]})
                rows = doc.select("main section li")
                self.assertEqual(len(rows), 6)
                self.assertTrue(all(UI[lang]["manual"] in row.get_text() for row in rows))
            response = self.app.test_client().get("/visa-updates.atom?country=MY")
            self.assertEqual(response.status_code, 200)
            self.assertFalse(ET.fromstring(response.data).findall("{http://www.w3.org/2005/Atom}entry"))

    def test_poland_guide_keeps_statutory_work_rules(self):
        from bs4 import BeautifulSoup
        from routes.visa_directory import UI

        claims = display_order(GUIDES["PL"]["claims"])
        sources = {s["id"]: s for s in GUIDES["PL"]["sources"]}
        self.assertEqual(set(claims), {"visit", "business", "search", "transit", "study", "work", "fees"})
        self.assertEqual(len(sources), 9)
        self.assertEqual({key for c in claims.values() for key in c["sources"]}, set(sources))
        self.assertTrue(all(s.get("monitoring") == "manual" and s["monitoring_reason"] for s in sources.values()))
        for lang, phrases in {
            "en": {"visit": ("Schengen visa", "90 days", "180-day", "does not let you work"),
                   "business": ("30 days", "3 months", "trade fair"),
                   "search": ("do not include looking for work", "Armenia, Belarus, Moldova and Ukraine", "Polish university"),
                   "transit": ("airport transit", "international transit area"),
                   "study": ("national (D) visa", "\"student\"", "without a work permit", "internship"),
                   "work": ("voivode", "3 years", "minimum wage", "quarter of full time", "restricted occupations", "written contract"),
                   "fees": ("200 zł", "400 zł", "800 zł", "100 zł", "EUR 90")},
            "vi": {"visit": ("thị thực Schengen", "90 ngày", "180 ngày", "không cho phép bạn đi làm"),
                   "business": ("30 ngày", "3 tháng", "hội chợ"),
                   "search": ("không có mục đích tìm việc", "Armenia, Belarus, Moldova và Ukraine", "đại học ở Ba Lan"),
                   "transit": ("quá cảnh sân bay", "khu vực quá cảnh quốc tế"),
                   "study": ("thị thực quốc gia (D)", "\"student\"", "không cần giấy phép lao động", "Thực tập"),
                   "work": ("voivode", "3 năm", "lương tối thiểu", "một phần tư", "nghề bị hạn chế", "hợp đồng bằng văn bản"),
                   "fees": ("200 zł", "400 zł", "800 zł", "100 zł", "90 EUR")},
        }.items():
            for topic, tokens in phrases.items():
                for token in tokens:
                    self.assertIn(token, claims[topic]["text"][lang])

        with patch("requests.Session.request", side_effect=AssertionError("No authority requests")):
            for lang in UI:
                page = self.client.post("/boards/visas/language", follow_redirects=True,
                                        data={"lang": lang, "mode": "guide", "code": "PL"})
                self.assertEqual(page.status_code, 200)
                doc = BeautifulSoup(page.get_data(as_text=True), "html.parser")
                translated = TRANSLATIONS.get(lang, {})
                content = lang if lang in ("en", "vi") or translated else "en"
                self.assertEqual(UI[lang]["fallback"] in doc.get_text(), lang not in ("en", "vi") and not translated)
                self.assertEqual(UI[lang]["translatedAll"] in doc.get_text(), bool(translated))
                self.assertEqual(len(doc.select("article")), 7)
                for article, claim in zip(doc.select("article"), claims.values()):
                    expected = translated[claim["id"]]["text"] if translated else claim["text"][content]
                    self.assertEqual(article.find("p", lang=content).get_text(), expected)
                    self.assertEqual({a["href"] for a in article.select("a[href]")},
                                     {sources[key]["url"] for key in claim["sources"]})
                rows = doc.select("main section li")
                self.assertEqual(len(rows), 9)
                self.assertTrue(all(UI[lang]["manual"] in row.get_text() for row in rows))
            response = self.app.test_client().get("/visa-updates.atom?country=PL")
            self.assertEqual(response.status_code, 200)
            self.assertFalse(ET.fromstring(response.data).findall("{http://www.w3.org/2005/Atom}entry"))

    def test_czech_guide_keeps_employee_card_rules(self):
        from bs4 import BeautifulSoup
        from routes.visa_directory import UI

        claims = display_order(GUIDES["CZ"]["claims"])
        sources = {s["id"]: s for s in GUIDES["CZ"]["sources"]}
        self.assertEqual(set(claims), {"visit", "business", "search", "transit", "study", "work", "fees"})
        self.assertEqual(len(sources), 8)
        self.assertEqual({key for c in claims.values() for key in c["sources"]}, set(sources))
        self.assertTrue(all(s.get("monitoring") == "manual" and s["monitoring_reason"] for s in sources.values()))
        for lang, phrases in {
            "en": {"visit": ("Schengen visa", "90 days", "180-day", "not permission to work"),
                   "business": ("7 days in a row", "30 days", "warranty and repair"),
                   "search": ("no general job-seeker visa", "9 months", "do not need a work permit"),
                   "transit": ("airport transit", "international transit area"),
                   "study": ("Full-time university students", "including during school holidays"),
                   "work": ("employee card", "central register", "minimum wage", "15 hours", "2 years", "6 months", "30 days", "each embassy", "200", "Key and Scientific Personnel"),
                   "fees": ("2,500 Kč", "5,000 Kč", "1,000 Kč", "EUR 90")},
            "vi": {"visit": ("thị thực Schengen", "90 ngày", "180 ngày", "không có nghĩa là được đi làm"),
                   "business": ("7 ngày liên tục", "30 ngày", "bảo hành, sửa chữa"),
                   "search": ("không có thị thực tìm việc", "9 tháng", "không cần giấy phép lao động"),
                   "transit": ("quá cảnh sân bay", "khu vực quá cảnh quốc tế"),
                   "study": ("hệ chính quy", "kể cả trong kỳ nghỉ"),
                   "work": ("thẻ lao động", "danh sách trung ương", "lương tối thiểu", "15 giờ", "2 năm", "6 tháng", "30 ngày", "Hà Nội", "200", "Nhân sự chủ chốt và khoa học"),
                   "fees": ("2.500 Kč", "5.000 Kč", "1.000 Kč", "90 EUR")},
        }.items():
            for topic, tokens in phrases.items():
                for token in tokens:
                    self.assertIn(token, claims[topic]["text"][lang])

        with patch("requests.Session.request", side_effect=AssertionError("No authority requests")):
            for lang in UI:
                page = self.client.post("/boards/visas/language", follow_redirects=True,
                                        data={"lang": lang, "mode": "guide", "code": "CZ"})
                self.assertEqual(page.status_code, 200)
                doc = BeautifulSoup(page.get_data(as_text=True), "html.parser")
                translated = TRANSLATIONS.get(lang, {})
                content = lang if lang in ("en", "vi") or translated else "en"
                self.assertEqual(UI[lang]["fallback"] in doc.get_text(), lang not in ("en", "vi") and not translated)
                self.assertEqual(UI[lang]["translatedAll"] in doc.get_text(), bool(translated))
                self.assertEqual(len(doc.select("article")), 7)
                for article, claim in zip(doc.select("article"), claims.values()):
                    expected = translated[claim["id"]]["text"] if translated else claim["text"][content]
                    self.assertEqual(article.find("p", lang=content).get_text(), expected)
                    self.assertEqual({a["href"] for a in article.select("a[href]")},
                                     {sources[key]["url"] for key in claim["sources"]})
                rows = doc.select("main section li")
                self.assertEqual(len(rows), 8)
                self.assertTrue(all(UI[lang]["manual"] in row.get_text() for row in rows))
            response = self.app.test_client().get("/visa-updates.atom?country=CZ")
            self.assertEqual(response.status_code, 200)
            self.assertFalse(ET.fromstring(response.data).findall("{http://www.w3.org/2005/Atom}entry"))

    def test_romania_guide_keeps_labour_access_rules(self):
        from bs4 import BeautifulSoup
        from routes.visa_directory import UI

        claims = display_order(GUIDES["RO"]["claims"])
        sources = {s["id"]: s for s in GUIDES["RO"]["sources"]}
        self.assertEqual(set(claims), {"visit", "business", "search", "transit", "study", "work", "fees"})
        self.assertEqual(len(sources), 7)
        self.assertEqual({key for c in claims.values() for key in c["sources"]}, set(sources))
        self.assertTrue(all(s.get("monitoring") == "manual" and s["monitoring_reason"] for s in sources.values()))
        for lang, phrases in {
            "en": {"visit": ("lists the countries", "invitation approved", "90 days", "long-stay employment visa"),
                   "business": ("commercial activities", "right to work"),
                   "search": ("WorkinRomania.gov.ro", "shortage occupations", "must not take any commission"),
                   "transit": ("airport transit visa", "marks the nationalities"),
                   "study": ("part-time", "6 hours a day"),
                   "work": ("WorkinRomania.gov.ro", "D/AM2", "single application", "quota", "EUR 30,000", "criminal record", "90 days", "30 days", "4 hours a day"),
                   "fees": ("EUR 300", "EUR 90", "must not charge you")},
            "vi": {"visit": ("danh sách các nước", "thư mời được Tổng Thanh tra phê duyệt", "90 ngày", "thị thực dài hạn để làm việc"),
                   "business": ("thương mại", "quyền làm việc"),
                   "search": ("WorkinRomania.gov.ro", "nghề thiếu lao động", "không được thu"),
                   "transit": ("quá cảnh sân bay", "đánh dấu các quốc tịch"),
                   "study": ("bán thời gian", "6 giờ mỗi ngày"),
                   "work": ("WorkinRomania.gov.ro", "D/AM2", "một bộ hồ sơ duy nhất", "hạn ngạch", "30.000 EUR", "lý lịch tư pháp", "90 ngày", "30 ngày", "4 giờ mỗi ngày"),
                   "fees": ("300 EUR", "90 EUR", "không được thu")},
        }.items():
            for topic, tokens in phrases.items():
                for token in tokens:
                    self.assertIn(token, claims[topic]["text"][lang])

        with patch("requests.Session.request", side_effect=AssertionError("No authority requests")):
            for lang in UI:
                page = self.client.post("/boards/visas/language", follow_redirects=True,
                                        data={"lang": lang, "mode": "guide", "code": "RO"})
                self.assertEqual(page.status_code, 200)
                doc = BeautifulSoup(page.get_data(as_text=True), "html.parser")
                content = lang if lang in ("en", "vi") else "en"
                self.assertEqual(UI[lang]["fallback"] in doc.get_text(), lang != content)
                self.assertEqual(len(doc.select("article")), 7)
                for article, claim in zip(doc.select("article"), claims.values()):
                    self.assertEqual(article.find("p", lang=content).get_text(), claim["text"][content])
                    self.assertEqual({a["href"] for a in article.select("a[href]")},
                                     {sources[key]["url"] for key in claim["sources"]})
                rows = doc.select("main section li")
                self.assertEqual(len(rows), 7)
                self.assertTrue(all(UI[lang]["manual"] in row.get_text() for row in rows))
            response = self.app.test_client().get("/visa-updates.atom?country=RO")
            self.assertEqual(response.status_code, 200)
            self.assertFalse(ET.fromstring(response.data).findall("{http://www.w3.org/2005/Atom}entry"))

    def test_latvia_guide_keeps_immigration_law_rules(self):
        from bs4 import BeautifulSoup
        from routes.visa_directory import UI

        claims = display_order(GUIDES["LV"]["claims"])
        sources = {s["id"]: s for s in GUIDES["LV"]["sources"]}
        self.assertEqual(set(claims), {"visit", "business", "search", "transit", "study", "work", "fees"})
        self.assertEqual(len(sources), 6)
        self.assertEqual({key for c in claims.values() for key in c["sources"]}, set(sources))
        self.assertTrue(all(s.get("monitoring") == "manual" and s["monitoring_reason"] for s in sources.values()))
        for lang, phrases in {
            "en": {"visit": ("Schengen visa", "90 days", "right to work"),
                   "business": ("14 days in any 180-day period", "90 days in six months"),
                   "search": ("no general job-seeker visa", "invitation from the employer", "nine months", "three months"),
                   "transit": ("airport transit", "international transit area"),
                   "study": ("two years", "20 hours a week", "40 hours a week"),
                   "work": ("invitation approved", "one year", "six months in any 12 months", "micro-enterprise tax", "15 days", "60 days"),
                   "fees": ("EUR 90", "EUR 17", "EUR 10", "EUR 85", "EUR 160", "EUR 280", "EUR 560", "EUR 75")},
            "vi": {"visit": ("thị thực Schengen", "90 ngày", "quyền làm việc"),
                   "business": ("14 ngày trong bất kỳ khoảng 180 ngày", "90 ngày trong sáu tháng"),
                   "search": ("không có thị thực tìm việc", "thư mời", "chín tháng", "ba tháng"),
                   "transit": ("quá cảnh sân bay", "khu vực quá cảnh quốc tế"),
                   "study": ("hai năm", "20 giờ mỗi tuần", "40 giờ mỗi tuần"),
                   "work": ("thư mời", "một năm", "sáu tháng trong bất kỳ 12 tháng", "doanh nghiệp siêu nhỏ", "15 ngày", "60 ngày"),
                   "fees": ("90 EUR", "17 EUR", "10 EUR", "85 EUR", "160 EUR", "280 EUR", "560 EUR", "75 EUR")},
        }.items():
            for topic, tokens in phrases.items():
                for token in tokens:
                    self.assertIn(token, claims[topic]["text"][lang])

        with patch("requests.Session.request", side_effect=AssertionError("No authority requests")):
            for lang in UI:
                page = self.client.post("/boards/visas/language", follow_redirects=True,
                                        data={"lang": lang, "mode": "guide", "code": "LV"})
                self.assertEqual(page.status_code, 200)
                doc = BeautifulSoup(page.get_data(as_text=True), "html.parser")
                translated = TRANSLATIONS.get(lang, {})
                content = lang if lang in ("en", "vi") or translated else "en"
                self.assertEqual(UI[lang]["fallback"] in doc.get_text(), lang not in ("en", "vi") and not translated)
                self.assertEqual(UI[lang]["translatedAll"] in doc.get_text(), bool(translated))
                self.assertEqual(len(doc.select("article")), 7)
                for article, claim in zip(doc.select("article"), claims.values()):
                    expected = translated[claim["id"]]["text"] if translated else claim["text"][content]
                    self.assertEqual(article.find("p", lang=content).get_text(), expected)
                    self.assertEqual({a["href"] for a in article.select("a[href]")},
                                     {sources[key]["url"] for key in claim["sources"]})
                rows = doc.select("main section li")
                self.assertEqual(len(rows), 6)
                self.assertTrue(all(UI[lang]["manual"] in row.get_text() for row in rows))
            response = self.app.test_client().get("/visa-updates.atom?country=LV")
            self.assertEqual(response.status_code, 200)
            self.assertFalse(ET.fromstring(response.data).findall("{http://www.w3.org/2005/Atom}entry"))

    def test_caribbean_netherlands_guide_keeps_island_rules(self):
        from bs4 import BeautifulSoup
        from routes.visa_directory import UI

        claims = display_order(GUIDES["BQ"]["claims"])
        sources = {s["id"]: s for s in GUIDES["BQ"]["sources"]}
        self.assertEqual(set(claims), {"visit", "business", "search", "transit", "study", "work", "fees"})
        self.assertEqual(len(sources), 7)
        self.assertEqual({key for c in claims.values() for key in c["sources"]}, set(sources))
        self.assertTrue(all(s.get("monitoring") == "manual" and s["monitoring_reason"] for s in sources.values()))
        for lang, phrases in {
            "en": {"visit": ("separate from European Netherlands", "90 days in any 180 days", "Some nationalities need a visa"),
                   "business": ("work permit (TWV)",),
                   "search": ("no job-seeker permit", "island test", "two different media"),
                   "transit": ("Caribbean visas",),
                   "study": ("MVV", "50%", "12 months"),
                   "work": ("MVV", "TWV", "gross minimum wage", "1 November 2026", "no tax debt"),
                   "fees": ("US dollars", "$326", "$196", "$58", "$36", "1 January 2027")},
            "vi": {"visit": ("tách biệt", "90 ngày trong bất kỳ 180 ngày", "Một số quốc tịch cần thị thực"),
                   "business": ("giấy phép lao động (TWV)",),
                   "search": ("Không có giấy phép dành cho người tìm việc", "kiểm tra trên đảo", "hai phương tiện"),
                   "transit": ("thị thực Caribe",),
                   "study": ("MVV", "50%", "12 tháng"),
                   "work": ("MVV", "TWV", "lương tối thiểu gộp", "1 tháng 11 năm 2026", "không nợ thuế"),
                   "fees": ("đô la Mỹ", "326 USD", "196 USD", "58 USD", "36 USD", "1 tháng 1 năm 2027")},
        }.items():
            for topic, tokens in phrases.items():
                for token in tokens:
                    self.assertIn(token, claims[topic]["text"][lang])

        with patch("requests.Session.request", side_effect=AssertionError("No authority requests")):
            for lang in UI:
                page = self.client.post("/boards/visas/language", follow_redirects=True,
                                        data={"lang": lang, "mode": "guide", "code": "BQ"})
                self.assertEqual(page.status_code, 200)
                doc = BeautifulSoup(page.get_data(as_text=True), "html.parser")
                content = lang if lang in ("en", "vi") else "en"
                self.assertEqual(UI[lang]["fallback"] in doc.get_text(), lang != content)
                self.assertEqual(len(doc.select("article")), 7)
                for article, claim in zip(doc.select("article"), claims.values()):
                    self.assertEqual(article.find("p", lang=content).get_text(), claim["text"][content])
                    self.assertEqual({a["href"] for a in article.select("a[href]")},
                                     {sources[key]["url"] for key in claim["sources"]})
                rows = doc.select("main section li")
                self.assertEqual(len(rows), 7)
                self.assertTrue(all(UI[lang]["manual"] in row.get_text() for row in rows))
            response = self.app.test_client().get("/visa-updates.atom?country=BQ")
            self.assertEqual(response.status_code, 200)
            self.assertFalse(ET.fromstring(response.data).findall("{http://www.w3.org/2005/Atom}entry"))

    def test_spain_guide_keeps_regulation_and_embassy_rules(self):
        from bs4 import BeautifulSoup
        from routes.visa_directory import UI

        claims = display_order(GUIDES["ES"]["claims"])
        sources = {s["id"]: s for s in GUIDES["ES"]["sources"]}
        self.assertEqual(set(claims), {"visit", "business", "search", "transit", "study", "work", "fees"})
        self.assertEqual(len(sources), 10)
        self.assertEqual({key for c in claims.values() for key in c["sources"]}, set(sources))
        self.assertTrue(all(s.get("monitoring") == "manual" and s["monitoring_reason"] for s in sources.values()))
        for lang, phrases in {
            "en": {"visit": ("Schengen visa", "90 days in any 180-day period", "EUR 118", "EUR 1,065"),
                   "business": ("national visa", "work authorization", "posted"),
                   "search": ("job-search visas", "12 months", "24 months", "60 days", "90 days"),
                   "transit": ("airport transit", "international transit area"),
                   "study": ("two months", "IPREM", "30 hours a week", "180 days"),
                   "work": ("hard-to-fill occupations", "eight-day", "one month", "one year", "three months", "1.0 and 1.6"),
                   "fees": ("VND 2,779,000", "VND 1,389,000", "VND 522,000", "17 December 2025", "reciprocity charges", "the United Kingdom, Canada, Ethiopia and Mauritania")},
            "vi": {"visit": ("thị thực Schengen", "90 ngày trong bất kỳ khoảng 180 ngày", "118 EUR", "1.065 EUR"),
                   "business": ("thị thực quốc gia", "giấy phép lao động", "cử sang"),
                   "search": ("thị thực tìm việc", "12 tháng", "24 tháng", "60 ngày", "90 ngày"),
                   "transit": ("quá cảnh sân bay", "khu vực quá cảnh quốc tế"),
                   "study": ("hai tháng", "IPREM", "30 giờ mỗi tuần", "180 ngày"),
                   "work": ("nghề khó tuyển", "tám ngày", "một tháng", "một năm", "ba tháng", "1,0 đến 1,6"),
                   "fees": ("2.779.000 VND", "1.389.000 VND", "522.000 VND", "17/12/2025", "phí đối ứng", "công dân Mỹ, Úc, Anh, Canada, Ethiopia và Mauritania")},
        }.items():
            for topic, tokens in phrases.items():
                for token in tokens:
                    self.assertIn(token, claims[topic]["text"][lang])

        with patch("requests.Session.request", side_effect=AssertionError("No authority requests")):
            for lang in UI:
                page = self.client.post("/boards/visas/language", follow_redirects=True,
                                        data={"lang": lang, "mode": "guide", "code": "ES"})
                self.assertEqual(page.status_code, 200)
                doc = BeautifulSoup(page.get_data(as_text=True), "html.parser")
                content = lang if lang in ("en", "vi") else "en"
                self.assertEqual(UI[lang]["fallback"] in doc.get_text(), lang != content)
                self.assertEqual(len(doc.select("article")), 7)
                for article, claim in zip(doc.select("article"), claims.values()):
                    self.assertEqual(article.find("p", lang=content).get_text(), claim["text"][content])
                    self.assertEqual({a["href"] for a in article.select("a[href]")},
                                     {sources[key]["url"] for key in claim["sources"]})
                rows = doc.select("main section li")
                self.assertEqual(len(rows), 10)
                self.assertTrue(all(UI[lang]["manual"] in row.get_text() for row in rows))
            response = self.app.test_client().get("/visa-updates.atom?country=ES")
            self.assertEqual(response.status_code, 200)
            self.assertFalse(ET.fromstring(response.data).findall("{http://www.w3.org/2005/Atom}entry"))

    def test_croatia_guide_keeps_aliens_act_rules(self):
        from bs4 import BeautifulSoup
        from routes.visa_directory import UI

        claims = display_order(GUIDES["HR"]["claims"])
        sources = {s["id"]: s for s in GUIDES["HR"]["sources"]}
        self.assertEqual(set(claims), {"visit", "business", "search", "transit", "study", "work", "fees"})
        self.assertEqual(len(sources), 7)
        self.assertEqual({key for c in claims.values() for key in c["sources"]}, set(sources))
        self.assertTrue(all(s.get("monitoring") == "manual" and s["monitoring_reason"] for s in sources.values()))
        for lang, phrases in {
            "en": {"visit": ("Schengen visa", "90 days in any 180-day period"),
                   "business": ("work registration certificate", "90 days", "30 days", "seven days"),
                   "search": ("higher education qualification obtained in Croatia", "one year", "60 days"),
                   "transit": ("airport transit", "international transit area"),
                   "study": ("three years", "31 October", "25 hours a week", "20 hours"),
                   "work": ("labour market test", "15 days", "90 days", "EUR 10,000", "1.5 times", "80%"),
                   "fees": ("EUR 93.00", "EUR 83.62", "EUR 55.74", "EUR 74.32", "EUR 46.45", "EUR 39.82", "EUR 9.29", "EUR 90")},
            "vi": {"visit": ("thị thực Schengen", "90 ngày trong bất kỳ khoảng 180 ngày"),
                   "business": ("giấy xác nhận đăng ký làm việc", "90 ngày", "30 ngày", "bảy ngày"),
                   "search": ("bằng đại học cấp tại Croatia", "một năm", "60 ngày"),
                   "transit": ("quá cảnh sân bay", "khu vực quá cảnh quốc tế"),
                   "study": ("ba năm", "31/10", "25 giờ mỗi tuần", "20 giờ"),
                   "work": ("kiểm tra thị trường lao động", "15 ngày", "90 ngày", "10.000 EUR", "1,5 lần", "80%"),
                   "fees": ("93,00 EUR", "83,62 EUR", "55,74 EUR", "74,32 EUR", "46,45 EUR", "39,82 EUR", "9,29 EUR", "90 EUR")},
        }.items():
            for topic, tokens in phrases.items():
                for token in tokens:
                    self.assertIn(token, claims[topic]["text"][lang])

        with patch("requests.Session.request", side_effect=AssertionError("No authority requests")):
            for lang in UI:
                page = self.client.post("/boards/visas/language", follow_redirects=True,
                                        data={"lang": lang, "mode": "guide", "code": "HR"})
                self.assertEqual(page.status_code, 200)
                doc = BeautifulSoup(page.get_data(as_text=True), "html.parser")
                content = lang if lang in ("en", "vi") else "en"
                self.assertEqual(UI[lang]["fallback"] in doc.get_text(), lang != content)
                self.assertEqual(len(doc.select("article")), 7)
                for article, claim in zip(doc.select("article"), claims.values()):
                    self.assertEqual(article.find("p", lang=content).get_text(), claim["text"][content])
                    self.assertEqual({a["href"] for a in article.select("a[href]")},
                                     {sources[key]["url"] for key in claim["sources"]})
                rows = doc.select("main section li")
                self.assertEqual(len(rows), 7)
                self.assertTrue(all(UI[lang]["manual"] in row.get_text() for row in rows))
            response = self.app.test_client().get("/visa-updates.atom?country=HR")
            self.assertEqual(response.status_code, 200)
            self.assertFalse(ET.fromstring(response.data).findall("{http://www.w3.org/2005/Atom}entry"))

    def test_italy_guide_keeps_consolidated_act_rules(self):
        from bs4 import BeautifulSoup
        from routes.visa_directory import UI

        claims = display_order(GUIDES["IT"]["claims"])
        sources = {s["id"]: s for s in GUIDES["IT"]["sources"]}
        self.assertEqual(set(claims), {"visit", "business", "search", "transit", "study", "work", "fees"})
        self.assertEqual(len(sources), 9)
        self.assertEqual({key for c in claims.values() for key in c["sources"]}, set(sources))
        self.assertTrue(all(s.get("monitoring") == "manual" and s["monitoring_reason"] for s in sources.values()))
        for lang, phrases in {
            "en": {"visit": ("Schengen visa", "90 days in any 180-day period", "eight days", "Questura"),
                   "business": ("nulla osta", "yearly quotas", "translators and interpreters"),
                   "search": ("no general job-seeker visa", "9 to 12 months"),
                   "transit": ("airport transit", "international transit area"),
                   "study": ("20 hours a week", "1,040 hours a year", "post office"),
                   "work": ("eight days", "Sportello Unico", "60 days", "15 days", "six months", "ISTAT"),
                   "fees": ("EUR 90", "EUR 80", "EUR 200")},
            "vi": {"visit": ("thị thực Schengen", "90 ngày trong bất kỳ khoảng 180 ngày", "tám ngày", "Questura"),
                   "business": ("nulla osta", "hạn ngạch hằng năm", "phiên dịch viên"),
                   "search": ("không có thị thực tìm việc", "9 đến 12 tháng"),
                   "transit": ("quá cảnh sân bay", "khu vực quá cảnh quốc tế"),
                   "study": ("20 giờ mỗi tuần", "1.040 giờ mỗi năm", "bưu điện"),
                   "work": ("tám ngày", "Sportello Unico", "60 ngày", "15 ngày", "sáu tháng", "ISTAT"),
                   "fees": ("90 EUR", "80 EUR", "200 EUR")},
        }.items():
            for topic, tokens in phrases.items():
                for token in tokens:
                    self.assertIn(token, claims[topic]["text"][lang])

        with patch("requests.Session.request", side_effect=AssertionError("No authority requests")):
            for lang in UI:
                page = self.client.post("/boards/visas/language", follow_redirects=True,
                                        data={"lang": lang, "mode": "guide", "code": "IT"})
                self.assertEqual(page.status_code, 200)
                doc = BeautifulSoup(page.get_data(as_text=True), "html.parser")
                content = lang if lang in ("en", "vi") else "en"
                self.assertEqual(UI[lang]["fallback"] in doc.get_text(), lang != content)
                self.assertEqual(len(doc.select("article")), 7)
                for article, claim in zip(doc.select("article"), claims.values()):
                    self.assertEqual(article.find("p", lang=content).get_text(), claim["text"][content])
                    self.assertEqual({a["href"] for a in article.select("a[href]")},
                                     {sources[key]["url"] for key in claim["sources"]})
                rows = doc.select("main section li")
                self.assertEqual(len(rows), 9)
                self.assertTrue(all(UI[lang]["manual"] in row.get_text() for row in rows))
            response = self.app.test_client().get("/visa-updates.atom?country=IT")
            self.assertEqual(response.status_code, 200)
            self.assertFalse(ET.fromstring(response.data).findall("{http://www.w3.org/2005/Atom}entry"))

    def test_austria_routes_stay_distinct_and_preserve_guest_access(self):
        from bs4 import BeautifulSoup
        from routes.visa_directory import UI

        claims = display_order(GUIDES["AT"]["claims"])
        sources = {s["id"]: s for s in GUIDES["AT"]["sources"]}
        self.assertEqual(set(claims), {"visit", "business", "search", "transit", "study", "work", "fees"})
        self.assertEqual(len(sources), 18)
        self.assertEqual({key for c in claims.values() for key in c["sources"]}, set(sources))
        self.assertTrue(all(s.get("monitoring") == "manual" and s["monitoring_reason"]
                            for s in sources.values()))
        for topic, key in (("transit", "at-bmi"), ("study", "at-grad"), ("work", "at-employer"),
                           ("search", "at-points"), ("search", "at-filing"), ("fees", "at-card")):
            self.assertIn(key, claims[topic]["sources"])
        for lang, phrases in {
            "en": {"search": ("six-month", "70 out of 100", "cannot start work", "in person", "job offer",
                              "employer filed for you", "wait abroad", "Family members"),
                   "transit": ("which nationalities", "Frankfurt", "type A"),
                   "study": ("20 hours", "12 months"), "work": ("45 days", "EU Blue Card"),
                   "fees": ("EUR 90", "EUR 195", "EUR 218")},
            "vi": {"search": ("sáu tháng", "70 trên 100", "chưa được đi làm", "đích thân"),
                   "transit": ("quốc tịch nào", "Frankfurt", "loại A"),
                   "study": ("20 giờ", "12 tháng"), "work": ("45 ngày", "Thẻ Xanh EU"),
                   "fees": ("90 EUR", "195 EUR", "218 EUR")}
        }.items():
            for topic, tokens in phrases.items():
                for token in tokens:
                    self.assertIn(token, claims[topic]["text"][lang])

        with patch("requests.Session.request", side_effect=AssertionError("No authority requests")):
            for lang in UI:
                page = self.client.post("/boards/visas/language", follow_redirects=True,
                                        data={"lang": lang, "mode": "guide", "code": "AT"})
                self.assertEqual(page.status_code, 200)
                doc = BeautifulSoup(page.get_data(as_text=True), "html.parser")
                content = lang if lang in ("en", "vi") else "en"
                self.assertEqual(UI[lang]["fallback"] in doc.get_text(), lang != content)
                self.assertEqual(len(doc.select("article")), 7)
                for article, claim in zip(doc.select("article"), claims.values()):
                    self.assertEqual(article.find("p", lang=content).get_text(), claim["text"][content])
                    self.assertEqual({a["href"] for a in article.select("a[href]")},
                                     {sources[key]["url"] for key in claim["sources"]})
                rows = doc.select("main section li")
                self.assertEqual(len(rows), 18)
                self.assertTrue(all(UI[lang]["manual"] in row.get_text() for row in rows))
            response = self.app.test_client().get("/visa-updates.atom?country=AT")
            self.assertEqual(response.status_code, 200)
            self.assertFalse(ET.fromstring(response.data).findall("{http://www.w3.org/2005/Atom}entry"))

    def test_points_transition_and_swedish_completion_exception(self):
        from bs4 import BeautifulSoup
        cases = [
            ("AU", "au-work", "au-points-reform-2026",
             ("189, 190 and 491", "16 December 2026", "awaiting a final decision",
              "discretionary", "qualifying score", "end of the day", "1 July 2027"),
             ("189, 190 hay 491", "16/12/2026", "chưa có quyết định cuối cùng",
              "tùy từng trường hợp", "mức điểm tối thiểu", "cuối ngày", "01/07/2027")),
            ("SE", "se-study", "se-study-ordinance",
             ("11 June 2026", "15 hours per week", "at least two semesters",
              "degree or completion certificate", "not applying", "unfinished programme"),
             ("11/06/2026", "15 giờ mỗi tuần", "ít nhất hai học kỳ",
              "bằng hoặc giấy chứng nhận", "không xin", "chưa hoàn tất chương trình")),
        ]
        for code, claim_id, source_id, en, vi in cases:
            guide = GUIDES[code]
            claim = next(c for c in guide["claims"] if c["id"] == claim_id)
            src = next(s for s in guide["sources"] if s["id"] == source_id)
            self.assertIn(source_id, claim["sources"])
            self.assertEqual(src["monitoring"], "manual")
            for lang, expected in (("en", en), ("vi", vi), ("de", en)):
                response = self.client.post("/boards/visas/language", follow_redirects=True,
                                            data={"mode": "guide", "code": code, "lang": lang})
                doc = BeautifulSoup(response.data, "html.parser", from_encoding="utf-8")
                article = doc.find("a", href=src["url"]).find_parent("article")
                shown = "vi" if lang == "vi" else (lang if claim_id in TRANSLATIONS.get(lang, {}) else "en")
                self.assertEqual(article.find("p")["lang"], shown)
                # A translated section keeps the English one click away.
                for phrase in expected:
                    self.assertIn(phrase, article.get_text())
        self.assertEqual(self.client.get("/api/visa-directory").get_json()["published"], 0)

    def test_belgium_guide_keeps_embassy_and_regional_rules(self):
        from bs4 import BeautifulSoup
        from routes.visa_directory import UI

        claims = display_order(GUIDES["BE"]["claims"])
        sources = {s["id"]: s for s in GUIDES["BE"]["sources"]}
        self.assertEqual(set(claims), {"visit", "business", "search", "transit", "study", "work", "fees"})
        self.assertEqual(len(sources), 11)
        self.assertEqual({key for c in claims.values() for key in c["sources"]}, set(sources))
        self.assertTrue(all(s.get("monitoring") == "manual" and s["monitoring_reason"] for s in sources.values()))
        for lang, phrases in {
            "en": {"visit": ("Schengen visa (type C)", "90 days", "VFS", "does not allow paid work"),
                   "business": ("EUR 30,000", "at least 3 weeks", "6 months", "90 days"),
                   "search": ("no job-seeker visa", "12 months"),
                   "transit": ("airport transit", "international transit area"),
                   "study": ("annex 32", "EUR 30,000", "20 hours a week", "12 months"),
                   "work": ("single permit", "4 May 2026", "annex 46 or 47", "8 days"),
                   "fees": ("1 October 2026", "EUR 90", "EUR 45", "EUR 250", "local currency", "Immigration Office", "Neither fee is refunded")},
            "vi": {"visit": ("thị thực Schengen (loại C)", "90 ngày", "VFS"),
                   "business": ("30.000 EUR", "3 tuần", "6 tháng"),
                   "search": ("không có thị thực tìm việc", "12 tháng"),
                   "transit": ("quá cảnh sân bay", "khu vực quá cảnh quốc tế"),
                   "study": ("phụ lục 32", "30.000 EUR", "20 giờ mỗi tuần"),
                   "work": ("giấy phép tổng hợp", "04/05/2026", "phụ lục 46 hoặc 47", "8 ngày"),
                   "fees": ("01/10/2026", "90 EUR", "45 EUR", "250 EUR", "tiền địa phương", "không được hoàn lại")},
        }.items():
            for topic, tokens in phrases.items():
                for token in tokens:
                    self.assertIn(token, claims[topic]["text"][lang])

        with patch("requests.Session.request", side_effect=AssertionError("No authority requests")):
            for lang in UI:
                page = self.client.post("/boards/visas/language", follow_redirects=True,
                                        data={"lang": lang, "mode": "guide", "code": "BE"})
                self.assertEqual(page.status_code, 200)
                doc = BeautifulSoup(page.get_data(as_text=True), "html.parser")
                translated = TRANSLATIONS.get(lang, {})
                content = lang if lang in ("en", "vi") or translated else "en"
                self.assertEqual(UI[lang]["fallback"] in doc.get_text(), lang not in ("en", "vi") and not translated)
                self.assertEqual(UI[lang]["translatedAll"] in doc.get_text(), bool(translated))
                self.assertEqual(len(doc.select("article")), 7)
                for article, claim in zip(doc.select("article"), claims.values()):
                    expected = translated[claim["id"]]["text"] if translated else claim["text"][content]
                    self.assertEqual(article.find("p", lang=content).get_text(), expected)
                    self.assertEqual({a["href"] for a in article.select("a[href]")},
                                     {sources[key]["url"] for key in claim["sources"]})
                rows = doc.select("main section li")
                self.assertEqual(len(rows), 11)
                self.assertTrue(all(UI[lang]["manual"] in row.get_text() for row in rows))
            response = self.app.test_client().get("/visa-updates.atom?country=BE")
            self.assertEqual(response.status_code, 200)
            self.assertFalse(ET.fromstring(response.data).findall("{http://www.w3.org/2005/Atom}entry"))

    def test_france_guide_keeps_student_hours_and_talent_rules(self):
        from bs4 import BeautifulSoup
        from routes.visa_directory import UI

        claims = display_order(GUIDES["FR"]["claims"])
        sources = {s["id"]: s for s in GUIDES["FR"]["sources"]}
        self.assertEqual(set(claims), {"visit", "business", "search", "transit", "study", "work", "fees"})
        self.assertEqual(len(sources), 9)
        self.assertEqual({key for c in claims.values() for key in c["sources"]}, set(sources))
        self.assertTrue(all(s.get("monitoring") == "manual" and s["monitoring_reason"] for s in sources.values()))
        for lang, phrases in {
            "en": {"visit": ("Schengen visa", "90 days", "not paid work"),
                   "business": ("work authorisation",),
                   "search": ("no general job-seeker visa", "one-year card", "4 years", "EUR 2,846.02"),
                   "transit": ("airport transit", "international transit area"),
                   "study": ("964 hours", "60%", "2 working days"),
                   "work": ("3 weeks", "2 months", "55%", "EUR 39,582", "EUR 59,373", "4 years"),
                   "fees": ("EUR 90", "1 May 2026", "EUR 300", "EUR 100", "EUR 350", "EUR 150", "EUR 250")},
            "vi": {"visit": ("thị thực Schengen", "90 ngày"),
                   "business": ("giấy phép lao động",),
                   "search": ("không có thị thực tìm việc", "thẻ một năm", "4 năm", "2.846,02 EUR"),
                   "transit": ("quá cảnh sân bay", "khu vực quá cảnh quốc tế"),
                   "study": ("964 giờ", "60%", "2 ngày làm việc"),
                   "work": ("3 tuần", "2 tháng", "55%", "39.582 EUR", "59.373 EUR", "4 năm"),
                   "fees": ("90 EUR", "01/05/2026", "300 EUR", "100 EUR", "350 EUR", "150 EUR", "250 EUR")},
        }.items():
            for topic, tokens in phrases.items():
                for token in tokens:
                    self.assertIn(token, claims[topic]["text"][lang])

        with patch("requests.Session.request", side_effect=AssertionError("No authority requests")):
            for lang in UI:
                page = self.client.post("/boards/visas/language", follow_redirects=True,
                                        data={"lang": lang, "mode": "guide", "code": "FR"})
                self.assertEqual(page.status_code, 200)
                doc = BeautifulSoup(page.get_data(as_text=True), "html.parser")
                translated = TRANSLATIONS.get(lang, {})
                content = lang if lang in ("en", "vi") or translated else "en"
                self.assertEqual(UI[lang]["fallback"] in doc.get_text(), lang not in ("en", "vi") and not translated)
                self.assertEqual(UI[lang]["translatedAll"] in doc.get_text(), bool(translated))
                self.assertEqual(len(doc.select("article")), 7)
                for article, claim in zip(doc.select("article"), claims.values()):
                    expected = translated[claim["id"]]["text"] if translated else claim["text"][content]
                    self.assertEqual(article.find("p", lang=content).get_text(), expected)
                    self.assertEqual({a["href"] for a in article.select("a[href]")},
                                     {sources[key]["url"] for key in claim["sources"]})
                rows = doc.select("main section li")
                self.assertEqual(len(rows), 9)
                self.assertTrue(all(UI[lang]["manual"] in row.get_text() for row in rows))
            response = self.app.test_client().get("/visa-updates.atom?country=FR")
            self.assertEqual(response.status_code, 200)
            self.assertFalse(ET.fromstring(response.data).findall("{http://www.w3.org/2005/Atom}entry"))

    def test_chile_guide_keeps_transitory_stay_and_residence_rules(self):
        from bs4 import BeautifulSoup
        from routes.visa_directory import UI

        claims = display_order(GUIDES["CL"]["claims"])
        sources = {s["id"]: s for s in GUIDES["CL"]["sources"]}
        self.assertEqual(set(claims), {"visit", "business", "search", "transit", "study", "work", "fees"})
        self.assertEqual(len(sources), 9)
        self.assertEqual({key for c in claims.values() for key in c["sources"]}, set(sources))
        self.assertTrue(all(s.get("monitoring") == "manual" and s["monitoring_reason"] for s in sources.values()))
        for lang, phrases in {
            "en": {"visit": ("who needs a visa", "90 days", "once", "does not allow paid work"),
                   "business": ("150%", "multiple-entry business permit"),
                   "search": ("no job-seeker permit", "90 days", "45 days", "1 year"),
                   "transit": ("2025 table",),
                   "study": ("60 days", "30 hours a week"),
                   "work": ("2 years", "5 years", "Habilitación Laboral"),
                   "fees": ("USD 100", "150%", "CLP 142,726")},
            "vi": {"visit": ("không cần thị thực", "90 ngày"),
                   "business": ("150%",),
                   "search": ("không có giấy phép tìm việc", "45 ngày", "1 năm"),
                   "transit": ("năm 2025",),
                   "study": ("60 ngày", "30 giờ mỗi tuần"),
                   "work": ("2 năm", "5 năm", "Habilitación Laboral"),
                   "fees": ("100 USD", "150%", "142.726 CLP")},
        }.items():
            for topic, tokens in phrases.items():
                for token in tokens:
                    self.assertIn(token, claims[topic]["text"][lang])

        with patch("requests.Session.request", side_effect=AssertionError("No authority requests")):
            for lang in UI:
                page = self.client.post("/boards/visas/language", follow_redirects=True,
                                        data={"lang": lang, "mode": "guide", "code": "CL"})
                self.assertEqual(page.status_code, 200)
                doc = BeautifulSoup(page.get_data(as_text=True), "html.parser")
                content = lang if lang in ("en", "vi") else "en"
                self.assertEqual(UI[lang]["fallback"] in doc.get_text(), lang != content)
                self.assertEqual(len(doc.select("article")), 7)
                for article, claim in zip(doc.select("article"), claims.values()):
                    self.assertEqual(article.find("p", lang=content).get_text(), claim["text"][content])
                    self.assertEqual({a["href"] for a in article.select("a[href]")},
                                     {sources[key]["url"] for key in claim["sources"]})
                rows = doc.select("main section li")
                self.assertEqual(len(rows), 9)
                self.assertTrue(all(UI[lang]["manual"] in row.get_text() for row in rows))
            response = self.app.test_client().get("/visa-updates.atom?country=CL")
            self.assertEqual(response.status_code, 200)
            self.assertFalse(ET.fromstring(response.data).findall("{http://www.w3.org/2005/Atom}entry"))

    def test_iceland_search_and_study_rules_in_both_languages(self):
        claims = display_order(GUIDES["IS"]["claims"])
        phrases = {
            "visit": (("continuous stay", "other Schengen countries", "wait outside Iceland"),
                      ("lưu trú liên tục", "các nước Schengen khác", "ở ngoài Iceland")),
            "business": (("90 days per calendar year", "each assignment"),
                         ("90 ngày trong một năm dương lịch", "Mỗi đợt công tác")),
            "search": (("one year to find another expert job", "six months under the labour-shortage route",
                        "less than one month", "18 months from graduation"),
                       ("một năm để tìm việc khác đúng chuyên môn", "sáu tháng nếu thuộc diện thiếu lao động",
                        "dưới một tháng", "18 tháng kể từ ngày tốt nghiệp")),
            "transit": (("two non-Schengen flights", "border control"),
                        ("khu vực quốc tế", "qua cửa khẩu")),
            "study": (("60% of full-time across all employers", "limited to that placement"),
                      ("60%", "tính chung tất cả nơi làm", "chỉ được làm công việc trong chương trình đó")),
            "work": (("within three months of arrival", "six-month job search"),
                     ("trong vòng ba tháng kể từ ngày đến", "tìm việc ban đầu sáu tháng")),
            "fees": (("EUR 90", "ISK 80,000", "ISK 70,000", "ISK 12,200"),
                     ("90 EUR", "80.000 ISK", "70.000 ISK", "12.200 ISK")),
        }
        self.assertEqual(set(claims), set(phrases))
        for topic, pair in phrases.items():
            for lang, expected in zip(("en", "vi"), pair):
                with self.subTest(topic=topic, lang=lang):
                    for phrase in expected:
                        self.assertIn(phrase, claims[topic]["text"][lang])
        self.assertIn("is-foreign-law", claims["search"]["sources"])
        self.assertTrue({"is-foreign-law", "is-work-law", "is-student-docs"} <= set(claims["study"]["sources"]))

    def test_iceland_manual_sources_and_translated_guest_pages(self):
        from bs4 import BeautifulSoup
        from routes.visa_directory import UI

        with patch("requests.Session.request", side_effect=AssertionError("No remote lookups while browsing")):
            data = self.client.get("/api/visa-directory").get_json()
            country = next(d for d in data["destinations"] if d["code"] == "IS")
            self.assertTrue(country["verified"])
            self.assertEqual(country["status"], "manual")
            self.assertIsNone(country["last_success"])
            sources = {s["id"]: s for s in country["sources"]}
            self.assertEqual(len(sources), 20)
            self.assertTrue(all(s["status"] == "manual" and s["monitoring_reason"] for s in sources.values()))
            claims = list(display_order(GUIDES["IS"]["claims"]).values())
            self.assertEqual({sid for c in claims for sid in c["sources"]}, set(sources))
            for lang, content in (("en", "en"), ("vi", "vi"), ("fr", "en")):
                with self.subTest(language=lang):
                    page = self.client.post("/boards/visas/language", follow_redirects=True,
                                            data={"lang": lang, "mode": "guide", "code": "IS"})
                    self.assertEqual(page.status_code, 200)
                    self.assertEqual(page.headers["Content-Language"], lang)
                    doc = BeautifulSoup(page.get_data(as_text=True), "html.parser")
                    self.assertIn(UI[lang]["manual"], doc.get_text())
                    self.assertEqual(UI[lang]["fallback"] in doc.get_text(), content != lang)
                    articles = doc.select("article")
                    self.assertEqual(len(articles), 7)
                    for article, claim in zip(articles, claims):
                        self.assertEqual(article.find("p", lang=content).get_text(), claim["text"][content])
                        self.assertEqual({a["href"] for a in article.select("a[href]")},
                                         {sources[sid]["url"] for sid in claim["sources"]})
            feed = self.app.test_client().get("/visa-updates.atom?country=IS")
            self.assertEqual(feed.status_code, 200)
            self.assertFalse(ET.fromstring(feed.data).findall("{http://www.w3.org/2005/Atom}entry"))

    def test_estonia_study_expiry_registration_and_2027_transition(self):
        claims = display_order(GUIDES["EE"]["claims"])
        expected = {
            "search": (("scheduled date", "270", "work without a separate", "D visa alone", "revoked"),
                       ("đúng ngày", "270", "được đi làm", "Chỉ có thị thực D", "thu hồi")),
            "study": (("365 days in 12", "does not interfere"), ("365 ngày trong 12", "không ảnh hưởng")),
            "work": (("365 days in 455", "270 in 365", "1 January 2027", "§ 176²",
                      "Earlier filings", "expiry or revocation", "registration continues", "registered main activity"),
                     ("365 ngày trong 455", "270 ngày trong 365", "01/01/2027", "§ 176²",
                      "nộp trước đó", "hết hạn hoặc bị thu hồi", "vẫn tiếp tục", "ngành chính đã đăng ký")),
            "fees": (("EUR 90", "EUR 120", "EUR 45", "EUR 60"), ("90 EUR", "120 EUR", "45 EUR", "60 EUR")),
        }
        for topic, pair in expected.items():
            for lang, phrases in zip(("en", "vi"), pair):
                with self.subTest(topic=topic, language=lang):
                    for phrase in phrases:
                        self.assertIn(phrase, claims[topic]["text"][lang])
        self.assertTrue({"ee-act", "ee-jan-act", "ee-expiry"} <= set(claims["search"]["sources"]))
        self.assertTrue({"ee-registration", "ee-act", "ee-jan-act", "ee-sectors"} <= set(claims["work"]["sources"]))
        self.assertIn("309¹⁹", claims["work"]["locators"]["ee-jan-act"]["label"])

    def test_estonia_manual_evidence_guest_fallback_and_empty_feed(self):
        from bs4 import BeautifulSoup
        from routes.visa_directory import UI

        guide = GUIDES["EE"]
        sources = {s["id"]: s for s in guide["sources"]}
        self.assertEqual(len(sources), 15)
        self.assertTrue(sources["ee-act"]["url"].endswith("/130062026103"))
        self.assertTrue(sources["ee-jan-act"]["url"].endswith("/104122026043"))
        self.assertEqual({i for c in guide["claims"] for i in c["sources"]}, set(sources))
        with tempfile.TemporaryDirectory() as tmp, patch.dict(GUIDES, {"EE": guide}, clear=True):
            run_due(Path(tmp) / "state.json", fetch=lambda *_: self.fail("unverified automated request"))
        with patch("requests.Session.request", side_effect=AssertionError("external request while browsing")):
            data = self.client.get("/api/visa-directory").get_json()
            country = next(d for d in data["destinations"] if d["code"] == "EE")
            self.assertEqual(country["status"], "manual")
            self.assertTrue(all(s["status"] == "manual" and s["monitoring_reason"] and not s.get("last_attempt")
                                for s in country["sources"]))
            for lang in UI:
                with self.subTest(language=lang):
                    page = self.client.post("/boards/visas/language", follow_redirects=True,
                                            data={"lang": lang, "mode": "guide", "code": "EE"})
                    self.assertEqual(page.status_code, 200)
                    self.assertEqual(page.headers["Content-Language"], lang)
                    doc = BeautifulSoup(page.get_data(as_text=True), "html.parser")
                    content = lang if lang in ("en", "vi") else "en"
                    self.assertIn(UI[lang]["disclaimer"], doc.get_text())
                    self.assertEqual(UI[lang]["fallback"] in doc.get_text(), lang != content)
                    self.assertEqual(len(doc.select("article")), 7)
                    for article, claim in zip(doc.select("article"), display_order(guide["claims"]).values()):
                        self.assertEqual(article.find("p", lang=content).get_text(), claim["text"][content])
                        self.assertEqual({a["href"] for a in article.select("a[href]")},
                                         {sources[i]["url"] for i in claim["sources"]})
            guest = self.app.test_client()
            self.assertEqual(guest.get("/boards/visas/EE").status_code, 200)  # Guests browse without the agreement.
            feed = guest.get("/visa-updates.atom?country=EE")
            self.assertEqual(feed.status_code, 200)
            self.assertFalse(ET.fromstring(feed.data).findall("{http://www.w3.org/2005/Atom}entry"))

    def test_language_and_visitor_agreement(self):
        anonymous = self.app.test_client()
        # Guests read the directory without first accepting the Terms of Use.
        self.assertEqual(anonymous.get("/boards/visas/GB").status_code, 200)
        self.assertNotEqual(anonymous.get("/api/visa-directory").status_code, 428)
        self.client.post("/boards/visas/language", data={"lang": "vi", "mode": "guide", "code": "HK"})
        response = self.client.get("/boards/visas/HK")
        self.assertEqual(response.headers["Content-Language"], "vi")
        self.assertIn("Hướng dẫn thị thực".encode(), response.data)
        self.assertIn("Hồng Kông".encode(), response.data)
        self.assertIn(b"/terms", response.data)

    def test_visitor_agreement_only_no_account(self):
        # The real acceptance flow creates a receipt, not a user account or JWT.
        from extensions import db
        from models import User, VisitorAgreement
        self.assertEqual(self.app.test_client().get("/boards/visas").status_code, 200)
        guest = agreed_client(self.app)
        with self.app.app_context():
            self.assertEqual(db.session.query(User).count(), 0)
            self.assertGreaterEqual(db.session.query(VisitorAgreement).count(), 1)
        for url in ("/boards/visas", "/boards/visas/HK", "/boards/visas/VN",
                    "/boards/visas/updates", "/boards/visas?q=Hong+Kong"):
            result = guest.get(url)
            self.assertEqual(result.status_code, 200, url)
            self.assertIn(b"No account or login required.", result.data)
            self.assertNotIn(b'name="password"', result.data)
        self.assertEqual(guest.get("/visa-updates.atom").status_code, 200)

    def test_manual_sources_remain_visible_but_are_not_counted_as_monitored(self):
        path = Path(self.temp.name) / "state.json"
        state = empty_state()
        source = GUIDES["AU"]["sources"][0]
        now = 1796774400
        apply_success(state, "AU", source, "a" * 64, now)
        apply_failure(state, "AU", source, CheckFailure("HTTP 403"), now + 1)
        save_state(path, state)
        with patch("requests.Session.request", side_effect=AssertionError("Browsing must not fetch sources")):
            data = self.client.get("/api/visa-directory").get_json()
            au = next(d for d in data["destinations"] if d["code"] == "AU")
            self.assertTrue(au["verified"])
            self.assertEqual(au["status"], "manual")
            manual = [s for s in au["sources"] if s.get("monitoring") == "manual"]
            automatic = [s for s in au["sources"] if s.get("monitoring") != "manual"]
            home_affairs = [s for s in manual if "immi.homeaffairs.gov.au/" in s["url"]]
            self.assertEqual(len(home_affairs), 9)
            self.assertTrue(all("HTTP 403" in s["monitoring_reason"] for s in home_affairs))
            self.assertEqual({s["id"] for s in manual if s not in home_affairs}, {"au-points-reform-2026"})
            self.assertTrue(all(s["status"] == "manual" for s in manual))
            self.assertTrue(automatic)
            self.assertTrue(all(s.get("status", "never") == "never" for s in automatic))
            self.assertEqual(au["sources"][0]["last_success"], state["sources"][source["id"]]["last_success"])
            self.assertEqual(data["published"], 0)
            response = self.client.get("/boards/visas/AU")
            self.assertEqual(response.status_code, 200)
            self.assertIn(UI["en"]["manual"].encode(), response.data)
        self.assertIn(b"Automated access denied (HTTP 403", response.data)

    def test_irish_origin_hold_preserves_history_and_other_authorities(self):
        from urllib.parse import urlsplit

        sources = GUIDES["IE"]["sources"]
        first = {"ie-entry-body", "ie-visitor-body", "ie-long-work-body", "ie-fees-body"}
        later = {"ie-border", "ie-business", "ie-atypical", "ie-transit", "ie-study", "ie-stamps"}
        held = {s["id"] for s in sources if urlsplit(s["url"]).hostname == "www.irishimmigration.ie"}
        active = {"ie-general-permit", "ie-critical-permit", "ie-critical-list"}
        self.assertEqual(held, first | later)
        self.assertEqual({s["id"] for s in sources if s.get("monitoring") == "manual"}, held)
        self.assertEqual({s["id"] for s in sources} - held, active)
        for src in sources:
            if src["id"] in held:
                day = 15 if src["id"] in first else 16
                self.assertIn(f"HTTP 403 on {day} December 2026", src["monitoring_reason"])
        # A restart may load an older snapshot. The manual labels must never
        # manufacture a failure or erase a successful check in that snapshot.
        for recorded in (set(), first, held):
            with self.subTest(recorded_failures=len(recorded)):
                self._check_irish_state(sources, held, active, recorded)

    def _check_irish_state(self, sources, held, active, recorded):
        from bs4 import BeautifulSoup
        from routes.visa_directory import UI

        path = Path(self.app.config["VISA_STATE_PATH"])
        state, now = empty_state(), 1796774400
        for src in sources:
            apply_success(state, "IE", src, "a" * 64, now)
            if src["id"] in recorded:
                apply_success(state, "IE", src, "b" * 64, now + 1, [])
                apply_failure(state, "IE", src, CheckFailure("HTTP 403", 86400), now + 2)
        save_state(path, state)
        calls = []

        def fake_fetch(session, src, cache):
            calls.append(src["id"])
            return "a" * 64

        with patch.dict(GUIDES, {"IE": GUIDES["IE"]}, clear=True):
            # Each run reloads the state file. An immediate restart must respect the due time.
            for day, expected in ((2, active), (2, set()), (4, active)):
                calls.clear()
                run_due(path, clock=lambda: now + day * 86400, fetch=fake_fetch)
                self.assertCountEqual(calls, expected)
        persisted = load_state(path)
        data = self.client.get("/api/visa-directory").get_json()
        ie = next(d for d in data["destinations"] if d["code"] == "IE")
        self.assertEqual(len(ie["sources"]), 13)
        self.assertEqual(ie["status"], "manual")
        self.assertEqual(data["published"], 0)
        for key in ("overrides", "verified", "updates"):
            self.assertEqual(persisted[key], state[key])
        for src in ie["sources"]:
            key = src["id"]
            if key in held:
                self.assertEqual(persisted["sources"][key], state["sources"][key])
                self.assertEqual(src["status"], "manual")
                self.assertEqual(src["last_success"], state["sources"][key]["last_success"])
                self.assertEqual(src.get("error"), "HTTP 403" if key in recorded else None)
                self.assertIn("HTTP 403", src["monitoring_reason"])
            else:
                self.assertEqual(src["status"], "ok")
        for lang in ("en", "vi", "de"):
            page = self.client.post("/boards/visas/language", follow_redirects=True,
                                    data={"mode": "guide", "code": "IE", "lang": lang})
            self.assertEqual(page.status_code, 200)
            doc = BeautifulSoup(page.get_data(as_text=True), "html.parser")
            rows = doc.select("main section li")
            self.assertEqual(len(rows), 13)
            for row, src in zip(rows, sources):
                self.assertEqual(row.a["href"], src["url"])
                label = "manual" if src["id"] in held else "checking"
                self.assertIn(UI[lang][label], row.get_text())
                if label == "manual":
                    self.assertIn(src["monitoring_reason"], row.get_text())
                    self.assertIn(state["sources"][src["id"]]["last_success"], row.get_text())
        for query in ("", "?country=IE"):
            response = self.app.test_client().get("/visa-updates.atom" + query)
            self.assertEqual(response.status_code, 200)
            self.assertFalse(ET.fromstring(response.data).findall("{http://www.w3.org/2005/Atom}entry"))

    def test_access_pause_keeps_guest_dates_and_feed(self):
        from routes.visa_directory import UI
        path = Path(self.app.config["VISA_STATE_PATH"])
        state = empty_state()
        first, peer, *_ = GUIDES["GB"]["sources"]
        now = 1796774400
        apply_success(state, "GB", peer, "a" * 64, now - 86400)
        for reason in ("HTTP 429", "HTTP 403"):
            apply_failure(state, "GB", first, CheckFailure(reason, 7200), now)
            save_state(path, state)
            with patch("routes.visa_directory.time") as clock, \
                    patch("requests.Session.request", side_effect=AssertionError("unexpected network access")):
                clock.time.return_value = now + 1
                response = self.client.get("/api/visa-directory")
                self.assertEqual(response.status_code, 200)
                data = response.get_json()
                gb = next(row for row in data["destinations"] if row["code"] == "GB")
                self.assertEqual(gb["status"], "manual")
                for src in gb["sources"]:
                    self.assertNotIn("monitoring", src)
                    self.assertEqual(src["status"], "manual")
                    self.assertEqual(src["origin_hold"]["reason"], reason)
                    self.assertEqual(src.get("last_attempt"), state["sources"].get(src["id"], {}).get("last_attempt"))
                self.assertEqual(gb["sources"][1]["last_success"], state["sources"][peer["id"]]["last_success"])
                for lang in ("en", "vi"):
                    self.client.post("/boards/visas/language", data={"lang": lang, "mode": "guide", "code": "GB"})
                    page = self.client.get("/boards/visas/GB").get_data(as_text=True)
                    self.assertIn(UI[lang]["manual"], page)
                    self.assertIn(reason, page)
                for suffix in ("", "?country=GB"):
                    feed = ET.fromstring(self.client.get("/visa-updates.atom" + suffix).data)
                    self.assertIsNone(feed.find("{http://www.w3.org/2005/Atom}entry"))
                self.assertEqual(load_state(path), state)

    def test_us_access_denials_preserved_and_legal_source_candidate(self):
        data = self.client.get("/api/visa-directory").get_json()
        us = next(d for d in data["destinations"] if d["code"] == "US")
        denied = [s for s in us["sources"] if s["url"].startswith("https://travel.state.gov/")]
        self.assertEqual(len(denied), 10)
        self.assertTrue(all(s["status"] == "manual" for s in denied))
        alternative = next(s for s in us["sources"] if s["id"] == "us-proclamation-10998-gpo")
        self.assertNotEqual(alternative.get("monitoring"), "manual")
        self.assertEqual(alternative.get("status", "never"), "never")
        self.assertIn(b"govinfo.gov/content/pkg/FR-2025-12-19/html/2025-23570.htm",
                      self.client.get("/boards/visas/US").data)

    def test_guides_list_the_official_authority_contact(self):
        # VISA-20261223-191 (John, 23 Dec): users see the visa authority's
        # published contact. Iceland, Croatia and Austria publish none we could
        # verify on the authority's own site, and directories don't count.
        missing = {code for code, guide in GUIDES.items() if not guide.get("contact")}
        self.assertEqual(missing, {"IS", "HR", "AT"})
        self.assertFalse([c for c, g in GUIDES.items() if "consular-protection.ec.europa.eu" in g.get("contact", "")])
        for code, guide in GUIDES.items():
            if guide.get("contact"):
                self.assertRegex(guide["contact"], r"^(https://|mailto:)", code)
        self.assertEqual(GUIDES["TW"]["contact"], "https://www.boca.gov.tw/sp-foof-countrycp-01-8-f4a19-2.html")
        page = self.client.get("/boards/visas/BE")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"https://dofi.ibz.be/en/contact", page.data)
        self.assertIn(b"Contact the authority", page.data)

    def test_french_guiana_is_outside_schengen_in_both_languages(self):
        # VISA-20261223-192: overseas visa, EUR 60 fee, French work rules.
        gf = display_order(GUIDES["GF"]["claims"])
        self.assertEqual(set(gf), {"visit", "business", "search", "transit", "study", "work", "fees"})
        self.assertEqual(len(GUIDES["GF"]["sources"]), 8)
        self.assertTrue(all(s["monitoring"] == "manual" for s in GUIDES["GF"]["sources"]))
        for topic, en, vi in (("visit", "not of the Schengen area", "không thuộc khu vực Schengen"),
                              ("visit", "3 months", "3 tháng"),
                              ("fees", "EUR 60", "60 EUR"), ("fees", "EUR 99", "99 EUR"),
                              ("study", "964 hours", "964 giờ"),
                              ("work", "21 May 2025", "21/05/2025")):
            self.assertIn(en, gf[topic]["text"]["en"])
            self.assertIn(vi, gf[topic]["text"]["vi"])
        page = self.client.get("/boards/visas/GF")
        self.assertEqual(page.status_code, 200)
        self.assertEqual(page.data.count(b"<article"), 7)

    def test_us_territory_guides_follow_federal_rules_with_local_routes(self):
        # VISA-20261223-193: PR, VI, GU and MP reuse the U.S. guide; Guam and
        # the CNMI add the Guam-CNMI waiver (Vietnam not listed), CW-1 and H-2B.
        for code in ("PR", "VI", "GU", "MP"):
            guide = GUIDES[code]
            claims = {c["topic"]: c for c in guide["claims"]}
            self.assertEqual(set(claims), {"visit", "business", "search", "transit", "study", "work", "fees"})
            self.assertTrue(all(s["monitoring"] == "manual" for s in guide["sources"]), code)
            self.assertIn(code.lower() + "-ina-definition", claims["visit"]["sources"])
            self.assertIn("part of the United States", claims["visit"]["text"]["en"])
            self.assertIn("một phần của Hoa Kỳ", claims["visit"]["text"]["vi"])
            self.assertIn("USD 185", claims["fees"]["text"]["en"])
            page = self.client.get("/boards/visas/" + code)
            self.assertEqual(page.status_code, 200)
            self.assertEqual(page.data.count(b"<article"), 7)
        for code in ("GU", "MP"):
            visit = {c["topic"]: c for c in GUIDES[code]["claims"]}["visit"]
            self.assertIn("Nationals of other countries need a U.S. visa", visit["text"]["en"])
            self.assertIn("Công dân các nước khác cần thị thực Hoa Kỳ", visit["text"]["vi"])
            self.assertIn("45 days", visit["text"]["en"])
        mp = display_order(GUIDES["MP"]["claims"])
        self.assertIn("31 December 2029", mp["work"]["text"]["en"])
        self.assertIn("31/12/2029", mp["work"]["text"]["vi"])
        self.assertIn("USD 200", mp["fees"]["text"]["en"])
        self.assertNotIn("CW-1 classification (", display_order(GUIDES["PR"]["claims"])["work"]["text"]["en"])

    def test_french_caribbean_and_reunion_guides_follow_the_overseas_rules(self):
        # VISA-20261223-194: same overseas-visa rules and EUR 60 fee as Guiana.
        for code, name in (("MQ", "Martinique"), ("GP", "Guadeloupe"), ("RE", "Réunion")):
            claims = {c["topic"]: c for c in GUIDES[code]["claims"]}
            self.assertEqual(len(claims), 7)
            self.assertTrue(claims["visit"]["text"]["en"].startswith(name + " is part of France"))
            self.assertIn("EUR 60", claims["fees"]["text"]["en"])
            for claim in claims.values():
                self.assertNotIn("Guiana", claim["text"]["en"])
                self.assertNotIn("Guyane", claim["text"]["vi"])
            self.assertEqual(self.client.get("/boards/visas/" + code).data.count(b"<article"), 7)

    def test_swedish_study_maintenance_shows_2026_and_2027_amounts(self):
        # VISA-20261223-195: MIGRFS 2026:14 sets 18% of the price base amount;
        # SEK 59,200 (2026) -> 10,656 and SEK 59,600 (2027) -> 10,728.
        study = {c["id"]: c for c in GUIDES["SE"]["claims"]}["se-study"]
        for en, vi in (("SEK 10,656 for applications made in 2026", "10.656 SEK cho hồ sơ nộp trong năm 2026"),
                       ("SEK 10,728 for applications made from 1 January 2027", "10.728 SEK cho hồ sơ nộp từ ngày 01/01/2027"),
                       ("18% of the price base amount", "18% mức giá cơ sở")):
            self.assertIn(en, study["text"]["en"])
            self.assertIn(vi, study["text"]["vi"])
        self.assertTrue({"se-study-maintenance-rule", "se-price-base-2027"} <= set(study["sources"]))
        self.assertEqual(round(59600 * 0.18), 10728)

    def test_luxembourg_guide_uses_the_belgian_embassy_route(self):
        # VISA-20261223-196: Belgium handles Luxembourg visas in Hanoi; visa D
        # applications go straight to the embassy since 1 October 2026.
        # VISA-20261223-200: the guide now states the general route for every
        # nationality and keeps Vietnam only as an example.
        lu = display_order(GUIDES["LU"]["claims"])
        self.assertEqual(set(lu), {"visit", "business", "search", "transit", "study", "work", "fees"})
        for topic, en, vi in (("visit", "country of residence", "nước bạn đang cư trú"),
                              ("work", "EUR 65,652 a year", "65.652 EUR mỗi năm"),
                              ("work", "1 October 2026", "01/10/2026"),
                              ("study", "15 hours a week", "15 giờ mỗi tuần"),
                              ("search", "12-month permit", "thẻ 12 tháng"),
                              ("fees", "EUR 250", "250 EUR"),
                              ("fees", "EUR 80", "80 EUR")):
            self.assertIn(en, lu[topic]["text"]["en"])
            self.assertIn(vi, lu[topic]["text"]["vi"])
        sources = {s["id"]: s for s in GUIDES["LU"]["sources"]}
        self.assertTrue(all(s["monitoring"] == "manual" for s in sources.values()))
        self.assertTrue(GUIDES["LU"]["contact"].startswith("https://guichet.public.lu/"))
        page = self.client.get("/boards/visas/LU")
        self.assertEqual(page.status_code, 200)
        self.assertIn("guichet.public.lu", page.get_data(as_text=True))

    def test_malta_and_peru_guides_cover_permits_and_visa_rules(self):
        # VISA-20261223-197: Malta via VFS in Vietnam and the employer-led single
        # permit; Peru's 12 Nov 2026 table gives Vietnam no visa exemption.
        for code in ("MT", "PE"):
            claims = {c["topic"]: c for c in GUIDES[code]["claims"]}
            self.assertEqual(set(claims), {"visit", "business", "search", "transit", "study", "work", "fees"})
            self.assertTrue(all(s["monitoring"] == "manual" for s in GUIDES[code]["sources"]))
            self.assertEqual(self.client.get("/boards/visas/" + code).data.count(b"<article"), 7)
        mt = display_order(GUIDES["MT"]["claims"])
        for topic, en, vi in (("visit", "representation agreements", "thỏa thuận đại diện"),
                              ("fees", "EUR 600", "600 EUR"),
                              ("study", "20 hours a week", "20 giờ mỗi tuần"),
                              ("work", "within 180 days", "trong vòng 180 ngày"),
                              ("search", "pre-departure course", "khóa học trước khi xuất cảnh")):
            self.assertIn(en, mt[topic]["text"]["en"])
            self.assertIn(vi, mt[topic]["text"]["vi"])
        pe = display_order(GUIDES["PE"]["claims"])
        for topic, en, vi in (("visit", "depends on your nationality", "tùy vào quốc tịch"),
                              ("visit", "183 days", "183 ngày"),
                              ("work", "at least one year", "ít nhất một năm"),
                              ("fees", "S/ 58.80", "58,80 sol")):
            self.assertIn(en, pe[topic]["text"]["en"])
            self.assertIn(vi, pe[topic]["text"]["vi"])
        self.assertEqual(GUIDES["PE"]["contact"], "https://www.gob.pe/migraciones")

    def test_uruguay_guide_requires_a_prior_authorised_visa(self):
        # VISA-20261223-198: DNM table marks Vietnam "Necesita Visa (5)" (prior
        # authorisation); work visa then temporary residence within 30 days.
        uy = display_order(GUIDES["UY"]["claims"])
        self.assertEqual(set(uy), {"visit", "business", "search", "transit", "study", "work", "fees"})
        for topic, en, vi in (("visit", "prior authorisation", "cho phép trước"),
                              ("visit", "20 working days", "20 ngày làm việc"),
                              ("work", "30 days", "30 ngày"),
                              ("search", "national minimum wage", "lương tối thiểu quốc gia"),
                              ("fees", "3 consular pesos", "3 peso lãnh sự")):
            self.assertIn(en, uy[topic]["text"]["en"])
            self.assertIn(vi, uy[topic]["text"]["vi"])
        self.assertTrue(all(s["monitoring"] == "manual" for s in GUIDES["UY"]["sources"]))
        self.assertEqual(self.client.get("/boards/visas/UY").data.count(b"<article"), 7)

    def test_isle_of_man_guide_uses_uk_visa_list_and_island_permits(self):
        # VISA-20261223-201: the Isle of Man follows the UK visa-national list,
        # runs its own Worker Migrant route and keeps a separate work permit
        # system for anyone who is not an Isle of Man worker.
        im = display_order(GUIDES["IM"]["claims"])
        self.assertEqual(set(im), {"visit", "business", "search", "transit", "study", "work", "fees"})
        for topic, en, vi in (("visit", "Common Travel Area", "Common Travel Area"),
                              ("visit", "Schengen visa does not", "thị thực Schengen thì không"),
                              ("work", "3 years and 1 month", "3 năm 1 tháng"),
                              ("work", "Immigration Employment Document", "Immigration Employment Document"),
                              ("study", "20 hours a week", "20 giờ mỗi tuần"),
                              ("fees", "£60", "60 bảng")):
            self.assertIn(en, im[topic]["text"]["en"])
            self.assertIn(vi, im[topic]["text"]["vi"])
        self.assertTrue(all(s["monitoring"] == "manual" for s in GUIDES["IM"]["sources"]))
        self.assertEqual(GUIDES["IM"]["contact"], "https://www.gov.im/categories/travel-traffic-and-motoring/immigration/contact-us/")
        self.assertEqual(self.client.get("/boards/visas/IM").data.count(b"<article"), 7)

    def test_guides_do_not_mislead_visa_exempt_applicants(self):
        # VISA-20261223-202: read as applicants from India, Nigeria, Brazil and
        # the US. Leaving a Schengen transit area does not always need a visa,
        # a business visa is only for visa-required nationals, and U.S.
        # citizens need no visa for the U.S. territories.
        for code, guide in GUIDES.items():
            for claim in guide["claims"]:
                self.assertNotRegex(claim["text"]["en"], r"(^|\. )If you leave it[^.]*, you need a Schengen visa\.|you need a Schengen visa\.$", claim["id"])
        be = display_order(GUIDES["BE"]["claims"])
        self.assertTrue(be["business"]["text"]["en"].startswith("If your nationality needs a Schengen visa"))
        # VISA-20261223-203: EES is live for every Schengen guide, ETIAS is not
        # (European Commission, read 23 Dec 2026); neighbour work routes.
        for code in ("DE", "NL", "SE", "FI", "NO", "DK", "EE", "IS", "PL", "CZ", "RO", "LV",
                     "ES", "HR", "IT", "AT", "BE", "FR", "LU", "MT"):
            visit = {c["topic"]: c for c in GUIDES[code]["claims"]}["visit"]
            self.assertIn("10 April 2026", visit["text"]["en"])
            self.assertIn("ETIAS", visit["text"]["vi"])
        for code in ("EE", "MT", "PL", "CZ", "RO", "LV"):
            work = {c["topic"]: c for c in GUIDES[code]["claims"]}["work"]
            self.assertIn("EU countries and Switzerland", work["text"]["en"])
        self.assertIn("subclass 444", display_order(GUIDES["AU"]["claims"])["work"]["text"]["en"])
        self.assertIn("Mercosur", display_order(GUIDES["UY"]["claims"])["work"]["text"]["en"])
        for code in ("PR", "VI", "GU", "MP"):
            visit = {c["topic"]: c for c in GUIDES[code]["claims"]}["visit"]
            self.assertIn("U.S. citizens do not need a visa.", visit["text"]["en"])
            self.assertIn("Công dân Hoa Kỳ không cần thị thực.", visit["text"]["vi"])

    def test_largest_guides_state_family_members_work_rights(self):
        # VISA-20261223-204 and -206: family members' work rights in the largest guides.
        guides = GUIDES
        expected = {
            "SE": ("granted a permit to work", "se-family-work"),
            "CZ": ("section 98(l)", "cz-employment"),
            "BE": ("Royal Decree of 2 September 2018", "be-bxl-work"),
            "US": ("H-4 status does not allow work by itself", "us-h4-work"),
            "FR": ("talent-family card", "fr-talent-family"),
            "PL": ("Article 159(1)", "pl-foreigners"),
            "DE": ("work without restriction once their residence permit", "de-family-work"),
            "NL": ("partners of students may not work", "nl-partner-work"),
            "TW": ("apply directly to the Ministry of Labor", "tw-fp-act"),
            "LV": ("Article 44(20)", "lv-immigration"),
            "GF": ("talent-family card", "gf-talent-family"),
            "MQ": ("talent-family card", "mq-talent-family"),
            "PR": ("H-4 status does not allow work by itself", "pr-h4-work"),
            "GU": ("H-4 status does not allow work by itself", "gu-h4-work"),
            "CL": ("as dependents may take up paid work", "cl-dependent"),
            "ES": ("Royal Decree 1155/2024, Article 65", "es-regulation"),
            "NO": ("without a separate work permit", "no-family-work"),
            "IT": ("Article 30(2)", "it-immigration-act"),
            "CA": ("at least 16 months left", "ca-family-owp"),
        }
        for code, (phrase, source_id) in expected.items():
            with self.subTest(code=code):
                work = next(c for c in guides[code]["claims"] if c["topic"] == "work")
                self.assertIn(phrase, work["text"]["en"])
                self.assertIn(source_id, work["sources"])
                self.assertIn(source_id, {s["id"] for s in guides[code]["sources"]})
        us_work = next(c for c in guides["US"]["claims"] if c["topic"] == "work")
        self.assertIn("us-l2-work", us_work["sources"])
        self.assertIn("L-2S", us_work["text"]["vi"])

    def test_register_time_fields_hold_dates(self):
        # VISA-20261224-207: records 196-203 were written with guide codes in
        # their time fields; corrections 205 and 207 supersede those fields.
        register = Path(__file__).resolve().parents[2] / "docs" / "visa-provenance.jsonl"
        records = [json.loads(line) for line in register.read_text(encoding="utf-8").splitlines() if line.strip()]
        corrected = set()
        for record in records:
            if record.get("TYPE") == "correction" and "RECORDED_ON" in record.get("ACTION", ""):
                corrected.update(re.findall(r"VISA-\d{8}-\d{3}", record.get("DERIVED_FROM", "")))
        date = re.compile(r"\d{4}-\d{2}-\d{2}|Dec(ember)? ?\d{1,2}")
        for record in records:
            rid = record["PROVENANCE_ID"]
            if rid in corrected:
                continue
            with self.subTest(record=rid):
                self.assertRegex(record["RECORDED_ON"], r"^\d{4}-\d{2}-\d{2}$")
                if record.get("EVENT_TIME") is not None:
                    self.assertRegex(record["EVENT_TIME"], date)
        self.assertTrue({"VISA-20261223-%03d" % n for n in range(196, 204)} <= corrected)

    def test_reviewed_translations_show_whole_sections_only(self):
        # VISA-20261224-208: a section is shown in another site language only
        # when a reviewed translation was made from exactly the English shown.
        from bs4 import BeautifulSoup
        from routes import visa_directory
        claims = list(display_order(GUIDES["SE"]["claims"]).values())
        first, second, third = claims[0], claims[1], claims[2]
        digest = visa_directory.english_digest
        table = {"es": {
            first["id"]: {"en_sha256": digest(first["text"]["en"]), "text": "Texto revisado uno", "reviewed": "2026-12-24"},
            second["id"]: {"en_sha256": digest("older English"), "text": "Texto antiguo", "reviewed": "2026-12-24"},
            third["id"]: {"en_sha256": digest(third["text"]["en"]), "text": "Borrador sin revisar"},
        }}
        labels = visa_directory.UI
        with patch.object(visa_directory, "TRANSLATIONS", table), \
                patch("requests.Session.request", side_effect=AssertionError("No authority requests")):
            page = self.client.post("/boards/visas/language", follow_redirects=True,
                                    data={"lang": "es", "mode": "guide", "code": "SE"})
            doc = BeautifulSoup(page.get_data(as_text=True), "html.parser")
            articles = doc.select("article")
            self.assertEqual(len(articles), 7)
            self.assertEqual(articles[0].find("p", lang="es").get_text(), "Texto revisado uno")
            self.assertIn(labels["es"]["reviewedTranslation"], articles[0].get_text())
            self.assertEqual(articles[0].select_one("details p[lang=en]").get_text(), first["text"]["en"])
            self.assertEqual(articles[0].select_one("details summary").get_text(), labels["es"]["showEnglish"])
            # Stale English and unreviewed drafts fall back to the whole English section.
            for article, claim in zip(articles[1:], claims[1:]):
                self.assertIsNone(article.find("p", lang="es"))
                self.assertEqual(article.find("p", lang="en").get_text(), claim["text"]["en"])
                self.assertIsNone(article.find("details"))
            notice = labels["es"]["partial"].replace("{n}", "1").replace("{total}", "7")
            self.assertIn(notice, doc.get_text())
            self.assertNotIn(labels["es"]["fallback"], doc.get_text())
            self.assertIn("fuentes oficiales", notice)
            # Other languages and the Vietnamese guide text are unaffected.
            for lang, content in (("fr", "en"), ("vi", "vi")):
                page = self.client.post("/boards/visas/language", follow_redirects=True,
                                        data={"lang": lang, "mode": "guide", "code": "SE"})
                doc = BeautifulSoup(page.get_data(as_text=True), "html.parser")
                self.assertEqual(doc.select("article")[0].find("p", lang=content).get_text(), first["text"][content])
                self.assertIsNone(doc.find("details"))
                self.assertEqual(labels[lang]["fallback"] in doc.get_text(), lang == "fr")

    def test_translation_file_matches_current_english(self):
        from routes import visa_directory
        ids = {c["id"]: c for g in GUIDES.values() for c in g["claims"]}
        for lang, entries in visa_directory.TRANSLATIONS.items():
            self.assertIn(lang, visa_directory.UI)
            self.assertNotIn(lang, ("en", "vi"))
            for claim_id, entry in entries.items():
                with self.subTest(lang=lang, claim=claim_id):
                    self.assertIn(claim_id, ids)
                    self.assertEqual(entry["en_sha256"], visa_directory.english_digest(ids[claim_id]["text"]["en"]),
                                     "English changed: re-translate and re-review this section")
                    self.assertTrue(entry["text"].strip())
                    self.assertRegex(entry.get("reviewed", ""), r"^\d{4}-\d{2}-\d{2}$")
        for lang, labels in visa_directory.UI.items():
            for key in ("partial", "reviewedTranslation", "showEnglish", "translatedAll"):
                self.assertTrue(labels[key].strip(), (lang, key))
            self.assertIn("{n}", labels["partial"])
            self.assertIn("{total}", labels["partial"])

    def test_status_wording_says_how_and_when_it_was_checked(self):
        # VISA-210: say exactly what was checked, by reading or automatically,
        # and when; never imply that a person or a lawyer checked the text.
        from bs4 import BeautifulSoup
        for lang, labels in UI.items():
            self.assertIn("{date}", labels["readSince"], lang)
            for key in ("verified", "readCount", "readSince", "reviewedTranslation", "translatedAll", "partial"):
                self.assertRegex(labels[key], r"AI|IA|KI", (lang, key))
            self.assertNotEqual(labels["manual"], labels["checking"])
        en = UI["en"]
        for key, value in en.items():
            self.assertNotIn("Reviewed translation", value)
            self.assertNotIn("verification required", value)
        with self.client.session_transaction() as session:
            session.clear()
        page = self.client.get("/boards/visas/SE")
        doc = BeautifulSoup(page.data, "html.parser", from_encoding="utf-8")
        oldest = min(t.get_text() for t in doc.select("article small time"))
        self.assertIn(en["readSince"].replace("{date}", oldest), doc.get_text())
        self.assertEqual(doc.select("article")[0]["id"], "se-work")
        for article in doc.select("article"):
            self.assertIn(en["verified"], article.get_text())

    def test_guides_serve_applicants_of_every_nationality(self):
        # VISA-20261223-200: guides are for applicants of every nationality.
        # Vietnamese is a display language, not the reader's assumed passport:
        # outside the Vietnam guide, a rule is stated for everyone (with the
        # official nationality checker) and Vietnam appears only as an example
        # or in a list. Contacts and checkers go to the authority's own pages,
        # not to its mission in Hanoi.
        single_nationality = re.compile(
            r"(^|[.;:] )(Ordinary )?Vietnam(ese)? |including Vietnamese citizens"
            r"|Vietnamese (citizens|applicants|passports?) (need|do not need|must|cannot)"
            r"|Vietnam is (not )?(on|listed|an approved|marked)|ordinary Vietnamese passport")
        single_nationality_vi = re.compile(
            r"(^|[.;:] )Công dân Việt Nam (cần|không cần)|kể cả công dân Việt Nam|trong đó có công dân Việt Nam"
            r"|hộ chiếu phổ thông Việt Nam|Người Việt Nam không")
        for code, guide in GUIDES.items():
            if code == "VN":
                continue
            for link in (guide.get("contact") or "", guide["checker"]):
                self.assertNotRegex(link.lower(), r"vietnam|hanoi|/vnm/|vn\.diplomatie", code)
            for claim in guide["claims"]:
                self.assertNotRegex(claim["text"]["en"], single_nationality, claim["id"])
                self.assertNotRegex(claim["text"]["vi"], single_nationality_vi, claim["id"])

    def test_dutch_job_loss_and_nz_recruitment_cost_boundaries(self):
        nl = {c["id"]: c for c in GUIDES["NL"]["claims"]}
        search = nl["nl-search"]
        for phrase in ("22 May 2026", "three months", "six months",
                       "labour exploitation", "permit's expiry", "EU Blue Card"):
            self.assertIn(phrase, search["text"]["en"])
        for phrase in ("22/05/2026", "ba tháng", "sáu tháng",
                       "bóc lột lao động", "hết hạn giấy phép", "Thẻ Xanh EU"):
            self.assertIn(phrase, search["text"]["vi"])
        self.assertTrue({"nl-skilled-v2", "nl-single-permit-v2", "nl-blue-card-v2"} <= set(search["sources"]))
        self.assertIn("accompanying document", nl["nl-work"]["text"]["en"])
        self.assertIn("giấy tờ kèm theo", nl["nl-work"]["text"]["vi"])
        nz = next(c for c in GUIDES["NZ"]["claims"] if c["id"] == "nz-work")
        self.assertIn("cannot charge workers for a job", nz["text"]["en"])
        self.assertIn("không được thu tiền", nz["text"]["vi"])
        self.assertIn("legitimate immigration application fees", nz["text"]["en"])
        self.assertIn("nz-aewv-v2", nz["sources"])

    def test_dutch_2027_required_amounts_in_both_languages(self):
        nl = display_order(GUIDES["NL"]["claims"])
        source = next(s for s in GUIDES["NL"]["sources"] if s["id"] == "nl-2027-amounts")
        self.assertEqual(source["url"], "https://ind.nl/en/news/fees-and-required-amounts-for-2027-known")
        self.assertEqual(source["monitoring"], "manual")
        for topic in ("work", "fees", "study"):
            self.assertIn("nl-2027-amounts", nl[topic]["sources"])
        for phrase in ("EUR 6,168", "EUR 4,523", "EUR 3,241", "EUR 4,935", "until 31 December 2026", "from 1 January 2027"):
            self.assertIn(phrase, nl["work"]["text"]["en"])
        for phrase in ("6.168 EUR", "4.523 EUR", "3.241 EUR", "4.935 EUR", "đến hết ngày 31/12/2026", "từ ngày 01/01/2027"):
            self.assertIn(phrase, nl["work"]["text"]["vi"])
        self.assertIn("3.6% from 1 January 2027", nl["fees"]["text"]["en"])
        self.assertIn("3,6% từ ngày 01/01/2027", nl["fees"]["text"]["vi"])
        self.assertIn("EUR 1,167.64", nl["study"]["text"]["en"])
        self.assertIn("1.167,64 EUR", nl["study"]["text"]["vi"])
        page = self.client.get("/boards/visas/NL")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"EUR 6,168", page.data)

    def test_reviewed_source_replacements_and_denials(self):
        data = self.client.get("/api/visa-directory").get_json()
        by_code = {d["code"]: d for d in data["destinations"]}
        jp = by_code["JP"]["sources"]
        self.assertEqual(sum(s.get("monitoring") == "manual" for s in jp), 8)
        self.assertNotIn("jp-graduate", {s["id"] for s in jp})
        self.assertIn("jp-student-work", {s["id"] for s in jp})
        for s in by_code["IE"]["sources"]:
            if s["id"].endswith("-body"):
                self.assertEqual(s["root_selector"], "body")
                self.assertGreaterEqual(len(s["required"]), 2)
        self.assertEqual(sum(s["id"].endswith("-body") for s in by_code["IE"]["sources"]), 4)
        nl = {s["id"]: s for s in by_code["NL"]["sources"]}
        for original in ("nl-entry-types", "nl-work-permits", "nl-transit",
                         "nl-consular-fees", "nl-visa-fees"):
            self.assertNotIn(original, nl)
            profile_id = "nl-transit-rule-body" if original == "nl-transit" else original + "-body"
            # VISA-20261223-190 re-baselined the consular fee profile after a review.
            profile = nl.get(profile_id) or nl[profile_id + "-v2"]
            self.assertEqual(profile["root_selector"], "body")
            self.assertTrue(profile["keep_forms"])
            self.assertGreaterEqual(len(profile["required"]), 2)
        self.assertNotIn("nl-transit-body", nl)
        self.assertEqual(len(nl), 16)
        no = by_code["NO"]["sources"]
        self.assertEqual(len(no), 18)
        self.assertEqual({s["id"] for s in no if s.get("monitoring") != "manual"}, {"no-schengen"})
        ca = {s["id"]: s for s in by_code["CA"]["sources"]}
        for source_id in ("ca-regulations", "ca-stay", "ca-business"):
            self.assertEqual(ca[source_id]["status"], "manual")
            self.assertIn("HTTP 403", ca[source_id]["monitoring_reason"])
        nz = {s["id"]: s for s in by_code["NZ"]["sources"]}
        self.assertNotEqual(nz["nz-aewv-english"].get("monitoring"), "manual")
        self.assertEqual(nz["nz-aewv-circular-2026-12"]["status"], "manual")
        fi = by_code["FI"]["sources"]
        self.assertEqual(len(fi), 15)
        self.assertEqual(sum(s.get("monitoring") == "manual" for s in fi), 13)
        self.assertEqual({s["id"] for s in fi if s.get("monitoring") != "manual"},
                         {"fi-schengen", "fi-fees-law"})
        vn = {s["id"]: s for s in by_code["VN"]["sources"]}
        for key in ("vn-exemption-44-canonical", "vn-exemption-229-canonical"):
            self.assertTrue(vn[key]["url"].startswith("https://baochinhphu.vn/"))
        self.assertNotIn("vn-exemption-44-government", vn)
        self.assertNotIn("vn-exemption-229-government", vn)
        self.assertNotIn("vn-exemptions-v2", vn)
        self.assertIn("vn-exemptions-v3", vn)
        self.assertEqual(vn["vn-exemption-325-signed"]["status"], "manual")
        self.assertNotEqual(vn["vn-exemption-325-government"].get("monitoring"), "manual")
        self.assertNotIn("vn-evisa-fees", vn)
        self.assertIn("vn-fees-28-government-table-v2", vn)
        for key in ("vn-fees-28-signed", "vn-digital-citizen-fees-117",
                    "vn-exemption-mofa-prague"):
            self.assertEqual(vn[key]["status"], "manual")
        self.assertNotEqual(vn["vn-exemptions-v3"].get("monitoring"), "manual")
        self.assertNotEqual(vn["vn-fees-28-government-table-v2"].get("monitoring"), "manual")
        claims = {claim["id"]: claim for claim in GUIDES["VN"]["claims"]}
        fees = claims["vn-fees"]
        self.assertEqual(fees["locators"]["vn-fees-28-signed"]["fragment"], "#page=8")
        self.assertIn("117/2026/TT-BTC", fees["text"]["en"])
        self.assertIn("người dưới 14 tuổi", fees["text"]["vi"])
        visit = claims["vn-visit"]
        self.assertIn("British National (Overseas)", visit["text"]["en"])
        self.assertIn("Phú Quốc", visit["text"]["vi"])
        self.assertIn("vn-exemption-mofa-prague", visit["sources"])
        de = by_code["DE"]["sources"]
        self.assertEqual(sum(s.get("monitoring") == "manual" for s in de), 5)
        self.assertTrue(all(s["status"] == "manual" for s in de if s.get("monitoring") == "manual"))

    def test_atom_probe_reports_exact_edition_without_caching(self):
        from utils.visa_release import release_edition
        guest = self.app.test_client()
        normal = guest.get("/visa-updates.atom")
        probe = guest.get("/visa-updates.atom?__visa_probe=fixture")
        self.assertEqual(normal.status_code, 200)
        self.assertEqual(probe.status_code, 200)
        self.assertEqual(normal.headers["X-Visa-Edition"], release_edition())
        self.assertEqual(probe.headers["X-Visa-Edition"], release_edition())
        self.assertTrue(normal.cache_control.public)
        self.assertEqual(normal.cache_control.max_age, 300)
        self.assertTrue(probe.cache_control.no_store)
        self.assertEqual(normal.data, probe.data)

    def test_atom_is_public_and_initially_empty(self):
        response = self.app.test_client().get("/visa-updates.atom?country=HK")
        self.assertEqual(response.status_code, 200)
        root = ET.fromstring(response.data)
        ns = {"a": "http://www.w3.org/2005/Atom"}
        self.assertEqual(root.findall("a:entry", ns), [])
        self.assertIn(b"disclaims liability", response.data)
        self.assertEqual(self.client.get("/boards/visas/updates?country=HK").status_code, 200)
