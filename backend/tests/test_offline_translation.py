import gzip
import hashlib
import io
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import MagicMock, patch

from flask import Flask, current_app

from scripts.audit_listing_languages import review_status, reviewed_facts_match
from utils import listing_translation, offline_translation, translation_models
from utils.feed_common import pay_range
from utils.published_fields import EMPLOYER_PASSAGES, VISA_SENTENCES, employer_passage, reviewed_description_parts
from utils.site_language import LANGUAGES, listing_count
from utils.translation_text import ListingField, facts_preserved, fixed_translation, listing_field, occupation_terms, plausible_output, reviewed_titles, title_parts


class OfflineListingTests(unittest.TestCase):
    def test_salary_bounds_survive_import_translation_and_audit(self):
        examples = (
            ('60000.00', None, 'From CZK 60,000 monthly', 'Từ 60.000 CZK mỗi tháng'),
            (0, '60000.50', 'Up to CZK 60,000.5 monthly', 'Tối đa 60.000,5 CZK mỗi tháng'),
            (60000, '60000.00', 'CZK 60,000 monthly', '60.000 CZK mỗi tháng'),
            (60000, 65000, 'CZK 60,000 – 65,000 monthly', '60.000 – 65.000 CZK mỗi tháng'),
        )
        for low, high, original, vietnamese in examples:
            self.assertEqual(pay_range(low, high, 'CZK', 'monthly'), original)
            field = ListingField('salary_text', original, '', 'uradprace')
            self.assertEqual(fixed_translation(field, 'vi'), vietnamese)
            for lang in LANGUAGES:
                self.assertEqual(review_status(field, lang), 'reviewed', (original, lang))
        self.assertIsNone(pay_range(None, 0, 'CZK'))
        self.assertEqual(pay_range(None, '70.50', 'EUR'), 'Up to EUR 70.5')
        self.assertEqual(fixed_translation(ListingField('salary_text', 'Up to EUR 70.5', '', 'nva'), 'vi'),
                         'Tối đa 70,5 EUR')
        for lang in LANGUAGES:
            low, high = (ListingField('salary_text', prefix + 'USD 750', '', 'usajobs') for prefix in ('From ', 'Up to '))
            for field, other in ((low, high), (high, low)):
                good, wrong = fixed_translation(field, lang), fixed_translation(other, lang)
                self.assertTrue(listing_translation.plausible_output(field.text, good, lang), (lang, good))
                self.assertFalse(listing_translation.plausible_output(field.text, wrong, lang), (lang, wrong))
                self.assertFalse(listing_translation.plausible_output(field.text, 'USD 750', lang))
                self.assertFalse(reviewed_facts_match(field, lang, wrong))

    def test_cross_border_employer_pay_disclosures_keep_period_currency_and_conditions(self):
        originals = (
            "Fast månadslön, grundlön: 5 636,76 euro",
            "Fast månadslön, grundlön: 5 210,74 euro + eventuella erfarenhetstillägg.",
            "Årslön (brutto): 302 524,94 SEK.",
            "Årslön: 500 000 - 580 000 NOK, -",
            "Lønnsnivå. 500 000 - 550 000 NOK",
            "Konkurrenskraftig lön",
            "En bruttotimlön på 200-220 DKK, beroende på dina kvalifikationer och erfarenheter.\nPensionsordning.\n5 veckors semester.",
            "The hourly wage ranges from DKK 195 to DKK 250.\nYour final hourly wage will be agreed upon based on your experience, qualifications, and the number of machines you are able to operate.",
            "Salary based on qualifications and experience. But 200-250 NOK and up to 40 000 NOK pr month.",
            "Competitive salary based on qualifications and experience, in accordance with Norwegian employment regulations.\n\nNOK 210 -240 /hour depending on experience and qualifications.",
            "Salary and applicable supplements in accordance with the relevant Norwegian collective agreement (tariff) and assignment-specific terms.",
        )
        for original in originals:
            field = ListingField('salary_text', original, '', 'platsbanken')
            for language in LANGUAGES:
                with self.subTest(text=original, language=language):
                    self.assertEqual(review_status(field, language), 'reviewed')
            self.assertIsNone(fixed_translation(field._replace(source='local'), 'vi'))
            self.assertIsNone(fixed_translation(field._replace(text=original + ' Subject to other conditions.'), 'vi'))
        base, supplement, annual, _, no_period = [ListingField('salary_text', text, '', 'platsbanken') for text in originals[:5]]
        self.assertEqual(fixed_translation(base, 'vi'), 'Lương cố định hằng tháng. Mức lương cơ bản là 5.636,76 EUR.')
        self.assertEqual(fixed_translation(base._replace(text=base.text.replace('5 636,76','6 001,00')), 'en'),
                         'Fixed monthly pay. Base salary of 6,001.00 EUR.')
        self.assertIn('có thể được hưởng phụ cấp theo kinh nghiệm', fixed_translation(supplement, 'vi'))
        self.assertFalse(reviewed_facts_match(supplement, 'vi', fixed_translation(base, 'vi')))
        self.assertEqual(fixed_translation(annual, 'vi'),
                         'Lương trước thuế và các khoản khấu trừ là 302.524,94 SEK mỗi năm.')
        self.assertEqual(fixed_translation(no_period, 'vi'), 'Mức lương từ 500.000 đến 550.000 NOK.')
        cap = ListingField('salary_text', originals[8], '', 'platsbanken')
        translated = fixed_translation(cap, 'vi')
        self.assertIn('mức tối đa là 40.000 NOK mỗi tháng', translated)
        self.assertNotIn('giờ', translated)
        self.assertFalse(reviewed_facts_match(cap, 'vi', translated.replace('40.000', '4.000')))
        self.assertFalse(reviewed_facts_match(cap, 'vi', translated.replace('NOK', 'DKK')))

    def test_taiwan_pay_disclosure_retains_credentials_and_converts_the_published_unit(self):
        for amount in ('4.2萬元', '42,000元', '４２，０００元'):
            original = f'依學經歷、證照核薪（每月經常性薪資達{amount}以上）'
            field = ListingField('salary_text', original, '', 'taiwanjobs')
            vi = fixed_translation(field, 'vi')
            self.assertIn('trình độ học vấn, kinh nghiệm và chứng chỉ', vi)
            self.assertIn('thường xuyên hằng tháng tối thiểu là 42.000 TWD', vi)
            self.assertEqual(fixed_translation(field, 'zh-Hant'), original)
            self.assertFalse(reviewed_facts_match(field, 'vi', vi.replace('42.000', '4.200')))
            for lang in LANGUAGES:
                self.assertEqual(review_status(field, lang), 'reviewed')
        for unknown in ('未達4萬元', '超過4萬元', '達4萬元以下', '達4,00元以上'):
            field = ListingField('salary_text', f'依學經歷、證照核薪(每月經常性薪資{unknown})', '', 'taiwanjobs')
            self.assertIsNone(fixed_translation(field, 'vi'))

    def setUp(self):
        app = Flask(__name__)
        app.config.update(LOCAL_TRANSLATION_ENABLED=True)
        context = app.app_context()
        context.push()
        self.addCleanup(context.pop)

    def test_glossary_and_publisher_templates_cover_every_reading_language(self):
        for candidates in occupation_terms().values():
            for senses in candidates.values():
                for terms in senses:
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
            self.assertTrue(items[0]['translation']['reviewed'])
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

    def test_published_salary_units_and_unreported_period(self):
        for text, expected in (
            ('TWD 196 時薪', 'TWD 196 hourly'), ('TWD 32,000 – 35,000 部分工時(月薪)', 'TWD 32,000 – 35,000 monthly (part-time)'),
            ('TWD 500 論件計酬', 'TWD 500 per piece'), ('EUR 780', 'EUR 780'),
            ('USD 62,868 – 72,298 Annual', 'USD 62,868 – 72,298 Annual'),
            ('Enligt överenskommelse', 'Pay as agreed.'), ('Lön enligt kollektivavtal.', 'Pay under the collective agreement.'),
        ):
            field = ListingField('salary_text', text, '', 'platsbanken' if text.startswith(('Enligt', 'Lön')) else '')
            with self.subTest(text=text):
                self.assertEqual(fixed_translation(field, 'en'), expected)
                for language in LANGUAGES:
                    self.assertTrue(facts_preserved(text, fixed_translation(field, language)))
        self.assertEqual(fixed_translation(ListingField('salary_text', 'USD 17.5 – 21.9 Hourly', ''), 'fr'),
                         'USD 17.5 – 21.9 par heure')
        self.assertIsNone(fixed_translation(ListingField('salary_text', 'USD 120 on call plus bonus', ''), 'ja'))
        self.assertFalse(facts_preserved('TWD 120 – 240', 'TWD 240 – 120'))
        self.assertFalse(facts_preserved('TWD 196', '196'))
        self.assertFalse(facts_preserved('CE ADR (H/F/X)', 'CE (H/F/X)'))

    def test_protected_roles_references_and_licence_qualifiers(self):
        self.assertEqual(fixed_translation(listing_field({'source':'leforem','title':'Chauffeur CE ADR (H/F/X)'}, 'title'), 'zh-Hans'),
                         '持 CE 类驾照及 ADR 资格证的司机 (H/F/X)')
        self.assertEqual(fixed_translation(ListingField('title', 'Chauffeur C (H/F/X)', ''), 'en'),
                         'Driver with a category C licence (H/F/X)')
        self.assertEqual(fixed_translation(ListingField('title', 'Kock', '', 'platsbanken'), 'en'), 'Cook')
        self.assertIsNone(fixed_translation(ListingField('title', 'Conductor', '', 'platsbanken'), 'en'))
        self.assertIsNone(fixed_translation(ListingField('title', 'Chauffeur CE ADR de nuit', ''), 'en'))
        for lang in LANGUAGES:
            cook = fixed_translation(ListingField('title','Pomocní kuchaři','cs'),lang)
            helper = fixed_translation(ListingField('title','Pomocníci v kuchyni','cs'),lang)
            self.assertNotEqual(cook, helper)
            original = 'Search Choisir le service public for reference DEF_12-A.5. Source snapshot dated 2026-12-01.'
            translated = fixed_translation(ListingField('description', original, ''), lang)
            for token in ('Choisir le service public', 'DEF_12-A.5','2026-12-01'):
                self.assertIn(token, translated)
            self.assertIn('Düsseldorf', fixed_translation(ListingField('description','Workplace: Düsseldorf',''),lang))

    def test_official_eligibility_programmes_keep_acronyms_and_distinct_schedules(self):
        text = ('Hiring paths: Veterans, Career transition (CTAP, ICTAP, RPL), Internal to an agency\n'
                'Appointment: Detail\nSchedule: Part-time\n'
                'Applications close 2026-12-01. See the official announcement for eligibility and duties.')
        for lang in LANGUAGES:
            translated = fixed_translation(ListingField('description',text,'','usajobs'),lang)
            self.assertEqual(len(translated.splitlines()), 4)
            for token in ('CTAP', 'ICTAP', 'RPL', '2026-12-01'):
                self.assertIn(token, translated)
        self.assertIn('Biệt phái',fixed_translation(ListingField('description',text,'','usajobs'),'vi'))
        self.assertIn('Bán thời gian',fixed_translation(ListingField('description',text,'','usajobs'),'vi'))
        self.assertIsNone(fixed_translation(ListingField('description',text.replace('Part-time','Unlisted schedule'),'','usajobs'),'vi'))

    def test_source_scoped_corrections_and_locale_counts(self):
        for source, titles in reviewed_titles().items():
            for text, entry in titles.items():
                translated = set(entry["translations"])
                self.assertIn(translated, ({"vi"}, set(LANGUAGES) - {entry["language"]}))
                for lang in translated | ({entry["language"]} & set(LANGUAGES)):
                    field = listing_field({"title": text, "source": source, "company": entry.get("employer")}, "title")
                    value = fixed_translation(field, lang)
                    self.assertTrue(value and facts_preserved(text, value), (source, lang, text))
        title = "Mitarbeiterin / Mitarbeiter (m/w/d) für die Kanalunterhaltung"
        self.assertEqual(fixed_translation(ListingField("title", title, "", "karrierenrw"), "en"),
                         "Sewer maintenance worker (m/w/d)")
        for other in (ListingField("title", title + " in Teilzeit", "", "karrierenrw"),
                      ListingField("title", title, "", "other")):
            self.assertIsNone(fixed_translation(other, "en"))
        self.assertEqual(listing_count("cs", 2), "2 nabídky")
        self.assertEqual(listing_count("fr", 0), "0 offre")
        self.assertIn("1,234", listing_count("en", 1234))

    def test_recurring_occupations_keep_workplace_meaning_and_employer_scope(self):
        cover = listing_field({"title": "Cover Supervisor", "source": "dfevacancies"}, "title")
        driver = listing_field({"title": "Řidiči tahačů", "source": "uradprace"}, "title")
        self.assertEqual(fixed_translation(cover, "zh-Hans"), "教师缺席时的课堂督导员")
        self.assertEqual(fixed_translation(driver, "en"), "Road tractor-unit drivers")
        notice = {"title": "Veteraner till städuppdrag!", "source": "platsbanken", "company": "Veterankraft AB"}
        self.assertEqual(fixed_translation(listing_field(notice, 'title'), 'en'), "Retirees wanted for cleaning assignments!")
        for company in ('A military charity', None):
            self.assertIsNone(fixed_translation(listing_field({**notice, 'company': company}, 'title'), 'en'))

    def test_machine_translation_cannot_invent_sponsorship_promises_or_refusals(self):
        for original in ("Training is available.", "Formation proposée.",
                         "Visa sponsorship available?", "If eligible, we offer visa sponsorship."):
            for target, false_offer, false_denial in (
                ("vi", "Nhà tuyển dụng có bảo lãnh thị thực.", "Nhà tuyển dụng không bảo lãnh thị thực."),
                ("en", "We offer visa sponsorship.", "We do not offer visa sponsorship."),
                ("fr", "Nous proposons un parrainage de visa.", "Nous ne proposons pas de parrainage de visa."),
            ):
                with self.subTest(original=original, target=target):
                    self.assertFalse(plausible_output(original, false_offer, target))
                    self.assertFalse(plausible_output(original, false_denial, target))
        self.assertTrue(plausible_output("Training is available.", "Có chương trình đào tạo.", "vi"))
        self.assertFalse(plausible_output("We do not offer visa sponsorship.",
                                          "Nhà tuyển dụng không bảo lãnh thị thực. Nhà tuyển dụng có bảo lãnh thị thực.", "vi"))

    def test_federal_eligibility_categories_remain_applicant_groups(self):
        from utils.site_language import messages
        keys = ("Land and base management", "Family of overseas employees", "Special authorities", "The public")
        original = "Hiring paths: " + ", ".join(keys) + "\nApplications close 2026-12-31. See the official announcement for eligibility and duties."
        for lang in LANGUAGES:
            field = ListingField("description", original, "", "usajobs")
            output = fixed_translation(field, lang)
            self.assertIsNotNone(output, lang)
            self.assertIn("2026-12-31", output)
            for key in keys:
                self.assertIn(key if lang == "en" else messages(lang)[key], output)
        self.assertIn("Nhân viên đang hoặc từng làm việc theo diện có thời hạn hoặc tạm thời", fixed_translation(field, "vi"))
        self.assertIn("quốc tịch và tư cách ứng tuyển", fixed_translation(field, "vi"))

    def test_affirmative_and_negative_sponsorship_across_reading_languages(self):
        from utils.translation_text import offers_sponsorship
        examples = {
            "en": ("We offer visa sponsorship.", "We do not offer visa sponsorship."),
            "cs": ("Zaměstnavatel nabízí sponzorování víz.", "Sponzorování víz není k dispozici."),
            "de": ("Wir bieten Visa-Sponsoring an.", "Kein Visa-Sponsoring."),
            "es": ("Se ofrece patrocinio de visados.", "No se ofrece patrocinio de visados."),
            "fr": ("Nous proposons un parrainage de visa.", "Nous ne proposons pas de parrainage de visa."),
            "ms": ("Tajaan visa ditawarkan.", "Tajaan visa tidak ditawarkan."),
            "vi": ("Nhà tuyển dụng có bảo lãnh thị thực.", "Nhà tuyển dụng không bảo lãnh thị thực."),
            "ja": ("ビザのスポンサーシップを提供します。", "ビザのスポンサーシップは提供していません。"),
            "zh-Hans": ("提供签证担保。", "不提供签证担保。"),
            "zh-Hant": ("提供簽證擔保。", "不提供簽證擔保。"),
        }
        self.assertEqual(examples.keys(), LANGUAGES.keys())
        for language, (offered, denied) in examples.items():
            with self.subTest(language=language):
                self.assertTrue(plausible_output("We offer visa sponsorship.", offered, language))
                self.assertFalse(plausible_output("We offer visa sponsorship.", denied, language))
                self.assertTrue(plausible_output("We do not offer visa sponsorship.", denied, language))
                self.assertFalse(plausible_output("We do not offer visa sponsorship.", offered, language))
                self.assertTrue(plausible_output(offered, examples["vi"][0], "vi"))
                self.assertFalse(plausible_output(offered, examples["vi"][1], "vi"))
                self.assertFalse(plausible_output(denied, examples["vi"][0], "vi"))
        self.assertFalse(plausible_output("Vi erbjuder visumsponsring.", examples["vi"][1], "vi"))
        self.assertFalse(plausible_output("Vi erbjuder inte visumsponsring.", examples["vi"][0], "vi"))
        for ambiguous in ("Visa sponsorship available?", "If eligible, we offer visa sponsorship.",
                          "We offer visa sponsorship if eligible.", "No visa sponsorship required.",
                          "Bảo lãnh thị thực"):
            self.assertFalse(offers_sponsorship(ambiguous), ambiguous)

    def test_new_repetitions_and_reversed_sponsorship_are_rejected(self):
        self.assertFalse(plausible_output("Senior Resident (Pathology)", "资深住院医师医师医师医师医师", "zh-Hans"))
        self.assertFalse(plausible_output("Senior Resident (Pathology)", "doctor doctor doctor doctor doctor", "en"))
        self.assertTrue(plausible_output("one two three", "un deux trois", "fr"))
        source = "We cannot assist with relocation or visa sponsorship."
        for lang, accurate, opposite in (
            ("zh-Hans", "我们不提供搬迁或签证担保。", "我们提供签证担保。"),
            ("zh-Hant", "我們不提供搬遷或簽證擔保。", "我們提供簽證擔保。"),
            ("fr", "Nous ne proposons pas de parrainage de visa.", "Un parrainage de visa est proposé."),
            ("vi", "Không hỗ trợ bảo lãnh thị thực.", "Có hỗ trợ bảo lãnh thị thực."),
        ):
            with self.subTest(lang=lang):
                self.assertTrue(plausible_output(source, accurate, lang))
                self.assertFalse(plausible_output(source, opposite, lang))
        self.assertTrue(plausible_output("No visa sponsorship required.", "无需签证担保。", "zh-Hans"))
        self.assertTrue(plausible_output("No prior experience required. We offer visa sponsorship.", "可提供签证担保。", "zh-Hans"))
        for opposite in ("Không cần kinh nghiệm, công ty có bảo lãnh thị thực.",
                         "Ứng viên không cần bảo lãnh thị thực.", "Không chỉ hỗ trợ chuyển chỗ ở mà còn bảo lãnh thị thực."):
            self.assertFalse(plausible_output(source, opposite, "vi"))
        self.assertTrue(plausible_output(source, "Chúng tôi không thể hỗ trợ chuyển chỗ ở hoặc bảo lãnh thị thực.", "vi"))

    def test_reviewed_visa_sentences_preserve_conditions_even_on_partial_descriptions(self):
        original = 'Unfortunately, we cannot assist with relocation or visa sponsorship.'
        for language in LANGUAGES:
            for sentence in VISA_SENTENCES:
                rendered = fixed_translation(ListingField('description', sentence, '', 'platsbanken'), language)
                self.assertTrue(plausible_output(sentence, rendered, language), (language, sentence))
                if language != 'en':
                    self.assertNotEqual(rendered, sentence)
        self.assertIsNone(reviewed_description_parts(original, 'another-feed'))
        self.assertIsNone(reviewed_description_parts(
            'Unfortunately, we cannot offer visa sponsorship for this role unless an exception applies.', 'platsbanken'))
        row = {'source': 'platsbanken', 'description': 'Intro. ' + original + '\n\nOther conditions.'}
        with patch.object(listing_translation, 'local_translations', return_value={}):
            listing_translation.translate_listings([row], 'zh-Hans')
        translated = row['translation']
        self.assertFalse(translated['complete'])
        self.assertFalse(translated['reviewed'])
        self.assertEqual(translated['missing'], ['description'])
        self.assertEqual(translated['fields']['description'], 'Intro. 很遗憾，我们无法提供搬迁协助或签证担保。\n\nOther conditions.')
        self.assertIn(original, row['description'])
        def translate_rest(fields, _target, *, detail):
            return {field: {'Intro.': '岗位介绍。', 'Other conditions.': '其他条件。'}[field.text] for field in fields}
        with patch.object(listing_translation, 'local_translations', side_effect=translate_rest):
            listing_translation.translate_listings([row], 'zh-Hans')
        self.assertTrue(row['translation']['complete'])
        self.assertFalse(row['translation']['reviewed'])
        self.assertEqual(row['translation']['fields']['description'], '岗位介绍。 很遗憾，我们无法提供搬迁协助或签证担保。\n\n其他条件。')

    def test_local_budget_rotates_unresolved_fields_without_losing_completed_work(self):
        fields = [ListingField('description', 'Untranslated passage ' + chr(65 + i // 26) + chr(65 + i % 26), 'en')
                  for i in range(listing_translation.LOCAL_BATCH_FIELDS + 3)]
        # The mock child returns only one completed field, like a native
        # translation child cut off by its CPU or wall-time budget.
        def run(pending, target, *, timeout):
            self.assertEqual(target, 'vi')
            return {pending[0]: 'Đã dịch đoạn văn'}
        with patch.object(listing_translation, 'run_local_fields', side_effect=run) as native, \
                patch.object(listing_translation, 'memory_available', return_value=True):
            first = listing_translation.local_translations(fields, 'vi')
            self.assertEqual(len(first), 1)
            self.assertEqual(native.call_args.args[0], fields[:listing_translation.LOCAL_BATCH_FIELDS])
            second = listing_translation.local_translations(fields, 'vi')
            self.assertEqual(native.call_args.args[0][0], fields[listing_translation.LOCAL_BATCH_FIELDS])
            self.assertEqual(len(second), 2)
            self.assertEqual(second[fields[0]], first[fields[0]])
            self.assertNotIn(fields[1], second)
            # Language and source context remain part of the identity.
            self.assertEqual(listing_translation.local_translations([fields[0]], 'vi'), first)
            self.assertEqual(native.call_count, 2)
            listing_translation.local_translations([fields[0]._replace(context='new context')], 'vi')
            self.assertEqual(native.call_count, 3)

    def test_public_progress_survives_restart_and_never_crosses_sources_or_languages(self):
        from utils import translation_progress as progress
        original = "Vi söker en noggrann medarbetare."
        good = "Chúng tôi cần tuyển một nhân viên cẩn thận."
        field = ListingField("description", original, "", "platsbanken")
        with TemporaryDirectory() as folder:
            path = str(Path(folder) / "progress.sqlite3")
            # Both successful and missing fields are considered, but only
            # accepted public CC0 content may be saved.
            app = Flask("first")
            app.config.update(PUBLIC_TRANSLATION_CACHE_PATH=path, LOCAL_TRANSLATION_ENABLED=False)
            with app.app_context(), patch.object(listing_translation, "translations_for",
                    return_value={original: good}), patch.object(listing_translation, "local_translations", return_value={}):
                row = {"description": original, "source": "platsbanken"}
                listing_translation.translate_listings([row], "vi")
                self.assertEqual(row["translation"]["fields"]["description"], good)
                self.assertFalse(row["translation"]["reviewed"])
            self.assertTrue(Path(path).is_file())
            app = Flask("second")
            app.config.update(PUBLIC_TRANSLATION_CACHE_PATH=path, LOCAL_TRANSLATION_ENABLED=False)
            with app.app_context(), patch.object(listing_translation, "translations_for", return_value={}) as cloud, \
                    patch.object(listing_translation, "local_translations", return_value={}):
                row = {"description": original, "source": "platsbanken"}
                listing_translation.translate_listings([row], "vi")
                self.assertTrue(row["translation"]["complete"])
                self.assertEqual(row["translation"]["fields"]["description"], good)
                self.assertFalse(list(cloud.call_args.args[0]))
                for language, source, text in (("vi", "nav", original), ("vi", "local", original),
                                              ("fr", "platsbanken", original),
                                              ("vi", "platsbanken", original + " Ändrat.")):
                    changed = {"description": text, "source": source}
                    listing_translation.translate_listings([changed], language)
                    self.assertFalse(changed["translation"]["complete"])
            self.assertEqual(progress.load(path, [field], "vi"), {field: good})
            with patch.object(progress, "revision", return_value="different-policy"):
                self.assertEqual(progress.load(path, [field], "vi"), {})
            with patch.object(progress, "time", return_value=progress.time() + progress.TTL + 10):
                self.assertEqual(progress.load(path, [field], "vi"), {})

    def test_progress_cache_survives_separate_interpreter_processes(self):
        import subprocess
        import sys
        from utils import translation_progress as progress
        from utils.translation_text import ListingField
        with TemporaryDirectory() as folder:
            path = str(Path(folder) / "progress.sqlite3")
            script = """
from utils.translation_progress import save, load, revision
from utils.translation_text import ListingField
import json, sys
field = ListingField("description", "Public fixture passage.", "", "platsbanken")
if sys.argv[2] == "write":
    save(sys.argv[1], {field: "Đoạn văn kiểm thử."}, "vi")
else:
    print(json.dumps({"value": load(sys.argv[1], [field], "vi").get(field), "revision": revision()}))
"""
            backend = Path(progress.__file__).resolve().parents[1]
            subprocess.run([sys.executable, "-c", script, path, "write"], cwd=backend, check=True,
                           capture_output=True, text=True, timeout=30)
            result = subprocess.run([sys.executable, "-c", script, path, "read"], cwd=backend, check=True,
                                    capture_output=True, text=True, timeout=30)
            self.assertTrue(Path(path).is_file())
            import json
            self.assertEqual(json.loads(result.stdout), {"value": "Đoạn văn kiểm thử.", "revision": progress.revision()})

    def test_progress_cache_excludes_restricted_and_contact_bearing_fields(self):
        from utils import translation_progress as progress
        with TemporaryDirectory() as folder:
            path = str(Path(folder) / "progress.sqlite3")
            fields = {ListingField("description", "Vacancy description", "", source): "Bản dịch"
                      for source in ("nav", "himalayas", "solidjobs", "getonboard", "local", "workinbelize")}
            fields[ListingField("description", "Contact name@example.invalid", "", "platsbanken")] = "Liên hệ name@example.invalid"
            fields[ListingField("description", "Training available", "", "platsbanken")] = "Liên hệ test@example.invalid"
            progress.save(path, fields, "vi")
            self.assertFalse(Path(path).exists())

    def test_small_local_batch_rotates_even_if_no_fields_finish(self):
        fields = [ListingField('description', 'Passage ' + suffix, 'en') for suffix in ('A', 'B', 'C')]
        with patch.object(listing_translation, 'run_local_fields', return_value={}) as native, \
                patch.object(listing_translation, 'memory_available', return_value=True):
            for first in fields:
                self.assertEqual(listing_translation.local_translations(fields, 'vi'), {})
                self.assertEqual(native.call_args.args[0][0], first)
            self.assertEqual(native.call_count, 3)

    def test_local_retry_history_remains_bounded_and_is_cleared_for_successes(self):
        cache = listing_translation.TranslationCache()
        keys = [i.to_bytes(4, 'big') for i in range(listing_translation.LOCAL_ATTEMPT_HISTORY + 5)]
        cache.record_local_attempt(keys)
        self.assertEqual(len(cache.attempts), listing_translation.LOCAL_ATTEMPT_HISTORY)
        self.assertNotIn(keys[0], cache.attempts)
        cache.remember(keys[-1], 'accepted')
        self.assertNotIn(keys[-1], cache.attempts)
        self.assertEqual(cache.lookup({'field': keys[-1]}), {'field': 'accepted'})

    def test_cold_details_share_one_worker_and_waiters_reuse_the_result(self):
        app = current_app._get_current_object()
        field = ListingField('description', 'The employer provides training.', 'en')
        values = {'vi': 'Nhà tuyển dụng tổ chức đào tạo.', 'fr': 'L’employeur propose une formation.'}
        first_running, release = Event(), Event()
        def translate(_fields, target, *, timeout):
            if target == 'vi':
                first_running.set()
                self.assertTrue(release.wait(3))
            return {field: values[target]}
        def read(target, detail):
            with app.app_context():
                return listing_translation.local_translations([field], target, detail=detail)
        with patch.object(listing_translation, 'LOCAL_BROWSE_WAIT_SECONDS', 0.05), \
                patch.object(listing_translation, 'LOCAL_WORK_SECONDS', 3), \
                patch.object(listing_translation, 'memory_available', return_value=True), \
                patch.object(listing_translation, 'run_local_fields', side_effect=translate) as worker, \
                ThreadPoolExecutor(max_workers=4) as pool:
            first = pool.submit(read, 'vi', True)
            try:
                self.assertTrue(first_running.wait(2))
                french = pool.submit(read, 'fr', True)
                same = pool.submit(read, 'vi', True)
                directory = pool.submit(read, 'es', False)
                self.assertEqual(directory.result(timeout=2), {})
                self.assertFalse(french.done())
                self.assertFalse(same.done())
            finally:
                release.set()
            self.assertEqual(first.result(), {field: values['vi']})
            self.assertEqual(french.result(), {field: values['fr']})
            self.assertEqual(same.result(), first.result())
            self.assertEqual([call.args[1] for call in worker.call_args_list], ['vi', 'fr'])
            self.assertEqual([call.kwargs['timeout'] for call in worker.call_args_list], [3, 3])

    def test_timeout_keeps_only_eligible_valid_english_steps_for_the_same_input(self):
        plain = ListingField('description', 'Vi erbjuder 20 platser.', 'sv', 'platsbanken')
        fields = [plain, plain._replace(text='Vi erbjuder 12 platser.'), plain._replace(source='nav'),
                  plain._replace(text='Skriv till a@example.org.'), plain._replace(detection_text=plain.text),
                  plain._replace(text='Kontakta vårt kontor.'), plain._replace(kind='title')]
        events = [(0, 'We offer 20 places.', 'pivot'), (1, 'We offer 11 places.', 'pivot'),
                  (2, 'We offer 20 places.', 'pivot'), (3, 'Write to a@example.org.', 'pivot'),
                  (4, 'We offer 20 places.', 'pivot'), (5, 'Contact a@example.org.', 'pivot'),
                  (6, 'We offer 20 places.', 'pivot')]
        partial = ('\n'.join(json.dumps(event) for event in events) + '\n[0,').encode()
        with patch.object(listing_translation.subprocess, 'run',
                          side_effect=subprocess.TimeoutExpired('translator', 3, output=partial)) as process:
            self.assertEqual(listing_translation.run_local_fields(fields, 'fr', timeout=3), {})
            self.assertEqual(json.loads(process.call_args.kwargs['input'])['pivots'],
                             {'0': None, '1': None, '5': None})
        # Indices are local to each model call. A different source context must miss.
        next_fields = [plain._replace(context='En annan verksamhet.'), fields[1], fields[5], plain]
        with patch.object(listing_translation.subprocess, 'run') as process:
            process.return_value = subprocess.CompletedProcess([], 0, stdout=b'[3, "20 places in target"]\n')
            result = listing_translation.run_local_fields(next_fields, 'vi', timeout=3)
            self.assertEqual(json.loads(process.call_args.kwargs['input'])['pivots'],
                             {'0': None, '1': None, '2': None, '3': 'We offer 20 places.'})
            self.assertEqual(result, {plain: '20 places in target'})

    def test_shared_english_step_precedes_target_wording_and_native_language_passthrough(self):
        original = ListingField('description', 'Vi följer upp elever med låg närvaro.', 'sv', 'platsbanken', domain='school')
        english = 'We follow up with students with low attendance.'
        calls, pivots, result = [], {0: None}, {}

        def leg(pair, batch, store, literals):
            values = {'sv-en': english, 'en-fr': 'Nous assurons le suivi des élèves peu assidus.',
                      'en-vi': 'Chúng tôi theo dõi những học sinh thường xuyên vắng học.'}
            for index, text in batch.items():
                calls.append((pair, text))
                yield index, values[pair]

        with patch.object(offline_translation, 'leg', side_effect=leg), \
                patch.object(offline_translation, 'source_language', side_effect=lambda text, hint, context: hint):
            for lang in ('fr', 'vi', 'en'):
                offline_translation.translate([original], lang, Path('.'), result.__setitem__,
                                              pivots=pivots, emit_pivot=pivots.__setitem__)
                self.assertEqual(pivots[0], english)
                if lang == 'vi':
                    self.assertEqual(result[0], 'Chúng tôi theo dõi những học sinh thường xuyên vắng học.')
            self.assertEqual(result[0], english)
            self.assertEqual(calls, [('sv-en', original.text), ('en-fr', english),
                                     ('en-vi', 'We follow up with pupils with low attendance at school.')])
            french = original._replace(text='Nous assurons le suivi des élèves peu assidus.', language='fr')
            offline_translation.translate([french], 'fr', Path('.'), result.__setitem__, pivots=pivots)
            self.assertEqual(result[0], french.text)
            self.assertEqual(len(calls), 3)

    def test_expired_detail_leaves_the_queue_and_does_not_start_a_child(self):
        queue = listing_translation.LocalTranslationQueue()
        current_app.extensions['local_translation_queue'] = queue
        fields = [ListingField('description', 'The employer provides training.', 'en')]
        with patch.object(listing_translation, 'LOCAL_WORK_SECONDS', 0.05), \
                patch.object(listing_translation, 'memory_available', return_value=True), \
                patch.object(listing_translation, 'run_local_fields', return_value={}) as worker:
            with queue.turn(0) as owner:
                self.assertTrue(owner)
                self.assertEqual(listing_translation.local_translations(fields, 'vi', detail=True), {})
                worker.assert_not_called()
            listing_translation.local_translations(fields, 'fr', detail=True)
            self.assertEqual(worker.call_count, 1)
            self.assertGreater(worker.call_args.kwargs['timeout'], 0)

    def test_native_batch_uses_publisher_language_per_field_and_caches_by_text(self):
        def run(fields, target, *, timeout):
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

    def test_unresolved_ranges_preserve_whitespace_unicode_and_published_facts(self):
        original = '  Opening.\r\n\r\n  Pay EUR 40.00. \r\n🍀 Other tasks.\nDone.'
        row = {'title': 'Vacancy Notice: Driver', 'description': original}
        terms = {'Opening.': '🙂 招聘简介。', 'Done.': '完毕。'}
        def translate(fields, _target, *, detail):
            return {field: terms[field.text] for field in fields if field.text in terms}
        with patch.object(listing_translation, 'local_translations', side_effect=translate):
            listing_translation.translate_listings([row], 'zh-Hans')
            result = row['translation']
            self.assertEqual(result['fields']['title'], '招聘启事：司机')
            self.assertEqual(result['missing'], ['description'])
            display = result['fields']['description']
            self.assertEqual(display, '  🙂 招聘简介。\r\n\r\n  Pay EUR 40.00. \r\n🍀 Other tasks.\n完毕。')
            self.assertEqual([display[a:b] for a,b in result['original_description_ranges']],
                             ['Pay EUR 40.00.', '🍀 Other tasks.'])
            terms.update({'Pay EUR 40.00.': '薪资 EUR 40.00。', '🍀 Other tasks.': '🍀 其他任务。'})
            listing_translation.translate_listings([row], 'zh-Hans')
            self.assertTrue(row['translation']['complete'])
            self.assertNotIn('original_description_ranges', row['translation'])
            self.assertEqual(row['description'], original)

    def test_reviewed_employer_passages_in_each_language_and_only_in_context(self):
        for source, employers in EMPLOYER_PASSAGES.items():
            for employer, catalog in employers.items():
                for template, translations in catalog['passages'].items():
                    self.assertIn(set(translations), ({"vi"}, set(LANGUAGES) - {catalog['language']}))
                    text = template.format(email='info@example.org', amount='6,250 SEK',
                                           contact='Maja Exempel', phone='08-123 45 67')
                    field = ListingField('description', text, '', source, employer)
                    for lang in translations.keys() | ({catalog['language']} & set(LANGUAGES)):
                        with self.subTest(employer=employer, template=template[:35], lang=lang):
                            value = employer_passage(text, lang, source, employer)
                            self.assertTrue(value and reviewed_facts_match(field, lang, value))
                            self.assertIsNone(employer_passage(text, lang, source, 'Different employer'))
                            self.assertIsNone(employer_passage(text, lang, 'different-feed', employer))
                    if text != template:
                        self.assertIsNone(employer_passage(template, 'zh-Hans', source, employer))
        self.assertFalse(facts_preserved('Build models with dbt.', '构建数据模型。'))
        self.assertTrue(facts_preserved('Build models with dbt.', '使用dbt构建数据模型。'))
        self.assertEqual(fixed_translation(ListingField('description', 'Meriterande:', '', 'platsbanken'), 'en'),
                         'Preferred qualifications:')
        self.assertIsNone(fixed_translation(ListingField('description', 'Meriterande men inget krav.', '', 'platsbanken'), 'en'))
        self.assertIsNone(fixed_translation(ListingField('description', 'Meriterande', '', 'another-feed'), 'en'))

    def test_short_headings_use_nearby_language_only_when_plausible(self):
        guesses = {'heading': [('da', 0.33), ('sv', 0.24), ('no', 0.12)],
                   'Swedish surrounding prose': [('sv', 0.99)],
                   'French surrounding prose': [('fr', 0.99)],
                   'independent English sentence': [('en', 0.98), ('sv', 0.01)]}
        def detect(text, **_):
            return [dict(lang=lang, score=score) for lang, score in guesses[text]]
        offline_translation.nearby_language.cache_clear()
        self.addCleanup(offline_translation.nearby_language.cache_clear)
        with patch('fast_langdetect.detect', side_effect=detect):
            self.assertEqual(offline_translation.source_language('heading', '', 'Swedish surrounding prose'), 'sv')
            self.assertIsNone(offline_translation.source_language('heading', '', 'French surrounding prose'))
            self.assertEqual(offline_translation.source_language('independent English sentence', '', 'Swedish surrounding prose'), 'en')

    def test_swedish_month_only_starts_and_total_assignment_hours(self):
        start = ListingField('description', 'Start: Januari 2027 eller enligt överenskommelse.', 'sv', 'platsbanken')
        schedule = start._replace(text='Sommaren 2027, 28 juni–22 augusti (v. 26–33), deltid (cirka 160 timmar under perioden).')
        for language in LANGUAGES:
            for field in (start, schedule):
                with self.subTest(language=language, field=field.text):
                    value = fixed_translation(field, language)
                    self.assertIsNotNone(value)
                    self.assertTrue(reviewed_facts_match(field, language, value))
                    self.assertFalse(reviewed_facts_match(field, language, value.replace('2027', '2028')))
            rendered = fixed_translation(schedule, language)
            for fact in ('28', '22', '26', '33', '160'):
                self.assertIn(fact, rendered)
        self.assertEqual(fixed_translation(start, 'vi'), 'Bắt đầu làm việc vào tháng 1 năm 2027 hoặc vào thời điểm hai bên thỏa thuận.')
        self.assertIn('tháng 2 năm 2028', fixed_translation(start._replace(
            text='Tillträde: februari 2028 eller enligt överenskommelse'), 'vi'))
        self.assertEqual(fixed_translation(schedule, 'vi'), 'Mùa hè năm 2027, từ ngày 28 tháng 6 đến ngày 22 tháng 8 '
                         '(tuần 26–33). Làm bán thời gian, tổng cộng khoảng 160 giờ trong giai đoạn này.')
        self.assertIn('khoảng 90 giờ', fixed_translation(schedule._replace(text=schedule.text.replace('160', '90')), 'vi'))
        for before, after in (('cirka ', ''), ('deltid', 'heltid'), ('under perioden', 'i veckan'),
                              ('28 juni', '31 juni'), ('26–33', '33–26')):
            self.assertIsNone(fixed_translation(schedule._replace(text=schedule.text.replace(before, after)), 'vi'))
        self.assertIsNone(fixed_translation(start._replace(text=start.text.replace('eller', 'endast')), 'vi'))
        holiday = start._replace(text='24 december 2026–1 januari 2027 (v. 52–53), cirka 54 timmar över jul och nyår.')
        for language in LANGUAGES:
            value = fixed_translation(holiday, language)
            self.assertTrue(value and reviewed_facts_match(holiday, language, value))
            self.assertTrue(all(n in value for n in ('2026', '2027', '52', '53', '54')))
        self.assertEqual(fixed_translation(holiday, 'vi'),
                         'Từ ngày 24 tháng 12 năm 2026 đến ngày 1 tháng 1 năm 2027 (tuần 52–53), '
                         'tổng cộng khoảng 54 giờ trong dịp Giáng sinh và Tết Dương lịch.')
        self.assertIsNone(fixed_translation(holiday._replace(text=holiday.text.replace('timmar över', 'timmar per vecka över')), 'vi'))
        self.assertEqual(fixed_translation(start._replace(text='Villkor'), 'vi'), 'Điều kiện')
        self.assertIsNone(fixed_translation(start._replace(text='Villkor för undantag'), 'vi'))

    def test_swedish_rolling_recruitment_keeps_both_application_routes(self):
        first = 'Vi rekryterar löpande, så uppdraget kan tillsättas före sista ansökningsdag.'
        email, site = 'Team+HR@example.org', 'jobs.example.org'
        apply = f'Ansök genom att mejla ditt CV till {email} eller via {site}.'
        original = first + ' ' + apply
        for language in LANGUAGES:
            row = {'source': 'platsbanken', 'description': original}
            listing_translation.translate_listings([row], language)
            result = row['translation']
            self.assertTrue(result['complete'] and result['reviewed'], (language, result))
            value = result['fields']['description']
            self.assertTrue(email in value and site in value)
            self.assertEqual(row['description'], original)
        self.assertIn('hoặc nộp hồ sơ qua jobs.example.org', fixed_translation(
            ListingField('description', apply, 'sv', 'platsbanken'), 'vi'))
        url = 'https://jobs.example.org/Jobs/Role-7?lang=sv'
        self.assertIn('qua ' + url + '.', fixed_translation(
            ListingField('description', apply.replace(site, url), 'sv', 'platsbanken'), 'vi'))
        for text in (first.replace('kan', 'kan inte'), apply.replace('eller', 'och'), apply + ' Endast internt.'):
            self.assertIsNone(fixed_translation(ListingField('description', text, 'sv', 'platsbanken'), 'vi'))

    def test_swedish_deadlines_and_ranges_use_published_calendar_dates(self):
        deadline = ListingField('description', 'Sista ansökningsdag: 8 januari 2027', '', 'platsbanken')
        period = deadline._replace(text='Uppdragsperiod: 1 februari 2027 – 31 januari 2028')
        for lang in LANGUAGES:
            for field in (deadline, period):
                rendered = fixed_translation(field, lang)
                self.assertTrue(rendered and reviewed_facts_match(field, lang, rendered))
                self.assertIn('2027', rendered)
            self.assertIn('2028', fixed_translation(period, lang))
        self.assertEqual(fixed_translation(deadline, 'en'), 'Application deadline: January 8, 2027')
        self.assertEqual(fixed_translation(period, 'zh-Hans'), '项目期限：2027年2月1日至2028年1月31日')
        self.assertFalse(reviewed_facts_match(deadline, 'en', 'Application deadline: February 8, 2027'))
        self.assertIsNone(fixed_translation(deadline._replace(source='another-feed'), 'zh-Hans'))
        for text in ('Sista ansökningsdag: 29 februari 2027', 'Sista ansökningsdag: 8 januari',
                     'Uppdragsperiod: 1 februari 2028 – 31 januari 2028',
                     'Sista ansökningsdag: 8 januari 2027 om plats finns'):
            self.assertIsNone(fixed_translation(deadline._replace(text=text), 'en'))
        leap = deadline._replace(text='Sista ansökningsdag: 29 februari 2028')
        self.assertEqual(fixed_translation(leap, 'en'), 'Application deadline: February 29, 2028')

    def test_assignment_start_distinguishes_recruitment_availability(self):
        form = ('Kandidater ska vara tillgängliga för rekryteringsprocessen omgående eller inom två veckor. '
                'Planerad start är 1 februari 2027.')
        field = ListingField('description', form, '', 'platsbanken')
        self.assertEqual(fixed_translation(field, 'zh-Hans'),
                         '应聘者须能立即或在两周内参加招聘流程。预计入职日期为2027年2月1日。')
        self.assertIsNone(fixed_translation(field._replace(text=form.replace('två veckor', 'tre veckor')), 'zh-Hans'))
        for sources in EMPLOYER_PASSAGES.values():
            for employer, data in sources.items():
                for text in data['passages']:
                    if text.startswith('#'):
                        for lang in LANGUAGES:
                            value = employer_passage(text, lang, 'platsbanken', employer)
                            self.assertIn(text, value)
                            self.assertNotEqual(value, text)

    def test_vietnamese_pay_preserves_decimal_value_range_currency_and_period(self):
        for source, text, expected in (
            ('uradprace', 'CZK 40,000 monthly', '40.000 CZK mỗi tháng'),
            ('usajobs', 'USD 17.5 – 21.95 Per Hour', '17,5 – 21,95 USD mỗi giờ'),
            ('nycjobs', 'USD 63,080.25 – 73,999.8 Annual', '63.080,25 – 73.999,8 USD mỗi năm'),
            ('nva', 'EUR 4.88 – 5.37', '4,88 – 5,37 EUR'),
            ('taiwanjobs', 'TWD 35,000 部分工時(月薪)', '35.000 TWD mỗi tháng (bán thời gian)'),
        ):
            field = ListingField('salary_text', text, '', source)
            with self.subTest(source=source):
                self.assertEqual(fixed_translation(field, 'vi'), expected)
                self.assertTrue(reviewed_facts_match(field, 'vi', expected))
                self.assertFalse(reviewed_facts_match(field, 'vi', expected.replace(expected[0], '8', 1)))
                self.assertEqual(review_status(field, 'vi'), 'reviewed')
        unstructured = ListingField('salary_text', 'EUR 1,500', '', 'local')
        self.assertEqual(fixed_translation(unstructured, 'vi'), unstructured.text)
        original = 'Annual wellness allowance of 6,250 SEK.'
        field = ListingField('description', original, '', 'platsbanken', 'Oneflow AB')
        benefit = fixed_translation(field, 'vi')
        self.assertIn('6.250 SEK', benefit)
        self.assertFalse(reviewed_facts_match(field, 'vi', benefit.replace('6.250', '6,250')))

    def test_vietnamese_reviews_and_originals_are_isolated_by_locale(self):
        # "Teacher of Science" now has reviewed wording in every language (occupation_terms.json).
        title = ListingField('title', 'Teaching Assistant Level 2 - KS2', '', 'dfevacancies')
        self.assertEqual(fixed_translation(title, 'vi'), 'Trợ giảng bậc 2 – giai đoạn tiểu học KS2')
        self.assertIsNone(fixed_translation(title, 'fr'))
        self.assertIsNone(fixed_translation(title._replace(source='other'), 'vi'))
        text = 'Design, build, and optimize scalable data pipelines\n\nProficiency in Python'
        field = ListingField('description', text, '', 'platsbanken', 'Oneflow AB')
        with patch.object(listing_translation, 'local_translations', return_value={}):
            row = {'source': field.source, 'company': field.employer, 'description': text}
            listing_translation.translate_listings([row], 'vi')
            self.assertTrue(row['translation']['reviewed'])
            self.assertIn('luồng xử lý dữ liệu', row['translation']['fields']['description'])
            listing_translation.translate_listings([row], 'fr')
            self.assertFalse(row['translation']['complete'])
            self.assertEqual(row['description'], text)
        self.assertEqual(review_status(field, 'vi'), 'reviewed')
        self.assertEqual(review_status(field, 'fr'), 'pending')
        self.assertEqual(review_status(field._replace(text=text + '\nNew employer condition.'), 'vi'), 'pending')

    def test_vietnamese_teaching_assistant_levels_distinguish_role_school_stage_and_qualification(self):
        cases = {
            "Teaching Assistant Level 2": "Trợ giảng bậc 2",
            "Level 2 Teaching Assistant": "Trợ giảng bậc 2",
            "Teaching Assistant (Level 1)": "Trợ giảng bậc 1",
            "Teaching Assistant - Level 3": "Trợ giảng bậc 3",
            "Teaching Assistant Level 2 - KS2": "Trợ giảng bậc 2 – giai đoạn tiểu học KS2",
            "Teaching Assistant (must have a Level 3 Early Years Educator Qualification)":
                "Trợ giảng (bắt buộc có văn bằng hoặc chứng chỉ bậc 3 về giáo dục mầm non)",
        }
        for title, expected in cases.items():
            field = listing_field({"source": "dfevacancies", "title": title}, "title")
            self.assertEqual(fixed_translation(field, "vi"), expected)
            self.assertEqual(fixed_translation(field, "en"), title)
            self.assertTrue(facts_preserved(title, expected))
            self.assertIsNone(fixed_translation(field._replace(text=title + " with extra duties"), "vi"))

    def test_dutch_language_version_qualifiers_keep_role_and_original_names(self):
        from utils.employment_terms import qualified_title
        from utils.site_language import ui_text
        for source, original, role, label in (
            ("werkensx", "Senior Policy Officer (Engels)", "Senior policy officer", "English-language version"),
            ("werkencw", "Senior beleidsmedewerker (Nederlands)", "Senior policy officer", "Dutch-language version"),
            ("werkennl", "Policy Officer (Engels)", "Policy officer", "English-language version"),
        ):
            for language in LANGUAGES:
                with self.subTest(source=source, original=original, target=language):
                    field = listing_field({"source": source, "title": original}, "title")
                    value = fixed_translation(field, language)
                    self.assertIsNotNone(value)
                    self.assertTrue(facts_preserved(original, value))
                    self.assertTrue(value.endswith(ui_text(language, label)))
                    if language == "vi":
                        self.assertEqual(value, ("Chuyên viên chính sách cấp cao" if role.startswith("Senior") else
                                                 "Chuyên viên chính sách") + " · " + ui_text(language, label))
                    if language == "zh-Hans":
                        self.assertNotIn("恩格斯", value)
                    row = {"source": source, "title": original}
                    with patch.object(listing_translation, "translations_for", return_value={}) as cloud, \
                            patch.object(listing_translation, "local_translations", return_value={}) as local:
                        listing_translation.translate_listings([row], language, summary=True)
                        self.assertFalse(list(cloud.call_args.args[0]))
                        self.assertFalse(local.call_args.args[0])
                    self.assertTrue(row["translation"]["reviewed"])
                    self.assertEqual(row["title"], original)
        for source, title in (
            ("other-publisher", "Policy Officer (Engels)"),
            ("werkensx", "Policy Officer (Friedrich Engels)"),
            ("werkensx", "Policy Officer Engels"),
            ("werkensx", "Policy Officer (Engels or Nederlands)"),
            ("werkensx", "Policy Officer (Engels) (Nederlands)"),
        ):
            self.assertIsNone(qualified_title(title, source), title)

    def test_unknown_dutch_role_does_not_send_language_label_to_machine_provider(self):
        original = "Coastal Infrastructure Coordinator (Engels)"
        core = "Coastal Infrastructure Coordinator"
        row = {"source": "werkensx", "title": original}
        with patch.object(listing_translation, "translations_for", return_value={}) as cloud, \
                patch.object(listing_translation, "local_translations", return_value={}) as local:
            listing_translation.translate_listings([row], "vi", summary=True)
            self.assertEqual(list(cloud.call_args.args[0]), [core])
            self.assertEqual([field.text for field in local.call_args.args[0]], [core])
            partial = row["translation"]
            self.assertEqual(partial["fields"]["title"], core + " · Bản tiếng Anh")
            self.assertEqual(partial["missing"], ["title"])
            a, b = partial["original_title_range"]
            self.assertEqual(partial["fields"]["title"][a:b], core)
            cloud.return_value = {core: "Điều phối viên hạ tầng ven biển"}
            listing_translation.translate_listings([row], "vi", summary=True)
            self.assertEqual(row["translation"]["fields"]["title"], "Điều phối viên hạ tầng ven biển · Bản tiếng Anh")
            self.assertTrue(row["translation"]["complete"])
            self.assertFalse(row["translation"]["reviewed"])
            self.assertEqual(row["title"], original)

    def test_unseen_title_combinations_use_the_role_and_each_employment_condition(self):
        cases = [
            ("dfevacancies", "Level 7 Learning Support Assistant (part-time, fixed-term)",
             "Nhân viên hỗ trợ học tập bậc 7 · Bán thời gian · Hợp đồng có thời hạn"),
            ("dfevacancies", "Teaching assistants: Level 3 (Maternity Leave Cover) (8419)",
             "Trợ giảng bậc 3 · Thay người nghỉ thai sản (8419)"),
            ("another employer", "Maintenance technician (part-time, temporary)",
             "Kỹ thuật viên bảo trì · Bán thời gian · Tạm thời"),
            ("a new publisher", "Maternity cover – Physiotherapist",
             "Chuyên viên vật lý trị liệu · Thay người nghỉ thai sản"),
            ("leforem", "Chauffeur (à temps partiel) (H/F/X)", "Tài xế · Bán thời gian (H/F/X)"),
        ]
        with patch.object(listing_translation, "run_local_fields") as worker:
            for source, original, expected in cases:
                self.assertNotIn(original, reviewed_titles().get(source, {}))
                row = {"source": source, "title": original}
                listing_translation.translate_listings([row], "vi", summary=True)
                self.assertEqual(row["translation"]["fields"]["title"], expected, original)
                self.assertTrue(row["translation"]["reviewed"])
                self.assertTrue(facts_preserved(original, expected))
                self.assertEqual(row["title"], original)
            worker.assert_not_called()
        for target in LANGUAGES:
            role = listing_field({"title": "Teaching Assistant", "source": "dfevacancies"}, "title")
            title = role._replace(text="Teaching Assistant - Level 4 (Maternity Cover)")
            value = fixed_translation(title, target)
            self.assertIsNotNone(value, target)
            self.assertTrue(facts_preserved(title.text, value))
            if target == "en":
                self.assertEqual(value, title.text)

    def test_unknown_role_is_translated_separately_and_never_marked_reviewed(self):
        source = "Maternity cover – 🌱 Orchard logistics coordinator"
        core = "🌱 Orchard logistics coordinator"
        row = {"source": "a new publisher", "title": source}
        with patch.object(listing_translation, "translations_for", return_value={}) as cloud, \
                patch.object(listing_translation, "local_translations", return_value={}) as local:
            listing_translation.translate_listings([row], "vi")
            self.assertEqual(list(cloud.call_args.args[0]), [core])
            self.assertEqual([f.text for f in local.call_args.args[0]], [core])
            t = row["translation"]
            self.assertFalse(t["complete"])
            self.assertFalse(t["reviewed"])
            self.assertEqual(t["missing"], ["title"])
            original = t["fields"]["title"]
            start, end = t["original_title_range"]
            self.assertEqual(original[start:end], core)
            self.assertIn("Thay người nghỉ thai sản", original)
            cloud.return_value = {core: "🌱 Điều phối viên hậu cần vườn cây"}
            listing_translation.translate_listings([row], "vi")
            t = row["translation"]
            self.assertTrue(t["complete"])
            self.assertFalse(t["reviewed"])
            self.assertEqual(t["fields"]["title"], "🌱 Điều phối viên hậu cần vườn cây · Thay người nghỉ thai sản")
            self.assertNotIn("original_title_range", t)
            self.assertEqual(row["title"], source)
            cloud.return_value = {}
            row["title"] = "Maternity Cover - Cover"
            listing_translation.translate_listings([row], "en")
            start, end = row["translation"]["original_title_range"]
            self.assertEqual((start, end), (len("Maternity Cover - "), len(row["title"])))

    def test_ambiguous_title_conditions_and_negative_claims_remain_intact(self):
        with patch.object(listing_translation, "translations_for", return_value={}) as cloud, \
                patch.object(listing_translation, "local_translations", return_value={}):
            for original in ("Permanent Secretary", "Temporary Works Engineer", "Permanent Makeup Artist",
                             "Teacher (not permanent)", "Teacher (part-time or full-time)",
                             "Teacher - part time, full time", "Teacher - not full time", "Teacher - full time or part time",
                             "Teacher (must have a Level 7 qualification)", "Teacher (maternity leave benefits)"):
                row = {"source": "dfevacancies", "title": original}
                listing_translation.translate_listings([row], "vi")
                self.assertEqual(list(cloud.call_args.args[0]), [original], original)
                self.assertEqual(row["translation"]["fields"], {})
            protected = {"title": "Temporary Works Engineer (Part-Time)"}
            listing_translation.translate_listings([protected], "vi")
            self.assertEqual(list(cloud.call_args.args[0]), ["Temporary Works Engineer"])

    def test_contracts_and_workload_are_reused_in_descriptions_across_publishers(self):
        source = "Anställningsform: Tidsbegränsad anställning.\nOmfattning: Heltid, 100 %\nOmfattning: 75%"
        expected = "Loại hợp đồng: Có thời hạn\nThời gian làm việc: Toàn thời gian · 100 %\nThời gian làm việc: 75%"
        with patch.object(listing_translation, "local_translations", return_value={}):
            for publisher in ("platsbanken", "different-publisher"):
                row = {"source": publisher, "description": source}
                listing_translation.translate_listings([row], "vi")
                self.assertTrue(row["translation"]["reviewed"])
                self.assertEqual(row["translation"]["fields"]["description"], expected)
                self.assertEqual(row["description"], source)
        for original in ("Contract type: not permanent", "Working pattern: 50% or 75%",
                         "Working pattern: 20%, 80%", "Omfattning: minst 75%", "Contract type: temporary until 2028"):
            field = listing_field({"description": original}, "description")
            self.assertIsNone(fixed_translation(field, "vi"))
        french = listing_field({"description": "Type de contrat: contrat à durée déterminée"}, "description")
        self.assertEqual(fixed_translation(french, "vi"), "Loại hợp đồng: Có thời hạn")
        self.assertEqual(fixed_translation(french, "en"), "Contract type: Fixed-term")
        self.assertEqual(fixed_translation(french, "fr"), french.text)

    def test_specialist_methods_are_reused_in_unseen_sentences_and_preserve_qualifiers(self):
        calm = "cách ứng xử bình tĩnh để giảm căng thẳng"
        teaching = "phương pháp hướng dẫn có cấu trúc, dễ hiểu"
        cases = {
            "Vi arbetar med tydliggörande pedagogik och lågaffektivt bemötande.": f"Chúng tôi áp dụng {teaching} và {calm}.",
            "• Har kunskap om eller erfarenhet av låg-affektivt bemötande": f"• Có kiến thức hoặc kinh nghiệm về {calm}",
            "Det är meriterande om du har erfarenhet av ett lågaffektivt bemötande eller tydliggörande pedagogik.":
                f"Có kinh nghiệm về {calm} hoặc {teaching} là một lợi thế.",
            "Du behöver inte ha erfarenhet av tydliggörande pedagogik.": f"Bạn không cần có kinh nghiệm về {teaching}.",
            "Du måste ha erfarenhet av tydliggörande pedagogik.": f"Bạn bắt buộc phải có kinh nghiệm về {teaching}.",
            "Du kan anpassa aktiviteterna utifrån elevens behov och dagsform.":
                "Bạn có thể điều chỉnh các hoạt động cho phù hợp với nhu cầu và tình trạng của học sinh trong ngày hôm đó.",
            "Deltagarna kan anpassa övningarna efter sin egen förmåga och dagsform.":
                "Người tham gia có thể điều chỉnh các bài tập cho phù hợp với khả năng và thể trạng của mình hôm đó.",
        }
        with patch.object(listing_translation, "run_local_fields") as worker:
            for original, expected in cases.items():
                for publisher in ("platsbanken", "other-publisher"):
                    row = {"description": original, "source": publisher}
                    listing_translation.translate_listings([row], "vi")
                    self.assertEqual(row["translation"]["fields"]["description"], expected)
                    self.assertTrue(row["translation"]["reviewed"])
                    self.assertEqual(row["description"], original)
            worker.assert_not_called()
        for original in ("Vi arbetar med tydliggörande pedagogik endast på helger.",
                         "Har kunskap om lågaffektivt bemötande, KBT och MI.", "Vi arbetar inte med lågaffektivt bemötande."):
            self.assertIsNone(fixed_translation(listing_field({"description": original}, "description"), "vi"))
        text = "Vi arbetar med tydliggörande pedagogik. På kvällen prövar vi lågaffektivt bemötande."
        row = {"description": text}
        with patch.object(listing_translation, "local_translations", return_value={}):
            listing_translation.translate_listings([row], "vi")
        t = row["translation"]
        self.assertFalse(t["reviewed"])
        display = t["fields"]["description"]
        self.assertTrue(display.startswith(f"Chúng tôi áp dụng {teaching}. "))
        [(start, end)] = t["original_description_ranges"]
        self.assertEqual(display[start:end], "På kvällen prövar vi lågaffektivt bemötande.")

    def test_a_model_must_preserve_each_specialist_term_from_the_original(self):
        source = "Arbetet omfattar tydliggörande pedagogik och lågaffektivt bemötande."
        bad = "Công việc bao gồm hướng dẫn có cấu trúc và điều trị năm thấp."
        good = "Công việc bao gồm hướng dẫn có cấu trúc và cách tiếp cận giúp giảm căng thẳng."
        self.assertFalse(plausible_output(source, bad, "vi"))
        self.assertTrue(plausible_output(source, good, "vi"))
        self.assertFalse(plausible_output("Vi utgår från din dagsform.", "Chúng tôi dựa trên hình thức ban ngày của bạn.", "vi"))
        self.assertTrue(plausible_output("Vi utgår från din dagsform.", "Chúng tôi dựa vào thể trạng của bạn hôm đó.", "vi"))
        field = ListingField("description", source, "sv")
        results = []
        # The final check compares against Swedish even if the first translation lost the term.
        def pivot(pair, fields, store, literal_maps=None):
            self.assertFalse(literal_maps)
            for index in fields:
                yield index, "The role includes teaching and a treatment." if pair == "sv-en" else bad
        with patch.object(offline_translation, "source_language", return_value="sv"), \
                patch.object(offline_translation, "leg", side_effect=pivot):
            offline_translation.translate([field], "vi", Path("."), lambda i, value: results.append(value))
        self.assertEqual(results, [])
        with patch.object(offline_translation, "source_language", return_value="vi"):
            offline_translation.translate([field], "vi", Path("."), lambda i, value: results.append(value))
        self.assertEqual(results, [])

    def test_swedish_language_labels_preserve_both_languages_and_the_operator(self):
        text = 'Språk: Svenska och engelska'
        field = ListingField('description', text, '', 'platsbanken')
        self.assertEqual(fixed_translation(field, 'vi'), 'Ngôn ngữ: tiếng Thụy Điển và tiếng Anh')
        self.assertEqual(fixed_translation(field._replace(text='Språk: Engelska eller finska'), 'vi'),
                         'Ngôn ngữ: tiếng Anh hoặc tiếng Phần Lan')
        self.assertEqual(fixed_translation(field._replace(text='Språk: engelska'), 'en'), 'Language: English')
        self.assertIsNone(fixed_translation(field._replace(text=text + ' är meriterande.'), 'vi'))
        self.assertIsNone(fixed_translation(field._replace(source='different-feed'), 'vi'))

    def test_english_pivot_echo_is_rejected_and_accepted_fields_are_emitted_immediately(self):
        events = []
        def model(pair, _store):
            answers = {'cs-en': {'Nová role': 'New position'}, 'en-zh': {
                'New position': 'NEW POSITION!', 'Work indoors.': '在室内工作。', 'Weekly shifts.': '每周轮班。'}}
            def convert(text):
                events.append(('input', text))
                return answers[pair][text]
            engine = MagicMock()
            engine.translate_long.side_effect = convert
            return engine
        fields = [ListingField('description', text, lang) for text, lang in (
            ('Nová role', 'cs'), ('Work indoors.', 'en'), ('Weekly shifts.', 'en'))]
        with patch.object(offline_translation, 'load_model', side_effect=model), \
                patch.object(offline_translation, 'source_language', side_effect=lambda text, hint, context: hint):
            offline_translation.translate(fields, 'zh-Hans', Path('.'), lambda i, v: events.append((i, v)))
        self.assertEqual([event for event in events if isinstance(event[0], int)], [(1, '在室内工作。'), (2, '每周轮班。')])
        self.assertLess(events.index((1, '在室内工作。')), events.index(('input', 'Weekly shifts.')))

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
                patch.object(offline_translation, 'source_language', side_effect=lambda text, hint, context='': hint):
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
