import unittest
from unittest.mock import patch

from flask import Flask

from scripts.audit_listing_languages import review_status
from utils import listing_translation
from utils.qualification_terms import qualification
from utils.site_language import LANGUAGES
from utils.translation_text import facts_preserved, fixed_translation, listing_field


class QualificationTranslationTests(unittest.TestCase):
    def setUp(self):
        app = Flask(__name__)
        app.config['LOCAL_TRANSLATION_ENABLED'] = False
        context = app.app_context()
        context.push()
        self.addCleanup(context.pop)

    def test_swedish_headings_and_flexible_hours_do_not_strengthen_qualifications(self):
        from utils.published_fields import description_heading
        from utils.site_language import ui_text

        for lang in LANGUAGES:
            end = '：' if lang in ('ja', 'zh-Hans', 'zh-Hant') else '\u00a0:' if lang == 'fr' else ':'
            for source, key in [('KVALIFIKATIONER', 'Qualifications'), ('mErItErAnDe', 'Preferred qualifications'),
                                ('KRAV', 'Required qualifications'), ('ARBETSBESKRIVNING', 'Job description')]:
                self.assertEqual(description_heading(source + ' :', lang, 'platsbanken'), ui_text(lang, key) + end)
            for source in ('Flexibel arbetstid', 'Flexibla arbetstider'):
                field = listing_field({'source': 'platsbanken', 'description': source}, 'description')
                self.assertEqual(fixed_translation(field, lang), ui_text(lang, 'Flexible working hours'))
            field = listing_field({'source': 'platsbanken', 'description': 'Arbetstid: Flexibel arbetstid'}, 'description')
            self.assertEqual(fixed_translation(field, lang), ui_text(lang, 'Work schedule: {value}', value=ui_text(lang, 'Flexible working hours')))
        from utils.swedish_schedules import swedish_schedule
        self.assertIsNone(swedish_schedule('Flexibel arbetstid erbjuds inte.', 'vi'))
        for text in ('Krav på legitimation', 'Meriterande men inte ett krav', 'FLEXIBEL ARBETSTID ERBJUDS INTE'):
            self.assertIsNone(description_heading(text, 'vi', 'platsbanken'))
        self.assertIsNone(description_heading('KRAV', 'vi', 'usajobs'))

    def test_reviewed_description_headings_preserve_structure_in_all_languages(self):
        from utils.published_fields import description_heading
        from utils.site_language import ui_text
        examples = (("sv", "Arbetsuppgifter:", "Job responsibilities"),
                    ("fr", "Vos missions :", "Job responsibilities"),
                    ("de", "Ihre Aufgaben:", "Job responsibilities"),
                    ("en", "How to apply:", "How to apply"),
                    ("zh-Hant", "工作內容：", "Job responsibilities"),
                    ("ja", "応募方法：", "How to apply"))
        for source, original, message in examples:
            for language in LANGUAGES:
                with self.subTest(original=original, language=language):
                    result = description_heading(original, language)
                    punctuation = "：" if language in ("ja", "zh-Hans", "zh-Hant") else "\u00a0:" if language == "fr" else ":"
                    self.assertEqual(result, original if language == source else ui_text(language, message) + punctuation)
        for text in ("We offer visa sponsorship.", "What we offer: training and housing",
                     "Arbetsuppgifter och krav", "Your profile must include a licence"):
            self.assertIsNone(description_heading(text, "vi"))
        original = "Arbetsuppgifter:\nEn okänd arbetsuppgift.\nSå ansöker du:"
        row = {"description": original, "source": "platsbanken"}
        with patch.object(listing_translation, "translations_for", return_value={}):
            listing_translation.translate_listings([row], "vi")
        result = row["translation"]
        value = result["fields"]["description"]
        self.assertEqual(value, "Nhiệm vụ công việc:\nEn okänd arbetsuppgift.\nCách ứng tuyển:")
        self.assertEqual(result["missing"], ["description"])
        self.assertEqual([value[a:b] for a, b in result["original_description_ranges"]], ["En okänd arbetsuppgift."])
        self.assertEqual(row["description"], original)

    def test_swedish_assignment_headings_in_complete_descriptions(self):
        from utils.published_fields import APPLICATION_TERMS, description_heading

        headings = APPLICATION_TERMS["assignment_heading"]
        self.assertEqual(set(headings), set(LANGUAGES))
        self.assertEqual(headings["de"], "Informationen zum Einsatz")
        self.assertEqual(headings["fr"], "Détails de la mission")
        self.assertEqual(headings["vi"], "Thông tin về đợt làm việc")
        original = "Uppdraget\nOm uppdraget:\nVillkor"
        for lang in LANGUAGES:
            with self.subTest(lang=lang):
                ending = "：" if lang in ("ja", "zh-Hans", "zh-Hant") else "\u00a0:" if lang == "fr" else ":"
                self.assertEqual(description_heading(" OM   UPPDRAGET ：", lang, "platsbanken"), headings[lang] + ending)
                row = {"source": "platsbanken", "description": original}
                with patch.object(listing_translation, "translations_for", return_value={}):
                    listing_translation.translate_listings([row], lang)
                result = row["translation"]
                self.assertTrue(result["complete"])
                self.assertEqual(result["fields"]["description"].splitlines(),
                                 [headings[lang], headings[lang] + ending, APPLICATION_TERMS["conditions_heading"][lang]])
                self.assertEqual(row["description"], original)
        for text in ("Uppdraget kan tillsättas tidigare.", "Villkor för undantag", "Om uppdraget: nattarbete"):
            self.assertIsNone(description_heading(text, "vi", "platsbanken"))
        self.assertIsNone(description_heading("Uppdraget", "de", "usajobs"))

    def test_swedish_staffing_agency_recruits_for_a_client_workplace(self):
        from utils.listing_translation import description_units
        from utils.translation_text import REVIEWED_TERMS, staffing_introduction

        frame = "{name} söker en {role} till ett {kind} hos en av våra kunder inom {service} i {county} län."
        jobs = [
            ("Valora Bemanning", "intensivvårdssjuksköterska", "bemanningsuppdrag", "intensivvård",
             "Stockholms", "Stockholm", "staffing_placement", "intensive_care"),
            ("Nord Vård", "röntgensjuksköterska", "sommaruppdrag", "bild- och funktionsmedicin",
             "Hallands", "Halland", "staffing_summer", "imaging_and_physiology"),
        ]
        for name, role, kind, service, county, place, assignment, specialty in jobs:
            original = frame.format(name=name, role=role, kind=kind, service=service, county=county)
            row = {"source": "platsbanken", "company": name.lower() + " AB",
                   "title": role.capitalize() + " – uppdrag i " + county + " län",
                   "description": "Uppdraget\n" + original}
            for lang in LANGUAGES:
                with self.subTest(role=role, lang=lang):
                    card = row.copy()
                    listing_translation.translate_listings([card], lang, summary=True)
                    detail = row.copy()
                    listing_translation.translate_listings([detail], lang)
                    result = detail["translation"]
                    self.assertTrue(result["complete"])
                    self.assertEqual(result["fields"]["title"], card["translation"]["fields"]["title"])
                    self.assertIn(place, result["fields"]["title"])
                    value = result["fields"]["description"].splitlines()[1]
                    for term in (name, place, REVIEWED_TERMS[assignment][lang], REVIEWED_TERMS[specialty][lang]):
                        self.assertIn(term, value)
                    self.assertTrue(facts_preserved(original, value))
                    if role == "intensivvårdssjuksköterska" and lang == "vi":
                        self.assertEqual(result["fields"]["title"], "Điều dưỡng hồi sức tích cực · Đợt công tác tại tỉnh Stockholm")
                        self.assertIn("tại một cơ sở đối tác chuyên về hồi sức tích cực", value)
                    if lang == "ja":
                        self.assertIn("取引先の医療機関", value)
                        self.assertIn("集中治療担当看護師" if role == "intensivvårdssjuksköterska" else "診療放射線技師", value)
                    self.assertEqual(detail["description"], row["description"])

            field = next(f for _, f in description_units(listing_field(row, "description"), "vi") if f and f.text == original)
            for before, after in ((" söker en ", " söker inte en "), (role, "okänd titel"),
                                  (county, "Okänt"), (name, "Annan Arbetsgivare"), ("våra kunder", "våra patienter")):
                self.assertIsNone(staffing_introduction(field._replace(text=original.replace(before, after)), "vi"))
            foreign = dict(row, source="usajobs", description=original)
            self.assertIsNone(fixed_translation(listing_field(foreign, "description"), "vi"))

    def test_dense_cjk_paragraphs_can_complete_independent_sentences(self):
        # One line below the old 480-character limit, but beyond the model's
        # CJK-character limit. Only split at actual sentence boundaries.
        sentence = "工作內容包含設備維護、品質檢查及生產紀錄。" * 4
        second = "應徵者須具備相關工作經驗並遵守安全規範。" * 5
        original = sentence + second
        self.assertLess(len(original), 480)
        self.assertGreater(listing_translation.cjk_count(original), 160)
        units = listing_translation.bounded_description_pieces(original)
        self.assertEqual("".join(units), original)
        self.assertTrue(all(listing_translation.cjk_count(unit) <= 150 for unit in units))
        self.assertGreater(len(units), 1)
        row = {"description": original}
        def translate(fields, _target, *, detail):
            return {field: "Thực hiện bảo trì thiết bị, kiểm tra chất lượng và ghi chép sản xuất."
                    for field in fields if field.text == "工作內容包含設備維護、品質檢查及生產紀錄。"}
        with patch.object(listing_translation, "local_translations", side_effect=translate):
            listing_translation.translate_listings([row], "vi")
        value = row["translation"]["fields"]["description"]
        self.assertIn("sản xuất. Thực hiện bảo trì thiết bị", value)
        self.assertIn("sản xuất. " + second, value)
        self.assertIn(second, value)
        self.assertEqual(row["translation"]["missing"], ["description"])
        self.assertEqual("".join(value[a:b] for a,b in row["translation"]["original_description_ranges"]), second)

    def test_required_preferred_and_unneeded_stay_with_their_credentials(self):
        cases = {
            '🚗 B-KÖRKORT ÄR ETT KRAV FÖR TJÄNSTEN': '🚗 Bắt buộc đối với vị trí này: bằng lái xe hạng B',
            'Observera att B-körkort är ett krav för tjänsten.': 'Lưu ý: Bắt buộc đối với vị trí này: bằng lái xe hạng B.',
            'Tidigare säljerfarenhet är meriterande, men inget krav.': 'Ưu tiên nhưng không bắt buộc: kinh nghiệm bán hàng trước đây.',
            'B-körkort är meriterande.': 'Ưu tiên: bằng lái xe hạng B.',
            'A valid category BE driving licence is required.': 'Bắt buộc: bằng lái xe hạng BE còn hiệu lực.',
            "No driver's license is required.": 'Không yêu cầu: bằng lái xe.',
            'Truckkort är meriterande.': 'Ưu tiên: chứng chỉ đào tạo vận hành xe nâng.',
            'Svenskt medborgarskap är ett krav.': 'Bắt buộc: quốc tịch Thụy Điển.',
            'Du behöver ingen tidigare erfarenhet av försäljning.': 'Không yêu cầu: kinh nghiệm bán hàng trước đây.',
            'Det är meriterande om du har erfarenhet av:': 'Kinh nghiệm được ưu tiên:',
            'Körkort för manuell bil är ett krav.': 'Bắt buộc: bằng lái xe cho xe số sàn.',
            'B-körkort och tillgång till bil är meriterande.': 'Ưu tiên: bằng lái xe hạng B và có ô tô để sử dụng.',
            'B-körkort och egen bil är ett krav.': 'Bắt buộc: bằng lái xe hạng B và ô tô riêng.',
            'Språkkunskaper i svenska i tal och skrift på lägst nivå C1 enligt Europarådets nivåskala är ett krav.':
                'Bắt buộc: khả năng nói và viết tiếng Thụy Điển từ bậc C1 trở lên theo Khung tham chiếu chung châu Âu (CEFR).',
        }
        for original, expected in cases.items():
            with self.subTest(original=original):
                row = {'source': 'new-employer-feed', 'description': original}
                listing_translation.translate_listings([row], 'vi')
                self.assertTrue(row['translation']['reviewed'])
                self.assertEqual(row['translation']['fields']['description'], expected)
                self.assertEqual(row['description'], original)
                self.assertTrue(facts_preserved(original, expected))

    def test_all_reading_languages_keep_categories_and_independent_statements(self):
        original = 'A valid category C1 driving licence is required; previous restaurant experience is preferred but not mandatory.'
        for lang in LANGUAGES:
            row = {'description': original}
            listing_translation.translate_listings([row], lang)
            t = row['translation']
            self.assertTrue(t['reviewed'], lang)
            value = t['fields'].get('description', original)
            self.assertTrue(facts_preserved(original, value), lang)
            if lang == 'en':
                self.assertEqual(original, value)
            else:
                self.assertNotIn('restaurant experience is preferred', value)
            self.assertEqual(review_status(listing_field(row, 'description'), lang), 'reviewed')
            if lang == 'vi':
                self.assertEqual(value, 'Bắt buộc: bằng lái xe hạng C1 còn hiệu lực; Ưu tiên nhưng không bắt buộc: kinh nghiệm làm việc tại nhà hàng trước đây.')

    def test_french_german_czech_qualification_strength_in_all_reading_languages(self):
        examples = (
            ('fr', 'Un permis de conduire de catégorie B est obligatoire.', 'Required: {item}', 'a category {category} driving licence', {'category': 'B'}),
            ('fr', 'Expérience en vente souhaitée mais non exigée.', 'Preferred but not required: {item}', 'sales experience', {}),
            ('fr', 'Expérience professionnelle n’est pas requise.', 'Not required: {item}', 'work experience', {}),
            ('de', 'Ein gültiger Führerschein der Klasse C1 ist erforderlich.', 'Required: {item}', 'a valid category {category} driving licence', {'category': 'C1'}),
            ('de', 'Verkaufserfahrung ist von Vorteil, aber keine Voraussetzung.', 'Preferred but not required: {item}', 'sales experience', {}),
            ('de', 'Berufserfahrung ist nicht erforderlich.', 'Not required: {item}', 'work experience', {}),
            ('cs', 'Platný řidičský průkaz skupiny B je podmínkou.', 'Required: {item}', 'a valid category {category} driving licence', {'category': 'B'}),
            ('cs', 'Předchozí praxe je výhodou, nikoli podmínkou.', 'Preferred but not required: {item}', 'previous work experience', {}),
            ('cs', 'Praxe není nutná.', 'Not required: {item}', 'work experience', {}),
        )
        from utils.site_language import ui_text
        for source, original, strength, item, values in examples:
            claim = qualification(original)
            self.assertIsNotNone(claim, original)
            self.assertEqual((claim.language, claim.message), (source, strength), original)
            for lang in LANGUAGES:
                with self.subTest(original=original, target=lang):
                    row = {'description': original}
                    listing_translation.translate_listings([row], lang)
                    result = row['translation']
                    self.assertTrue(result['reviewed'])
                    self.assertTrue(result['complete'])
                    rendered = result['fields'].get('description', original)
                    if lang == source:
                        self.assertEqual(rendered, original)
                    else:
                        punctuation = '。' if lang in ('ja', 'zh-Hans', 'zh-Hant') else '.'
                        self.assertEqual(rendered, ui_text(lang, strength, item=ui_text(lang, item, **values)) + punctuation)
                    self.assertTrue(facts_preserved(original, rendered))
        # These statements contain conditions or unknown subjects. No exact rule may
        # turn them into a blanket requirement or preference.
        for original in (
            'Le permis de conduire est obligatoire uniquement pour les déplacements.',
            'Expérience en vente appréciée si vous travaillez le week-end.',
            'Ein Führerschein ist nur für Nachtschichten erforderlich.',
            'Erfahrung mit Robotern ist von Vorteil.',
            'Praxe není nutná, pokud absolvujete školení.',
            'Zkušenosti s roboty jsou výhodou.',
        ):
            self.assertIsNone(qualification(original), original)

    def test_an_unseen_subject_can_be_finished_independently_by_either_provider(self):
        subject = 'Erfarenhet av service på robotcell 7'
        original = '🚗 Körkort B är ett krav.  ' + subject + ' är meriterande, men inget krav.'
        partial = '🚗 Bắt buộc: bằng lái xe hạng B.  Ưu tiên nhưng không bắt buộc: ' + subject + '.'
        good = 'kinh nghiệm bảo dưỡng trạm rô-bốt 7'
        row = {'description': original}
        with patch.object(listing_translation, 'translations_for', return_value={}) as cloud, \
                patch.object(listing_translation, 'local_translations', return_value={}) as local:
            listing_translation.translate_listings([row], 'vi')
            self.assertEqual(list(cloud.call_args.args[0]), [subject])
            [field] = local.call_args.args[0]
            self.assertEqual((field.text, field.kind, field.language), (subject, 'qualification_subject', 'sv'))
            t = row['translation']
            self.assertEqual(t['fields']['description'], partial)
            [(start, end)] = t['original_description_ranges']
            self.assertEqual(partial[start:end], subject)
            self.assertEqual(t['qualification_subject_languages'], {start: 'sv'})
            self.assertEqual(t['missing'], ['description'])
            self.assertFalse(t['complete'])
            for bad in ('Bắt buộc phải có ' + good, good + ' là một yêu cầu', good.replace('7', '8'), subject, ' '):
                cloud.return_value = {subject: bad}
                local.return_value = {field: bad}
                listing_translation.translate_listings([row], 'vi')
                self.assertEqual(row['translation']['fields']['description'], partial)
                self.assertFalse(row['translation']['complete'])
            local.return_value = {field: good}
            listing_translation.translate_listings([row], 'vi')
            self.assertEqual(row['translation']['fields']['description'], partial.replace(subject, good))
            cloud.return_value = {subject: good}
            local.return_value = {}
            listing_translation.translate_listings([row], 'vi')
            self.assertTrue(row['translation']['complete'])
            self.assertFalse(row['translation']['reviewed'])
            self.assertNotIn('qualification_subject_languages', row['translation'])
            self.assertEqual(row['description'], original)

    def test_conditional_and_qualified_credentials_do_not_become_blanket_requirements(self):
        cases = ('A driving licence is required only for overnight shifts.',
                 'Example of a policy that could change, e.g. A driving licence is required.',
                 'If weekend travel is necessary, a driving licence is mandatory.',
                 'Erfarenhet av analys krävs inte om du får handledning.',
                 'A licence is required; unless another driver is available.',
                 'Knowledge of mandatory reporting is preferred.',
                 'Körkort A eller B är ett krav om du arbetar kväll.',
                 'A driving licence valid only in Sweden is required.',
                 'Den som inte har B-körkort är meriterande.')
        for text in cases:
            row = {'description': text}
            listing_translation.translate_listings([row], 'vi')
            self.assertIsNone(qualification(text))
            self.assertFalse(row['translation']['complete'], text)
            self.assertEqual(row['translation']['fields'], {}, text)
        for text in ('Har B-körkort', 'B-körkort', 'A category B driving licence'):
            field = listing_field({'description': text}, 'description')
            self.assertEqual(fixed_translation(field, 'vi'), 'Bằng lái xe hạng B')
        self.assertIsNotNone(qualification('Kunskap om industrirobotar är meriterande.'))
        self.assertIsNone(fixed_translation(listing_field({'description': 'Körkort gäller bara på området'}, 'description'), 'vi'))
        row = {'description': 'Körkort krävs. Tidigare säljerfarenhet är meriterande.'}
        listing_translation.translate_listings([row], 'vi')
        self.assertEqual(row['translation']['fields']['description'],
                         'Bắt buộc: bằng lái xe. Ưu tiên: kinh nghiệm bán hàng trước đây.')

    def test_an_employers_own_language_keeps_their_qualification_wording(self):
        original = 'Knowledge of robotic control systems is strongly preferred.'
        row = {'description': original}
        with patch.object(listing_translation, 'translations_for', return_value={}) as cloud:
            listing_translation.translate_listings([row], 'en')
            self.assertFalse(list(cloud.call_args.args[0]))
        self.assertTrue(row['translation']['complete'])
        self.assertEqual(row['description'], original)
        self.assertEqual(row['translation']['fields'], {})


if __name__ == '__main__':
    unittest.main()
