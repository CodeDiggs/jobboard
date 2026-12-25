import json
import unittest
from collections import Counter
from html.parser import HTMLParser

from bs4 import BeautifulSoup
from markupsafe import escape

from agreed_client import agreed_client
from app import create_app
from extensions import db
from models import VisitorAgreement
from routes.faq import DATA
from routes.visa_directory import UI as VISA_UI
from routes.visitor_terms import RECEIPT, TEXT as TERMS
from utils.site_language import CATALOGS, COOKIE, LANGUAGES, messages


class FAQParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = set()
        self.ids = []
        self.questions = 0
        self.scripts = 0
        self.inline_handlers = []
        self.forms = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script":
            self.scripts += 1
        self.inline_handlers.extend(key for key in attrs if key.startswith("on"))
        if tag == "form":
            self.forms.append((attrs.get("method"), attrs.get("action")))
        if tag == "a" and "href" in attrs:
            self.links.add(attrs["href"])
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag == "details" and attrs.get("class") == "faq-question":
            self.questions += 1


class FAQTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
        self.client = self.app.test_client()

    def test_public_read_only_and_agreement_unchanged(self):
        page = self.client.get("/faq?lang=en")
        self.assertEqual(page.status_code, 200)
        self.assertEqual(page.headers["Content-Language"], "en")
        self.assertNotIn("Set-Cookie", page.headers)
        self.assertTrue(page.cache_control.no_store)
        self.assertIn("default-src 'none'", page.headers["Content-Security-Policy"])
        parsed = FAQParser()
        parsed.feed(page.get_data(as_text=True))
        self.assertEqual(parsed.questions, sum(len(s["items"]) for s in DATA["sections"]))
        self.assertEqual(len(parsed.ids), len(set(parsed.ids)))
        self.assertEqual(parsed.scripts, 0)
        self.assertEqual(parsed.inline_handlers, [])
        self.assertEqual(parsed.forms, [("post", "/faq/language"), ("post", "/faq/search")])
        self.assertNotIn("data-appearance-choice", page.get_data(as_text=True))
        self.assertNotIn("script-src", page.headers["Content-Security-Policy"])
        self.assertNotIn("connect-src", page.headers["Content-Security-Policy"])
        self.assertTrue({"/", "/boards/visas", "/boards/visas/updates", "/?view=account",
                         "/?view=employer", "/terms", "mailto:support@ijoboard.com"}.issubset(parsed.links))
        with self.client.get("/theme/faq.css") as css:
            self.assertEqual(css.status_code, 200)
        # Guests browse without the visitor agreement; reading the FAQ still records nothing.
        self.assertEqual(self.client.get("/boards/visas").status_code, 200)
        self.assertEqual(self.client.get("/api/jobs").status_code, 200)
        self.assertFalse(self.client.get("/agreement/status").json["accepted"])
        with self.app.app_context():
            self.assertEqual(db.session.query(VisitorAgreement).count(), 0)

    def test_language_coverage_and_explicit_fallback(self):
        self.assertEqual(set(DATA["ui"]) | set(DATA["fallbacks"]), set(LANGUAGES))
        self.assertEqual(set(DATA["ui"]), set(LANGUAGES))
        self.assertEqual(DATA["fallbacks"], {})
        self.assertEqual(len(DATA["sections"]), 7)
        self.assertEqual(sum(len(s["items"]) for s in DATA["sections"]), 59)
        for ui in DATA["ui"].values():
            self.assertEqual(set(ui), set(DATA["ui"]["en"]))
            self.assertTrue(all(text.strip() for key, text in ui.items() if key != "fallback"))
        for section in DATA["sections"]:
            self.assertEqual(set(section["title"]), set(DATA["ui"]))
            self.assertTrue(all(title.strip() for title in section["title"].values()))
            for item in section["items"]:
                for field in ("q", "a"):
                    versions = item[field]
                    self.assertEqual(set(versions), set(LANGUAGES))
                    for language, value in versions.items():
                        with self.subTest(item=item["id"], field=field, language=language):
                            self.assertTrue(value.strip())
                            if language != "en":
                                self.assertNotEqual(value.strip(), versions["en"].strip())
        for language in LANGUAGES:
            with self.subTest(language=language):
                page = self.client.get("/faq", query_string={"lang": language})
                self.assertEqual(page.status_code, 200)
                self.assertEqual(page.headers["Content-Language"], language)
                self.assertIn(f'<html lang="{language}">'.encode(), page.data)
                if language in DATA["fallbacks"]:
                    self.assertIn(DATA["fallbacks"][language][1].encode(), page.data)
                    self.assertIn(b'<div lang="en">', page.data)
                else:
                    self.assertIn(f'<div lang="{language}">'.encode(), page.data)
                    self.assertNotIn(b'class="faq-fallback"', page.data)
                content = language if language in DATA["ui"] else "en"
                html = page.get_data(as_text=True)
                for section in DATA["sections"]:
                    self.assertIn(str(escape(section["title"][content])), html)
                    for item in section["items"]:
                        self.assertIn(str(escape(item["q"][content])), html)
                        self.assertIn(str(escape(item["a"][content])), html)
        self.assertEqual(self.client.get("/faq?lang=unknown").status_code, 400)

    def test_search_answer_quotes_the_search_labels(self):
        # Ships with job title search (#390): the answer names its search box and place lists as the page shows them.
        answer = next(item for section in DATA["sections"] for item in section["items"] if item["id"] == "search")
        for language in LANGUAGES:
            catalog = messages(language)
            for key in ("Search jobs by title or employer", "Narrow by country", "Narrow by region"):
                with self.subTest(language=language, label=key):
                    self.assertIn(key if language == "en" else catalog[key], answer["a"][language])
        self.assertNotIn("keyword yet", answer["a"]["en"])

    def test_navigation_and_shared_language_controls(self):
        labels = json.loads((CATALOGS / "faq_labels.json").read_text(encoding="utf-8"))
        self.assertEqual(set(labels), set(LANGUAGES))
        for language in LANGUAGES:
            with self.subTest(language=language):
                ui = DATA["ui"][language]
                self.assertEqual(labels[language], ui["title"])
                html = self.client.get("/faq", query_string={"lang": language},
                                       headers={"Accept-Language": "en"}).get_data(as_text=True)
                # Look up localized entries directly so a missing key cannot
                # pass by silently using the English source string.
                for key in ("International Job Board", "Reading language",
                            "Automatic ({name})", "Change language"):
                    value = key if language == "en" else messages(language)[key]
                    self.assertTrue(value.strip())
                    if key == "Automatic ({name})":
                        self.assertIn("{name}", value)
                        value = value.format(name=LANGUAGES["en"])
                    self.assertIn(str(escape(value)), html)

    def test_every_shared_link_matches_its_destination(self):
        for lang in LANGUAGES:
            with self.subTest(language=lang):
                page = self.client.get("/faq", query_string={"lang": lang})
                document = BeautifulSoup(page.data, "html.parser", from_encoding="utf-8")
                catalog = messages(lang)

                def label(key):
                    return key if lang == "en" else catalog[key]

                # These short titles follow the linked document's wording.
                terms = {"cs": "Podmínky užívání", "ms": "Terma Penggunaan", "ja": "利用規約"}
                if lang in terms:
                    self.assertTrue(TERMS[lang]["title"].casefold().startswith(terms[lang].casefold()))
                expected = {
                    "/boards/visas": (VISA_UI[lang]["directory"], 15),
                    "/boards/visas/updates": (VISA_UI[lang]["updates"], 2),
                    "/?view=account": (label("My account"), 10),
                    "/?view=employer": (label("For employers"), 7),
                    "/terms": (terms.get(lang, label("Usage terms")), 2),
                    "/privacy": (label("Privacy notice"), 1),
                }
                for href, (text, count) in expected.items():
                    with self.subTest(href=href):
                        links = document.find_all("a", href=href)
                        self.assertEqual([link.get_text(strip=True) for link in links], [text] * count)

    def test_complete_link_inventory_and_keyboard_targets(self):
        for language in LANGUAGES:
            with self.subTest(language=language):
                page = self.client.get("/faq", query_string={"lang": language})
                doc = BeautifulSoup(page.get_data(as_text=True), "html.parser")
                ids = [node["id"] for node in doc.select("[id]")]
                self.assertEqual(len(ids), len(set(ids)))
                self.assertEqual(doc.select_one('link[rel="canonical"]')["href"], "https://ijoboard.com/faq")
                self.assertEqual([css["href"] for css in doc.select('link[rel="stylesheet"]')],
                                 ["/theme/palette.css", "/theme/publisher.css", "/theme/faq.css"])
                expected = Counter({"/": 9, "/boards/visas": 15, "/boards/visas/updates": 2,
                                    "/?view=account": 10, "/?view=employer": 7, "/terms": 2, "/privacy": 1,
                                    "mailto:support@ijoboard.com": 9})
                for section in DATA["sections"]:
                    category = doc.find(id=section["id"])
                    topic = doc.select_one(f'.faq-topics a#topic-{section["id"]}')
                    self.assertIsNotNone(topic)
                    heading = category.find("summary", recursive=False)
                    # Target the start of the category body, not a question or the summary.
                    start = heading.find_next_sibling()
                    self.assertEqual(start.name, "span")
                    self.assertEqual(start.get("id"), section["id"] + "-start")
                    self.assertEqual(topic["href"], "#" + start["id"])
                    self.assertEqual(topic.get_text(strip=True), heading.get_text(strip=True))
                    back = category.select_one(".faq-back")
                    self.assertEqual(back["href"], "#" + topic["id"])
                    self.assertEqual(back.get_text(strip=True).lstrip("↑"), DATA["ui"][language]["contents"])
                    expected.update([topic["href"], back["href"]])
                self.assertEqual(Counter(a["href"] for a in doc.select("a")), expected)

    def test_access_answers_quote_the_login_prompt(self):
        # Ships with signed-out previews (#395): browsing stays open, reading the full job needs a free account.
        items = {item["id"]: item for section in DATA["sections"] for item in section["items"]}
        quoted = {"account": ("Create a free account", "Already have an account? Log in", "See this job on the publisher’s site"),
                  "opening": ("See this job on the publisher’s site",)}
        for language in LANGUAGES:
            catalog = messages(language)
            for answer, keys in quoted.items():
                for key in keys:
                    with self.subTest(language=language, answer=answer, label=key):
                        self.assertIn(key if language == "en" else catalog[key], items[answer]["a"][language])
        self.assertNotIn("browse every job", items["opening"]["a"]["en"])
        self.assertIn("without registering", items["account"]["a"]["en"])  # Cards stay open to everyone.

    def test_language_preview_keeps_saved_choice_and_agreement(self):
        for saved in LANGUAGES:
            with self.subTest(saved=saved):
                preview = "zh-Hant" if saved == "zh-Hans" else "zh-Hans"
                result = self.client.post("/faq/language", data={"lang": saved})
                self.assertEqual(result.status_code, 303)
                self.assertEqual(result.location, "/faq")
                page = self.client.get("/faq", query_string={"lang": preview})
                self.assertEqual(page.headers["Content-Language"], preview)
                self.assertNotIn("Set-Cookie", page.headers)
                self.assertIn(str(escape(DATA["ui"][preview]["title"])), page.get_data(as_text=True))
                self.assertEqual(self.client.post("/faq/language", data={"lang": "unknown"}).status_code, 400)
                self.assertEqual(self.client.get_cookie(COOKIE).value, saved)
                self.assertEqual(self.client.get("/faq").headers["Content-Language"], saved)
                self.assertEqual(self.client.get("/terms").headers["Content-Language"], saved)
                self.assertFalse(self.client.get("/agreement/status").json["accepted"])
        with self.app.app_context():
            self.assertEqual(db.session.query(VisitorAgreement).count(), 0)

    def test_language_choice_and_reset(self):
        self.assertEqual(self.client.post("/faq/language", data={"lang": "vi"}).status_code, 303)
        self.assertEqual(self.client.get_cookie(COOKIE).value, "vi")
        self.assertIn("Câu hỏi thường gặp".encode(), self.client.get("/faq").data)
        self.assertEqual(self.client.post("/faq/language", data={"lang": "unknown"}).status_code, 400)
        self.assertEqual(self.client.post("/faq/language", data={"lang": "auto"}).status_code, 303)
        self.assertIsNone(self.client.get_cookie(COOKIE))
        self.assertEqual(self.client.get("/faq", headers={"Accept-Language": "de"}).headers["Content-Language"], "de")

    def test_public_content_and_language_form_preserve_agreement(self):
        def agreement_record():
            with self.app.app_context():
                row = db.session.query(VisitorAgreement).one()
                return row.id, row.edition, row.language, row.accepted_at

        accepted = agreed_client(self.app)
        receipt = accepted.get_cookie(RECEIPT)
        self.assertIsNotNone(receipt)
        original = agreement_record()
        for choice in (*LANGUAGES, "auto"):
            with self.subTest(choice=choice):
                pages = []
                for client in (self.client, accepted):
                    result = client.post("/faq/language", data={"lang": choice})
                    self.assertEqual(result.status_code, 303)
                    self.assertEqual(result.location, "/faq")
                    changed = [header.split("=", 1)[0] for header in result.headers.getlist("Set-Cookie")]
                    self.assertEqual(changed, [COOKIE])
                    page = client.get("/faq", headers={"Accept-Language": "vi"})
                    self.assertEqual(page.status_code, 200)
                    self.assertEqual(page.headers["Content-Language"], "vi" if choice == "auto" else choice)
                    self.assertNotIn("Set-Cookie", page.headers)
                    pages.append(page.data)
                self.assertEqual(pages[0], pages[1])
                self.assertIsNone(self.client.get_cookie(RECEIPT))
                self.assertEqual(accepted.get_cookie(RECEIPT), receipt)
                self.assertEqual(agreement_record(), original)

class FAQSearchTests(unittest.TestCase):
    """Search finds answers in every language, shows nothing it should not, and stores nothing."""

    def setUp(self):
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
        self.client = self.app.test_client()

    def found(self, query, language):
        page = self.client.post("/faq/search", data={"q": query, "lang": language})
        self.assertEqual(page.status_code, 200)
        self.assertNotIn("Set-Cookie", page.headers)
        self.assertTrue(page.cache_control.no_store)
        soup = BeautifulSoup(page.get_data(as_text=True), "html.parser")
        return [s.get_text(strip=True) for s in soup.select(".faq-result summary")], soup

    def test_real_questions_and_misspellings_find_the_answer(self):
        items = {i["id"]: i for s in DATA["sections"] for i in s["items"]}
        cases = {
            "en": [("forgot pasword", "password"), ("upload cv", "resume"), ("how much does it cost to post a job", "listing-cost")],
            "vi": [("quen mat khau", "password"), ("bảo lãnh visa", "sponsorship"), ("hoàn tiền", "listing-change")],
            "es": [("olvide mi contraseña", "password"), ("es gratis", "free")],
            "fr": [("mot de passe oublie", "password"), ("arnaque", "scam-response")],
            "de": [("passwort vergessen", "password"), ("familie mitnehmen", "family")],
            "cs": [("zapomenute heslo", "password"), ("smazat ucet", "delete")],
            "ms": [("lupa kata laluan", "password"), ("muat naik resume", "resume")],
            "ja": [("パスワードを忘れた", "password"), ("返金", "listing-change")],
            "zh-Hans": [("忘记密码", "password"), ("上传简历", "resume")],
            "zh-Hant": [("忘記密碼", "password"), ("上傳履歷", "resume")],
        }
        self.assertEqual(set(cases), set(LANGUAGES))
        for language, pairs in cases.items():
            for query, expected in pairs:
                with self.subTest(language=language, query=query):
                    titles, _ = self.found(query, language)
                    self.assertIn(items[expected]["q"][language], titles[:3])

    def test_no_match_offers_topics_and_support(self):
        titles, soup = self.found("zzqx", "en")
        self.assertEqual(titles, [])
        self.assertIn("No answers matched", soup.select_one("#faq-results-title").get_text())
        self.assertTrue(soup.select_one('.faq-results a[href="mailto:support@ijoboard.com"]'))
        self.assertEqual(len(soup.select(".faq-topics a")), len(DATA["sections"]))

    def test_results_page_names_itself_and_offers_the_full_guide(self):
        # A screen reader announces the title first, so it must say this is a results page.
        # Every language's "show all" link must carry its own text (ui.clear once rendered dict.clear).
        for language in LANGUAGES:
            ui = DATA["ui"][language]
            for query in ("password", "zzqx"):
                with self.subTest(language=language, query=query):
                    _, soup = self.found(query, language)
                    heading = soup.select_one("#faq-results-title").get_text()
                    self.assertTrue(soup.title.get_text().startswith(heading + " · "))
                    self.assertIn(heading, (ui["results"].replace("{query}", query), ui["no_results"].replace("{query}", query)))
                    links = [a.get_text() for a in soup.select(".faq-results a")]
                    self.assertEqual(links[-1], ui["clear"])
        _, soup = self.found("password", "en")
        self.assertNotIn("·", soup.select_one("main h1").get_text())

    def test_query_is_escaped_trimmed_and_not_in_the_url(self):
        attack = '<script>alert(1)</script>"' + "x" * 300
        page = self.client.post("/faq/search", data={"q": attack, "lang": "en"})
        html = page.get_data(as_text=True)
        self.assertNotIn("<script>alert(1)</script>", html)
        self.assertIn("&lt;script&gt;", html)
        soup = BeautifulSoup(html, "html.parser")
        self.assertLessEqual(len(soup.select_one("#faq-q")["value"]), 100)
        self.assertEqual(self.client.get("/faq/search").status_code, 405)
        empty = self.client.post("/faq/search", data={"q": "   ", "lang": "vi"})
        self.assertEqual(empty.status_code, 303)
        self.assertTrue(empty.headers["Location"].endswith("/faq?lang=vi"))
        self.assertEqual(self.client.post("/faq/search", data={"q": "visa", "lang": "xx"}).status_code, 400)
        with self.app.app_context():
            self.assertEqual(db.session.query(VisitorAgreement).count(), 0)


if __name__ == "__main__":
    unittest.main()
