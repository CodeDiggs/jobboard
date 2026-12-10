from collections import Counter
import re
import sqlite3
import time
import unittest
from unittest.mock import MagicMock, patch

import requests
from bs4 import BeautifulSoup

from agreed_client import agreed_client
from app import create_app
from extensions import db
from models import Job, JobDeadline, JobOrigin, SolidOffer, SolidPlace, SourceRefresh
from utils import listing_translation as translation
from utils.solid_jobs import WORKPLACE_REVIEW
from utils.site_language import LANGUAGES, messages

CHINESE = {
    "Read the full description.": "请阅读完整的职位描述。",
    "Mechanik motorových vozidel a autobusů": "汽车和客车维修技师",
    "Juruteknik penyelenggaraan kilang": "工厂维修技术员",
    "Signed contract required": "须签订合同",
    "Technicien de maintenance": "维修技术员",
    "Inżynier": "工程师",
    "New title": "新职位名称",
    "German B2 required; CZK 40,000 monthly.": "须达到德语B2水平；月薪CZK 40,000。",
}


def translator_response(url, *, params, headers, json, **options):
    assert url == translation.TRANSLATE_URL and "from" not in params
    assert params["textType"] == "html" and "Ocp-Apim-Subscription-Key" in headers
    assert options["allow_redirects"] is False
    rows = []
    for item in json:
        parsed = BeautifulSoup(item["Text"], "html.parser")
        for br in parsed.find_all("br"):
            br.replace_with("\n")
        source = parsed.get_text()
        translated = CHINESE.get(source, source) if params["to"] == "zh-Hans" else source
        # Represent the provider's documented echo of protected HTML spans.
        rows.append({"detectedLanguage": {"score": 0.97},
                     "translations": [{"text": translation.protected_html(translated), "to": params["to"]}]})
    response = MagicMock()
    response.json.return_value = rows
    return response


class ReadingLanguageTests(unittest.TestCase):
    def test_relief_counselor_has_the_same_occupation_on_card_and_detail(self):
        title = "Kurator semestervikariat 2027, Umeå"
        with self.app.app_context():
            db.session.add(Job(id=81, title=title, country="Sweden", region="Västerbottens län",
                               description="Vi söker en socionom som arbetar med patienter.",
                               origin=JobOrigin(source="platsbanken", external_id="relief-fixture")))
            db.session.commit()
        with patch.object(translation, "translations_for", return_value={}), patch.object(translation, "local_translations", return_value={}):
            card = self.client.get("/api/jobs?country=SE&page=1&lang=vi").json["jobs"][0]
            detail = self.client.get("/api/jobs/81?lang=vi").json
        self.assertEqual(card["title"], title)
        self.assertNotIn("description", card)
        for item in (card, detail):
            self.assertEqual(item["translation"]["fields"]["title"],
                             "Nhân viên công tác xã hội y tế · Thay nhân viên nghỉ phép năm 2027 · Umeå")

    def setUp(self):
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
                               "TRANSLATOR_KEY": "fixture", "PUBLIC_PREVIEW": True})
        self.client = agreed_client(self.app)
        with self.app.app_context():
            db.session.add_all([
                Job(id=1, title="Mechanik motorových vozidel a autobusů", country="Czechia", region="Praha",
                    description="German B2 required; CZK 40,000 monthly.", apply_url="https://example.org/jobs/1"),
                Job(id=2, title="Juruteknik penyelenggaraan kilang", country="Malaysia", region="Kuala Lumpur"),
                Job(id=3, title="Signed contract required", country="Malaysia", region="Kuala Lumpur"),
            ])
            db.session.commit()

    def page(self, country, target="zh-Hans"):
        return self.client.get("/api/jobs", query_string={"country": country, "page": 1, "lang": target}).json["jobs"]

    def test_warm_cloud_cache_is_readable_when_provider_is_busy(self):
        with self.app.app_context(), patch.object(translation, "fetch_batch",
                return_value={"Cold original": "Bản dịch đã lưu"}) as fetch:
            self.assertEqual(translation.translations_for(["Cold original"], "vi"),
                             {"Cold original": "Bản dịch đã lưu"})
            cache = self.app.extensions["listing_translations"]["vi"]
            with patch.object(cache, "fetch_lock") as busy:
                busy.acquire.return_value = False
                self.assertEqual(translation.translations_for(["Cold original"], "vi"),
                                 {"Cold original": "Bản dịch đã lưu"})
                busy.acquire.assert_not_called()
                self.assertEqual(translation.translations_for(["Cold original", "New original"], "vi"),
                                 {"Cold original": "Bản dịch đã lưu"})
                busy.acquire.assert_called_once_with(timeout=7)
            self.assertEqual(fetch.call_count, 1)

    def test_cloud_batches_publish_progress_before_later_network_failure(self):
        texts = ["Original sentence " + chr(65 + i // 26) + chr(65 + i % 26) for i in range(101)]
        visible = []
        def fetch(batch, target):
            if len(batch) == 100:
                return {source: "Bản dịch " + source[-2:] for source in batch}
            # First batch is already available, despite this provider request
            # still holding the fetch lock.
            visible.append(translation.translations_for([texts[0]], target))
            raise requests.Timeout()
        with self.app.app_context(), patch.object(translation, "fetch_batch", side_effect=fetch) as mock:
            result = translation.translations_for(texts, "vi")
            self.assertEqual(len(result), 100)
            self.assertEqual(visible, [{texts[0]: result[texts[0]]}])
            self.assertEqual(translation.translations_for(texts, "vi"), result)
            self.assertEqual(mock.call_count, 2)

    def test_two_markets_mixed_languages_originals_cache_and_detail(self):
        with patch.object(translation.requests, "post", side_effect=translator_response) as post:
            czech, = self.page("CZ")
            self.assertEqual(czech["title"], "Mechanik motorových vozidel a autobusů")
            self.assertEqual(czech["translation"]["fields"], {"title": "汽车和客车维修技师"})
            self.assertEqual(czech["country_code"], "CZ")
            self.assertNotIn("description", czech)
            self.assertEqual({r["translation"]["fields"]["title"] for r in self.page("MY")},
                             {"工厂维修技术员", "须签订合同"})
            self.assertEqual(post.call_count, 2)
            self.page("CZ")
            self.assertEqual(post.call_count, 2)
            item = self.client.get("/api/jobs/1?lang=zh-Hans").json
            self.assertEqual(item["translation"]["fields"]["description"], CHINESE[item["description"]])
            self.assertEqual(item["apply_url"], "https://example.org/jobs/1")
            self.assertEqual(item["application_method"], "publisher")
            self.assertEqual(len(post.call_args.kwargs["json"]), 1)
            self.page("CZ", target="en")
            self.assertEqual(post.call_count, 4)
            with self.app.app_context():
                db.session.get(Job, 1).title = "New title"
                db.session.commit()
            self.assertEqual(self.page("CZ")[0]["translation"]["fields"]["title"], "新职位名称")
            with self.app.app_context():
                db.session.add(JobDeadline(job_id=1, expires_at=1))
                db.session.commit()
            self.assertEqual(self.page("CZ"), [])
            self.assertEqual(self.client.get("/api/jobs/1?lang=zh-Hans").status_code, 404)
            self.assertEqual(post.call_count, 5)

    def test_fallback_is_per_field_and_numbers_are_not_rewritten(self):
        def altered(*args, **kwargs):
            response = translator_response(*args, **kwargs)
            for row in response.json.return_value:
                row["translations"][0]["text"] = row["translations"][0]["text"].replace("40,000", "4,000")
            return response
        with patch.object(translation.requests, "post", side_effect=altered):
            item = self.client.get("/api/jobs/1?lang=zh-Hans").json
        result = item["translation"]
        self.assertFalse(result["complete"])
        self.assertEqual(result["fields"], {"title": "汽车和客车维修技师"})
        self.assertEqual(result["missing"], ["description"])
        self.assertIn("40,000", item["description"])

    def test_fallback_on_outage_and_unlocalized_exports(self):
        with patch.object(translation.requests, "post", side_effect=requests.Timeout) as post:
            original = self.page("CZ")[0]
            self.assertFalse(original["translation"]["complete"])
            self.assertEqual(original["translation"]["fields"], {})
            self.assertEqual(self.page("MY")[0]["translation"]["missing"], ["title"])
            for url in ("/api/jobs?country=CZ&lang=zh-Hans", "/api/jobs?country=CZ&page=1",
                        "/api/jobs/1", "/api/jobs/1?lang=invalid"):
                payload = self.client.get(url).json
                item = payload[0] if isinstance(payload, list) else payload.get("jobs", [payload])[0]
                self.assertNotIn("translation", item)
            self.assertEqual(post.call_count, 1)
        self.app.config["TRANSLATOR_KEY"] = ""
        with patch.object(translation.requests, "post") as post:
            self.assertFalse(self.page("CZ", "vi")[0]["translation"]["complete"])
            post.assert_not_called()

    def test_oversized_descriptions_and_incomplete_or_uncertain_replies(self):
        text = "Read the full description.\n" * 2200
        with self.app.app_context(), patch.object(translation.requests, "post", side_effect=translator_response) as post:
            result = translation.translate_listings([{"description": text}], "zh-Hans")[0]["translation"]
            self.assertTrue(result["complete"])
            self.assertEqual(result["fields"]["description"], "请阅读完整的职位描述。\n" * 2200)
            for call in post.call_args_list:
                self.assertLessEqual(sum(len(row["Text"]) for row in call.kwargs["json"]), translation.MAX_CHARS)
        bad = MagicMock()
        bad.json.return_value = [{"detectedLanguage": {"score": 0.15},
                                  "translations": [{"to": "de", "text": "<div>Ambiguous</div>"}]}]
        with patch.object(translation.requests, "post", return_value=bad):
            self.assertFalse(self.page("CZ", "de")[0]["translation"]["complete"])
            bad.json.return_value = []
            self.assertFalse(self.page("CZ", "fr")[0]["translation"]["complete"])

    def test_cloud_echo_requires_a_matching_source_language(self):
        batch = next(translation.batches(('Delivery Planner', 'Tagesplanung')))
        response = MagicMock()
        with self.app.app_context(), patch.object(translation.requests, 'post', return_value=response):
            for detection in (None, {'language': 'en', 'score': 0.95}):
                response.json.return_value = [
                    {'detectedLanguage': detection, 'translations': [{'to': 'de', 'text': '<div>Delivery Planner!</div>'}]},
                    {'detectedLanguage': {'language': 'de', 'score': 0.99},
                     'translations': [{'to': 'de', 'text': '<div>Tagesplanung!</div>'}]},
                ]
                self.assertEqual(translation.fetch_batch(batch, 'de'), {'Tagesplanung': 'Tagesplanung'})

    def test_polish_html_keeps_publisher_links_and_negotiates_script_and_saved_language(self):
        with self.app.app_context():
            now = int(time.time())
            offer = SolidOffer(key="k", title="Inżynier", company="Example", link="https://solid.jobs/o/example",
                               starts=now-60, ends=now+3600, checked=now, signature="x")
            offer.places.append(SolidPlace(city="Warszawa"))
            db.session.add_all([offer, SourceRefresh(source=WORKPLACE_REVIEW, started_ns=time.time_ns())])
            db.session.commit()
        with patch.object(translation.requests, "post", side_effect=translator_response):
            path = "/boards/poland/solid-jobs"
            html = BeautifulSoup(self.client.get(path, headers={"Accept-Language": "zh-TW"}).data, "html.parser")
            self.assertEqual(html.html["lang"], "zh-Hant")
            response = self.client.post(path + "/language", data={"lang": "zh-Hans", "page": 1})
            self.assertEqual(response.status_code, 303)
            page = BeautifulSoup(self.client.get(response.location, headers={"Accept-Language": "en"}).data, "html.parser")
            self.assertEqual(page.html["lang"], "zh-Hans")
            self.assertEqual(page.article.h2.a.get_text(), "工程师")
            self.assertEqual(page.article["data-original-title"], "Inżynier")
            self.assertEqual(page.article.h2.a["href"], "https://solid.jobs/o/example")
            self.assertEqual(self.page("PL"), [])
            self.assertEqual(self.client.post(path + "/language", data={"lang": "unknown"}).status_code, 400)

    def test_belgian_collection_localizes_on_website_and_keeps_export_canonical(self):
        conn = sqlite3.connect(":memory:")
        self.addCleanup(conn.close)
        conn.row_factory = sqlite3.Row
        conn.executescript("""
            CREATE TABLE publication (edition TEXT);
            INSERT INTO publication VALUES ('edition');
            CREATE TABLE ads (id INTEGER, title TEXT, company TEXT, starts TEXT, ends TEXT, regions TEXT);
            INSERT INTO ads VALUES (21, 'Technicien de maintenance','Entreprise', '2000-01-01', '2099-01-01', 'BE1');
        """)
        with patch("routes.forem_routes.open_collection", return_value=conn), patch.object(
                translation.requests, "post", side_effect=translator_response):
            url = "/api/collections/leforem"
            item = self.client.get(url + "?lang=zh-Hans").json["jobs"][0]
            self.assertEqual(item["translation"]["fields"]["title"], "维修技术员")
            details = self.client.get(url + "/21?lang=zh-Hans").json
            self.assertEqual(item["credit"], details["credit"])
            self.assertIn("by-sa", details["terms_url"])
            download = self.client.get(url + "/download?lang=zh-Hans").get_data(as_text=True)
            self.assertNotIn('"translation"', download)
            self.assertIn("Technicien de maintenance", download)

    def test_machine_salary_periods_survive_in_every_reading_language(self):
        samples = {
            "en": ("USD 30 per hour", "USD 30 per month"),
            "cs": ("USD 30 za hodinu", "USD 30 měsíčně"),
            "de": ("USD 30 pro Stunde", "USD 30 pro Monat"),
            "es": ("USD 30 por hora", "USD 30 al mes"),
            "fr": ("USD 30 par heure", "USD 30 par mois"),
            "ms": ("USD 30 sejam", "USD 30 sebulan"),
            "vi": ("USD 30 mỗi giờ", "USD 30 mỗi tháng"),
            "ja": ("時給 USD 30", "月給 USD 30"),
            "zh-Hans": ("USD 30 每小时", "USD 30 每月"),
            "zh-Hant": ("USD 30 時薪", "USD 30 月薪"),
        }
        self.assertEqual(samples.keys(), LANGUAGES.keys())
        for language, (hourly, monthly) in samples.items():
            with self.subTest(language=language):
                self.assertTrue(translation.pay_period_preserved("30 USD per hour", hourly))
                self.assertFalse(translation.pay_period_preserved("30 USD per hour", monthly))
                self.assertFalse(translation.pay_period_preserved("30 USD", hourly))
                self.assertFalse(translation.pay_period_preserved("30 USD per month", "30 USD"))
        self.assertTrue(translation.pay_period_preserved("30 EUR per school year", "30 EUR mỗi năm học"))
        self.assertTrue(translation.pay_period_preserved("30 EUR per school year", "30 EUR bagi setiap tahun persekolahan"))
        self.assertFalse(translation.pay_period_preserved("30 EUR per school year", "30 EUR mỗi năm"))
        self.assertTrue(translation.pay_period_preserved("30 PLN za godzinę", "30 PLN mỗi giờ"))
        self.assertTrue(translation.pay_period_preserved("30 SEK timlön", "30 SEK mỗi giờ"))

    def test_pay_period_aliases_and_single_period_clause_scope(self):
        examples = {
            "en": ("5000 EUR pr month", "5000 EUR annually"),
            "cs": ("5000 EUR měsíční maximum", "Roční mzda 5000 EUR"),
            "de": ("Festes Monatsgehalt: 5000 EUR", "Jahresgehalt 5000 EUR"),
            "es": ("Sueldo mensual 5000 EUR", "Sueldo anual 5000 EUR"),
            "fr": ("Rémunération mensuelle 5000 EUR", "Rémunération annuelle 5000 EUR"),
            "ms": ("Gaji bulanan 5000 EUR", "Gaji tahunan 5000 EUR"),
            "vi": ("Lương hằng tháng 5000 EUR", "Lương hằng năm 5000 EUR"),
            "ja": ("月額 5000 EUR", "年額 5000 EUR"),
            "zh-Hans": ("月薪 5000 EUR", "年薪 5000 EUR"),
            "zh-Hant": ("月薪 5000 EUR", "年薪 5000 EUR"),
        }
        self.assertEqual(examples.keys(), LANGUAGES.keys())
        for language, (monthly, annual) in examples.items():
            with self.subTest(language=language):
                self.assertEqual(translation.pay_periods(monthly), {"monthly"})
                self.assertEqual(translation.pay_periods(annual), {"yearly"})
                self.assertTrue(translation.pay_period_preserved("5000 EUR per month", monthly))
                self.assertTrue(translation.pay_period_preserved("5000 EUR per year", annual))
                self.assertFalse(translation.pay_period_preserved("5000 EUR", monthly))
                self.assertFalse(translation.pay_period_preserved("5000 EUR", annual))
                self.assertFalse(translation.pay_period_preserved("5000 EUR per hour", monthly))
                source = "200 EUR; 5000 EUR pr month"
                self.assertTrue(translation.pay_period_preserved(source, "200 EUR; " + monthly))
                self.assertFalse(translation.pay_period_preserved(source, monthly.replace("5000", "200") + "; 5000 EUR"))
                self.assertFalse(translation.pay_period_preserved(source, monthly.replace("5000", "200") + "; " + monthly))
        self.assertTrue(translation.pay_period_preserved("5000 EUR per school year", "5000 EUR hằng năm học"))
        self.assertFalse(translation.pay_period_preserved("5000 EUR per school year", "5000 EUR hằng năm"))
        self.assertTrue(translation.pay_period_preserved("5000 EUR monthly", "Lương hằng tháng 5000 EUR mỗi tháng"))
        self.assertTrue(translation.pay_period_preserved("200 EUR; 5000 EUR monthly",
                                                         "200 EUR; Lương hằng tháng 5000 EUR mỗi tháng"))
        self.assertFalse(translation.pay_period_preserved("200 EUR; 5000 EUR monthly",
                                                          "200 EUR và 5000 EUR mỗi tháng"))
        sources = {
            "5000 EUR plus bonus": ("5000 EUR cộng tiền thưởng", "5000 EUR hằng tháng cộng tiền thưởng"),
            "200 NOK; 40000 NOK pr month": ("200 NOK; 40000 NOK hằng tháng", "200 NOK hằng tháng; 40000 NOK"),
            "30 EUR; 5000 EUR per month": ("30 EUR; 5000 EUR hằng tháng", "30 EUR hằng tháng; 5000 EUR hằng tháng"),
        }
        with self.app.app_context(), patch.object(translation, "local_translations", return_value={}):
            for summary in (True, False):
                for correct in (False, True):
                    outputs = {source: values[0 if correct else 1] for source, values in sources.items()}
                    with patch.object(translation, "translations_for", return_value=outputs):
                        rows = translation.translate_listings([{"salary_text": s} for s in sources], "vi", summary=summary)
                        for row in rows:
                            if correct:
                                self.assertTrue(row["translation"]["complete"], row)
                                self.assertEqual(row["translation"]["fields"]["salary_text"], outputs[row["salary_text"]])
                            else:
                                self.assertEqual(row["translation"]["missing"], ["salary_text"])
                                self.assertNotIn("salary_text", row["translation"]["fields"])

    def test_multiple_pay_intervals_keep_order_and_amount_clause(self):
        source = "30 USD per hour; 5000 USD per month"
        examples = {
            "en": ("30 USD hourly; 5000 USD monthly", "30 USD monthly; 5000 USD hourly"),
            "cs": ("30 USD za hodinu; 5000 USD měsíčně", "30 USD měsíčně; 5000 USD za hodinu"),
            "de": ("30 USD pro Stunde; 5000 USD pro Monat", "30 USD pro Monat; 5000 USD pro Stunde"),
            "es": ("30 USD por hora; 5000 USD al mes", "30 USD al mes; 5000 USD por hora"),
            "fr": ("30 USD par heure; 5000 USD par mois", "30 USD par mois; 5000 USD par heure"),
            "ms": ("30 USD sejam; 5000 USD sebulan", "30 USD sebulan; 5000 USD sejam"),
            "vi": ("30 USD mỗi giờ; 5000 USD mỗi tháng", "30 USD mỗi tháng; 5000 USD mỗi giờ"),
            "ja": ("時給 30 USD；月給 5000 USD", "月給 30 USD；時給 5000 USD"),
            "zh-Hans": ("每小时 30 USD；每月 5000 USD", "每月 30 USD；每小时 5000 USD"),
            "zh-Hant": ("時薪 30 USD；月薪 5000 USD", "月薪 30 USD；時薪 5000 USD"),
        }
        self.assertEqual(examples.keys(), LANGUAGES.keys())
        for target, (correct, swapped) in examples.items():
            with self.subTest(target=target):
                self.assertTrue(translation.pay_period_preserved(source, correct))
                self.assertFalse(translation.pay_period_preserved(source, swapped))
        self.assertFalse(translation.pay_period_preserved(source, "30 USD; mỗi giờ và mỗi tháng 5000 USD"))
        self.assertTrue(translation.pay_period_preserved("30 USD per hour", "時給 30 USD"))
        sources = {
            source: examples["vi"],
            "40 EUR par heure; 4000 EUR par mois": (
                "40 EUR mỗi giờ; 4000 EUR mỗi tháng", "40 EUR mỗi tháng; 4000 EUR mỗi giờ"),
        }
        with self.app.app_context(), patch.object(translation, "local_translations", return_value={}):
            for summary in (True, False):
                with patch.object(translation, "translations_for", return_value={
                        original: wrong for original, (_, wrong) in sources.items()}):
                    rows = translation.translate_listings([{"salary_text": original} for original in sources],
                                                          "vi", summary=summary)
                    for row in rows:
                        self.assertEqual(row["translation"]["missing"], ["salary_text"])
                        self.assertNotIn("salary_text", row["translation"]["fields"])
                with patch.object(translation, "translations_for", return_value={
                        original: right for original, (right, _) in sources.items()}):
                    rows = translation.translate_listings([{"salary_text": original} for original in sources],
                                                          "vi", summary=summary)
                    for row in rows:
                        self.assertTrue(row["translation"]["complete"])
                        self.assertEqual(row["translation"]["fields"]["salary_text"], sources[row["salary_text"]][0])

    def test_incorrect_machine_pay_period_is_not_displayed_in_summary_or_detail(self):
        # Unstructured employer salary fields go through machine translation, not the exact feed templates.
        sources = {"30 USD per hour plus bonus": "30 USD mỗi tháng cộng tiền thưởng",
                   "40 EUR par mois avec prime": "40 EUR mỗi giờ cộng tiền thưởng"}
        corrected = {"30 USD per hour plus bonus": "30 USD mỗi giờ cộng tiền thưởng",
                     "40 EUR par mois avec prime": "40 EUR mỗi tháng cộng tiền thưởng"}
        with self.app.app_context(), patch.object(translation, "local_translations", return_value={}):
            for summary in (True, False):
                with patch.object(translation, "translations_for", return_value=sources):
                    rows = translation.translate_listings([{"salary_text": text} for text in sources], "vi", summary=summary)
                    for row in rows:
                        self.assertEqual(row["translation"]["missing"], ["salary_text"])
                        self.assertNotIn("salary_text", row["translation"]["fields"])
                        self.assertIn(row["salary_text"], sources)
                with patch.object(translation, "translations_for", return_value=corrected):
                    rows = translation.translate_listings([{"salary_text": text} for text in sources], "vi", summary=summary)
                    for row in rows:
                        self.assertTrue(row["translation"]["complete"])
                        self.assertEqual(row["translation"]["fields"]["salary_text"], corrected[row["salary_text"]])

    def test_user_facing_billing_and_service_errors_are_localized(self):
        import ast
        from pathlib import Path
        module = Path(__file__).resolve().parents[1] / "utils" / "employer_billing.py"
        expected = {"Account features are closed during the public preview.",
                    "Storage is temporarily busy or unavailable. Please retry.",
                    "The service could not complete this request."}
        for node in ast.walk(ast.parse(module.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "abort":
                if len(node.args) > 1 and isinstance(node.args[1], ast.Constant) and isinstance(node.args[1].value, str):
                    expected.add(node.args[1].value)
        for language in LANGUAGES.keys() - {"en"}:
            for message in expected:
                with self.subTest(language=language, message=message):
                    self.assertIn(message, messages(language))
                    self.assertNotEqual(message, messages(language)[message])

    def test_complete_catalogs_and_named_placeholders(self):
        reference = messages("cs")
        for language in LANGUAGES.keys() - {"en"}:
            catalog = messages(language)
            self.assertEqual(catalog.keys(), reference.keys(), language)
            for key, value in catalog.items():
                self.assertTrue(value.strip(), (language, key))
                self.assertEqual(Counter(re.findall(r"{\w+}", key)), Counter(re.findall(r"{\w+}", value)), (language, key))
        self.assertNotEqual(messages("zh-Hans")["Reading language"], messages("zh-Hant")["Reading language"])
