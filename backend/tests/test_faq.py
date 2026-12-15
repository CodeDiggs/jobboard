import unittest
from html.parser import HTMLParser

from app import create_app
from extensions import db
from models import VisitorAgreement
from routes.faq import DATA
from utils.site_language import LANGUAGES, COOKIE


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
        self.assertEqual(parsed.forms, [("post", "/faq/language")])
        self.assertNotIn("data-appearance-choice", page.get_data(as_text=True))
        self.assertNotIn("script-src", page.headers["Content-Security-Policy"])
        self.assertNotIn("connect-src", page.headers["Content-Security-Policy"])
        self.assertTrue({"/", "/boards/visas", "/boards/visas/updates", "/?view=account",
                         "/?view=employer", "/terms", "mailto:support@ijoboard.com"}.issubset(parsed.links))
        with self.client.get("/theme/faq.css") as css:
            self.assertEqual(css.status_code, 200)
        self.assertEqual(self.client.get("/boards/visas").status_code, 303)
        self.assertEqual(self.client.get("/api/jobs").status_code, 428)
        self.assertFalse(self.client.get("/agreement/status").json["accepted"])
        with self.app.app_context():
            self.assertEqual(db.session.query(VisitorAgreement).count(), 0)

    def test_language_coverage_and_explicit_fallback(self):
        self.assertEqual(set(DATA["ui"]) | set(DATA["fallbacks"]), set(LANGUAGES))
        self.assertEqual(set(DATA["ui"]), set(LANGUAGES))
        self.assertEqual(DATA["fallbacks"], {})
        self.assertEqual(len(DATA["sections"]), 6)
        self.assertEqual(sum(len(s["items"]) for s in DATA["sections"]), 42)
        for ui in DATA["ui"].values():
            self.assertEqual(set(ui), set(DATA["ui"]["en"]))
            self.assertTrue(all(text.strip() for key, text in ui.items() if key != "fallback"))
        for section in DATA["sections"]:
            self.assertEqual(set(section["title"]), set(DATA["ui"]))
            for item in section["items"]:
                self.assertEqual(set(item["q"]), set(DATA["ui"]))
                self.assertEqual(set(item["a"]), set(DATA["ui"]))
                self.assertTrue(all(item["q"].values()) and all(item["a"].values()))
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
                from markupsafe import escape
                for section in DATA["sections"]:
                    self.assertIn(str(escape(section["title"][content])), html)
                    for item in section["items"]:
                        self.assertIn(str(escape(item["q"][content])), html)
                        self.assertIn(str(escape(item["a"][content])), html)
        self.assertEqual(self.client.get("/faq?lang=unknown").status_code, 400)

    def test_language_choice_and_reset(self):
        self.assertEqual(self.client.post("/faq/language", data={"lang": "vi"}).status_code, 303)
        self.assertEqual(self.client.get_cookie(COOKIE).value, "vi")
        self.assertIn("Câu hỏi thường gặp".encode(), self.client.get("/faq").data)
        self.assertEqual(self.client.post("/faq/language", data={"lang": "unknown"}).status_code, 400)
        self.assertEqual(self.client.post("/faq/language", data={"lang": "auto"}).status_code, 303)
        self.assertIsNone(self.client.get_cookie(COOKIE))
        self.assertEqual(self.client.get("/faq", headers={"Accept-Language": "de"}).headers["Content-Language"], "de")


if __name__ == "__main__":
    unittest.main()
