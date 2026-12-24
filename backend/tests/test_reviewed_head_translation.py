import os
import unittest
from pathlib import Path
from tempfile import gettempdir

from flask import Flask

from utils import listing_translation as listing
from utils.offline_translation import CODE_LABEL, WORD_CODE, title_case
from utils.specialist_terms import specialist_meaning_preserved
from utils.translation_text import ListingField, occupation_title


class ReviewedHeadRulesTests(unittest.TestCase):
    def test_code_labels_are_short_capital_codes_only(self):
        for label in ('(SEMH SRB)', '(T5)', '(HLTA)', 'SEND', 'EYFS', '(PTSD)'):
            self.assertTrue(CODE_LABEL.fullmatch(label), label)
        for words in ('(MILITARY)', '(RECRUITMENT & PLACEMENT)', 'Year 3', '(1:1 Support)', '(Oncology)'):
            self.assertFalse(CODE_LABEL.fullmatch(words), words)

    def test_abbreviations_that_are_english_words_are_markers_in_titles(self):
        self.assertEqual(WORD_CODE.findall('Teaching Assistant 2 (Small Specialist SEND Class)'), ['SEND'])
        self.assertEqual(WORD_CODE.findall('Senior Developer C# .NET'), ['C#', '.NET'])
        self.assertEqual(WORD_CODE.findall('Send your CV to the SEN team lead'), ['SEN'])
        self.assertEqual(WORD_CODE.findall('Teacher of PE, asp.NET'), [])

    def test_vietnamese_lead_must_not_become_leading_or_the_metal(self):
        self.assertFalse(specialist_meaning_preserved('UX Lead', 'UX dẫn đầu', 'vi'))
        self.assertFalse(specialist_meaning_preserved('Designated Safeguarding Lead', 'Chỉ định bảo vệ chì', 'vi'))
        self.assertTrue(specialist_meaning_preserved('Designated Safeguarding Lead',
                                                     'Người phụ trách bảo vệ trẻ em được chỉ định', 'vi'))

    def test_qualifier_of_a_capitals_headline_is_lowered_like_the_whole_title(self):
        self.assertEqual(title_case('(MILITARY)', 'HUMAN RESOURCES SPECIALIST (MILITARY)'), '(military)')
        self.assertEqual(title_case('(Oncology)', 'Nurse (Oncology)'), '(Oncology)')

    def test_frequent_titles_have_reviewed_wording(self):
        cases = [('家庭照顧服務員', 'taiwanjobs', 'en', 'Home care worker'),
                 ('照顧服務員', 'taiwanjobs', 'de', 'Pflege- und Betreuungskraft'),
                 ('家庭幫傭', 'taiwanjobs', 'zh-Hans', '家政服务员'),
                 ('Headteacher', 'dfevacancies', 'vi', 'Hiệu trưởng'),
                 ('Teacher of Maths', 'dfevacancies', 'cs', 'Učitel matematiky'),
                 ('Budget Analyst', 'usajobs', 'es', 'Analista presupuestario'),
                 ('Arbetsledare', 'platsbanken', 'vi', 'Tổ trưởng giám sát công việc'),
                 ('Penitentiair Inrichtingswerker', 'werkennl', 'de', 'Fachkraft im Justizvollzugsdienst'),
                 ('MAINTENANCE WORKER', 'usajobs', 'fr', 'Agent de maintenance'),
                 ('MANAGEMENT AND PROGRAM ANALYST', 'usajobs', 'vi', 'Chuyên viên phân tích quản lý và chương trình'),
                 ('Diagnostic Radiologic Technologist', 'usajobs', 'ja', '診療放射線技師')]
        for title, source, target, expected in cases:
            self.assertEqual(occupation_title(ListingField('title', title, None, source=source), target), expected)

    def test_team_lead_must_not_become_the_metal(self):
        cases = {'de': 'Kindergarten-Klasse Blei', 'es': 'Plomo de protección designado',
                 'cs': 'UX Olovo', 'fr': 'Plomb de sauvegarde désigné'}
        for target, metal in cases.items():
            self.assertFalse(specialist_meaning_preserved('Designated Safeguarding Lead', metal, target), target)
        self.assertTrue(specialist_meaning_preserved('Nursery Class Lead', 'Leitung der Kindergartenklasse', 'de'))
        self.assertTrue(specialist_meaning_preserved('Lead Abatement Inspector', 'Inspektor für Bleisanierung', 'de'))
        self.assertTrue(specialist_meaning_preserved('Lead Teacher', 'Lehrkraft, die bleiben möchte', 'de'))


@unittest.skipUnless(os.getenv('JOBBOARD_TEST_NEURAL_MODELS') == '1', 'requires pinned Mozilla model files')
class ReviewedHeadTranslationTests(unittest.TestCase):
    def translate(self, title, source, target):
        app = Flask(__name__)
        app.config.update(LOCAL_TRANSLATION_ENABLED=True, PUBLIC_TRANSLATION_CACHE_PATH=None,
                          TRANSLATION_MODEL_DIR=os.getenv('JOBBOARD_TRANSLATION_MODEL_DIR') or
                          str(Path(gettempdir()) / 'ijoboard-translation-tests'))
        row = {'id': 1, 'source': source, 'title': title}
        with app.app_context():
            listing.translate_listings([row], target)
        return row.get('translation', {}).get('fields', {}).get('title')

    def test_reviewed_role_keeps_its_wording_when_a_qualifier_follows(self):
        self.assertTrue(self.translate('Policy Officer - Fusion Energy', 'eucareers', 'cs')
                        .startswith('Pracovník pro tvorbu veřejných politik – '))
        self.assertTrue(self.translate('Policy Officer - Fusion Energy', 'eucareers', 'de')
                        .startswith('Referent für Politikgestaltung – '))
        self.assertEqual(self.translate('Policy Officer - Policy Officer - Pharmaceuticals', 'eucareers', 'cs'),
                         'Pracovník pro tvorbu veřejných politik – Léčiva')

    def test_codes_after_a_reviewed_role_are_kept(self):
        self.assertEqual(self.translate('Higher Level Teaching Assistant (SEMH SRB)', 'dfevacancies', 'de'),
                         'Unterrichtsassistenz mit erweiterten Aufgaben (SEMH SRB)')
        self.assertEqual(self.translate('Teaching Assistant - SEND', 'dfevacancies', 'es'),
                         'Auxiliar de aula – SEND')
        self.assertEqual(self.translate('Senior Developer C# .NET', 'werkennl', 'vi'),
                         'Nhà phát triển cấp cao C# .NET')
        self.assertEqual(self.translate('Learning Support Assistant (SEND Team)', 'dfevacancies', 'cs'),
                         'Asistent podpory učení (Tým SEND)')


if __name__ == '__main__':
    unittest.main()
