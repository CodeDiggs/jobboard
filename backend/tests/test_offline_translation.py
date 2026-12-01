import gzip
import hashlib
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

from flask import Flask

from utils import listing_translation, offline_translation, translation_models
from utils.site_language import LANGUAGES
from utils.translation_text import ListingField, fixed_translation, listing_field, occupation_terms, title_parts


class OfflineListingTests(unittest.TestCase):
    def setUp(self):
        app = Flask(__name__)
        app.config.update(LOCAL_TRANSLATION_ENABLED=True)
        context = app.app_context()
        context.push()
        self.addCleanup(context.pop)

    def test_glossary_and_publisher_templates_cover_every_reading_language(self):
        for terms, _ in occupation_terms().values():
            self.assertEqual(set(terms), set(LANGUAGES))
        with patch.object(listing_translation, 'run_local_fields') as worker:
            items = listing_translation.translate_listings([
                {'title': 'Vacancy Notice: Driver', 'salary_text': 'CZK 40,000 – 55,000 monthly',
                 'description': 'Search the Czech Labour Office for vacancy 17422140707.'},
                {'title': 'Jurutera penyelenggaraan', 'country': 'Germany'},
            ], 'zh-Hans')
            self.assertEqual(items[0]['translation']['fields'], {'title': '招聘启事：司机',
                'salary_text': '每月 CZK 40,000 – 55,000', 'description': '请在捷克劳动局网站上搜索职位编号 17422140707。'})
            self.assertEqual(items[1]['translation']['fields']['title'], '维修工程师')
            self.assertEqual(items[0]['title'], 'Vacancy Notice: Driver')
            worker.assert_not_called()
        self.assertIsNone(fixed_translation(ListingField('title', 'Truck driver with an ADR certificate', ''), 'de'))
        self.assertIsNone(fixed_translation(ListingField('title', 'Vacancy notice: Conductor', ''), 'zh-Hans'))
        self.assertEqual(fixed_translation(ListingField('title', 'LÉKAŘ/KA INTERNÍHO ODDĚLENÍ  (ZamK)', 'cs'),
                                           'zh-Hans'), '内科医生  (ZamK)')

    def test_curacao_publisher_titles_keep_the_workplace_and_distinct_technical_roles(self):
        roles = ("Adviseur elektrotechniek Instandhouding", "Adviseur bouwkunde Projecten",
                 "Adviseur bouwkunde Instandhouding")
        originals = [role + " Curaçao" for role in roles]
        for language in LANGUAGES:
            rows = [{"source": "werkencw", "title": title, "country": "Curaçao"} for title in originals]
            with self.subTest(language=language), patch.object(listing_translation, "run_local_fields") as worker:
                result = listing_translation.translate_listings(rows, language, summary=True)
                worker.assert_not_called()
                self.assertEqual([row["title"] for row in result], originals)
                self.assertTrue(all(row["translation"]["complete"] for row in result))
                titles = [row["translation"]["fields"]["title"] for row in result]
                self.assertEqual(len(set(titles)), len(roles))
                if language == "zh-Hans":
                    self.assertEqual(titles, ["电气维护技术顾问 · 库拉索", "建筑项目技术顾问 · 库拉索", "建筑维护技术顾问 · 库拉索"])
        self.assertEqual(listing_field({"source": "local", "country": "Curaçao", "title": "Manager"}, "title").language, "")
        self.assertEqual(listing_field({"source": "werkencw", "description": "Example"}, "description").language, "")
        self.assertEqual(title_parts(ListingField("title", "Adviseur waterbeheer Curacao", "nl"), "en"),
                         ("Adviseur waterbeheer", " · Curaçao"))

    def test_native_batch_uses_publisher_language_per_field_and_caches_by_text(self):
        def run(fields, target):
            self.assertEqual(target, 'zh-Hans')
            return {field: '译文' for field in fields if field.language == 'cs'}
        with patch.object(listing_translation, 'run_local_fields', side_effect=run) as native, \
                patch.object(listing_translation, 'memory_available', return_value=True):
            first = {'source': 'uradprace', 'title': 'Nová profese', 'country': 'Czechia'}
            second = {'source': 'other', 'title': 'Nová profese', 'country': 'Czechia'}
            listing_translation.translate_listings([first, second], 'zh-Hans')
            self.assertTrue(first['translation']['complete'])
            self.assertFalse(second['translation']['complete'])
            self.assertEqual([f.language for f in native.call_args.args[0]], ['cs', ''])
            listing_translation.translate_listings([first], 'zh-Hans')
            self.assertEqual(native.call_count, 1)
            first['title'] = 'Novější profese'
            listing_translation.translate_listings([first], 'zh-Hans')
            self.assertEqual(native.call_count, 2)

    def test_pivot_normalizes_headlines_preserves_facts_and_keeps_partial_results(self):
        observed = []
        def model(pair, _store):
            observed.append(pair)
            engine = MagicMock()
            answers = {'Řidič kamionu': 'Truck driver', 'Truck driver': '卡车司机',
                       'Requires B2 and 4 years.': '需要B2和3年经验。'}
            engine.translate_long.side_effect = answers.__getitem__
            return engine
        results = {}
        with patch.object(offline_translation, 'load_model', side_effect=model):
            offline_translation.translate([ListingField('title', 'ŘIDIČ KAMIONU', 'cs'),
                ListingField('description', 'Requires B2 and 4 years.', 'en')], 'zh-Hans', Path('.'), results.__setitem__)
        self.assertEqual(observed, ['cs-en', 'en-zh'])
        self.assertEqual(results, {0: '卡车司机'})

    def test_repeated_role_is_removed_only_for_matching_job_title_alternatives(self):
        field = ListingField('title', 'Řidič / řidička nákladního vozu', 'cs')
        for language, translated, expected in (
            ('vi', 'Tài xế / tài xế xe tải', 'Tài xế xe tải'),
            ('zh-Hans', '卡车司机/卡车司机', '卡车司机'),
            ('fr', 'Conducteur / conductrice de camion', 'Conducteur / conductrice de camion'),
        ):
            steps = []
            def model(pair, _store):
                def convert(text):
                    steps.append(text)
                    return 'Truck driver / truck driver' if pair == 'cs-en' else translated
                engine = MagicMock()
                engine.translate_long.side_effect = convert
                return engine
            out = {}
            with self.subTest(language=language), patch.object(offline_translation, 'load_model', side_effect=model):
                offline_translation.translate([field], language, Path('.'), out.__setitem__)
                self.assertEqual(out, {0: expected})
                self.assertEqual(steps[1], 'Truck driver / truck driver' if language == 'fr' else 'Truck driver')
        for title in ('Nurse / nursing assistant', '24/24', 'C/C++', 'Front-end / back-end engineer'):
            self.assertEqual(offline_translation.REPEATED_ROLE.sub(r'\g<role>', title), title)

    def test_traditional_chinese_and_absent_models(self):
        with patch.object(offline_translation, 'load_model') as model, \
                patch.object(offline_translation, 'source_language', side_effect=lambda text, hint: hint):
            result = {}
            offline_translation.translate([ListingField('description', '国际运输', 'zh'),
                ListingField('title', 'An unsupported example', 'und')], 'zh-Hant', Path('.'), result.__setitem__)
            self.assertEqual(result, {0: '國際運輸'})
            model.assert_not_called()

    def test_download_verifies_before_atomic_install_and_recovers(self):
        with TemporaryDirectory() as directory:
            store = Path(directory)
            digest = hashlib.sha256(b'correct').hexdigest()
            with patch.object(translation_models, 'urlopen', return_value=io.BytesIO(gzip.compress(b'bad'))):
                with self.assertRaises(ValueError):
                    translation_models.model_file(store, 'example', 'weights', digest)
            self.assertEqual(list(store.iterdir()), [])
            with patch.object(translation_models, 'urlopen', return_value=io.BytesIO(gzip.compress(b'correct'))) as read:
                path = translation_models.model_file(store, 'example', 'weights', digest)
                self.assertEqual(path.read_bytes(), b'correct')
                self.assertEqual(translation_models.model_file(store, 'example', 'weights', digest), path)
                read.assert_called_once()
