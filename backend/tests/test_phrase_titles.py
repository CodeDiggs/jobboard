import unittest
from unittest.mock import patch

from app import create_app
from utils import listing_translation


class PhraseTitleTests(unittest.TestCase):
    def show(self, source, title, target):
        app = create_app({'TESTING': True, 'MACHINE_TRANSLATED_TITLES': False, 'LOCAL_TRANSLATION_ENABLED': False,
                          'PUBLIC_TRANSLATION_CACHE_PATH': None, 'SQLALCHEMY_DATABASE_URI': 'sqlite://'})
        rows = [{'id': 1, 'source': source, 'title': title, 'salary_text': '', 'description': ''}]
        with app.app_context(), patch.object(listing_translation, 'translations_for', side_effect=lambda texts, target: {}):
            listing_translation.translate_listings(rows, target)
        return rows[0]['translation']

    def test_japanese_fixed_term_post_keeps_department_original(self):
        title = '任期付職員の募集（経済局漁業室（経済安全保障分野：専門職相当））'
        for target, head in (('en', 'Fixed-term civil service post'), ('vi', 'Vị trí công chức có thời hạn'),
                             ('de', 'Befristete Stelle im öffentlichen Dienst')):
            with self.subTest(target=target):
                translation = self.show('jinji', title, target)
                shown = translation['fields']['title']
                self.assertTrue(shown.startswith(head + ' · （経済局'))
                start, end = translation['original_title_range']
                self.assertEqual(shown[start:end], '（経済局漁業室（経済安全保障分野：専門職相当））')
        mofa = self.show('jinji', '特定任期付外務省職員の募集（欧州局日露経済室（制裁に関する法務分野））', 'en')
        self.assertTrue(mofa['fields']['title'].startswith('Fixed-term specialist post, Ministry of Foreign Affairs of Japan · '))
        self.assertNotIn('title', self.show('jinji', title, 'ja')['fields'])

    def test_queensland_teacher_stage(self):
        cases = (('Teacher, Primary, Multiple Opportunities, Newtown State School', 'vi', 'Giáo viên tiểu học · Multiple Opportunities, Newtown State School'),
                 ('Teacher - Secondary, Year 7-12, Mathematics/Science, Sandgate District State High School', 'fr',
                  'Enseignant(e) du secondaire · Year 7-12, Mathematics/Science, Sandgate District State High School'),
                 ('Teacher - Primary/Secondary, Prep-Year 12, District Relieving Teacher (DRT)', 'zh-Hant',
                  '教師 · Primary/Secondary, Prep-Year 12, District Relieving Teacher (DRT)'))
        for title, target, expected in cases:
            with self.subTest(title=title):
                self.assertEqual(self.show('qldeducation', title, target)['fields']['title'], expected)
        self.assertNotIn('title', self.show('qldeducation', 'Teacher, Primary, Multiple Opportunities, Newtown State School', 'en')['fields'])

    def test_swedish_driver_adverts_are_reviewed_whole(self):
        translation = self.show('platsbanken', 'CE-chaufförer sökes för sommarjobb 2027 – natt i Nyköping!', 'vi')
        self.assertEqual(translation['fields']['title'], 'Tài xế có bằng lái hạng CE · Công việc mùa hè 2027 · Ca đêm · Nyköping')
        self.assertTrue(translation['reviewed'])
        self.assertEqual(self.show('platsbanken', 'CE-chaufför – nattjobb i Märsta – Heltid', 'en')['fields']['title'],
                         'Driver with a category CE licence · Night shift · Full-time · Märsta')
        self.assertNotIn('title', self.show('platsbanken', 'CE-chaufförer sökes – ta ratten i sommar! Sommarjobb i Mjölby',
                                            'vi')['fields'])
