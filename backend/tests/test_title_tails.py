import unittest
from unittest.mock import patch

from app import create_app
from utils import listing_translation


class TitleTailTests(unittest.TestCase):
    def show(self, source, title, target):
        app = create_app({'TESTING': True, 'MACHINE_TRANSLATED_TITLES': False, 'LOCAL_TRANSLATION_ENABLED': False,
                          'PUBLIC_TRANSLATION_CACHE_PATH': None, 'SQLALCHEMY_DATABASE_URI': 'sqlite://'})
        rows = [{'id': 1, 'source': source, 'title': title, 'salary_text': '', 'description': ''}]
        with app.app_context(), patch.object(listing_translation, 'translations_for', side_effect=lambda texts, target: {}):
            listing_translation.translate_listings(rows, target)
        return rows[0]['translation']

    def test_reviewed_role_is_shown_and_tail_kept_original_in_several_languages(self):
        for target, role in (('vi', 'Nhân viên kho'), ('en', 'Warehouse worker'), ('de', 'Lagerarbeiter'), ('ja', '倉庫作業員')):
            with self.subTest(target=target):
                translation = self.show('uradprace', 'Skladník - expedice', target)
                title = translation['fields']['title']
                self.assertEqual(title, f'{role} · expedice')
                start, end = translation['original_title_range']
                self.assertEqual(title[start:end], 'expedice')
                self.assertIn('title', translation['missing'])
                self.assertFalse(translation['reviewed'])

    def test_cjk_bracket_without_space_splits(self):
        title = self.show('taiwanjobs', '接待人員(大全聯內湖店)', 'en')['fields']['title']
        self.assertEqual(title, 'Receptionist · (大全聯內湖店)')

    def test_employment_condition_in_tail_keeps_whole_title_original(self):
        for source, title in (('dfevacancies', 'Kitchen Assistant (Fixed Term until July 2027)'),
                              ('taiwanjobs', '服務員(正職)文山區'),
                              ('dfevacancies', 'Teaching Assistant - 19.50 hours per week')):
            with self.subTest(title=title):
                self.assertNotIn('title', self.show(source, title, 'en')['fields'])

    def test_level_word_in_tail_keeps_whole_title_original(self):
        for source, title in (('usajobs', 'Nurse (Nurse Manager)'),
                              ('usajobs', 'Registered Nurse - Assistant Nurse Manager (SICU/PACU)'),
                              ('usajobs', 'Physician (Traumatic Brain Injury Program Director)'),
                              ('karrierenrw', 'Sozialarbeiter/in (m/w/d) als Einrichtungsleitung im Bereich der Unterbringung'),
                              ('platsbanken', 'Elmontör / Teamledare med ansvar för arbetsinstruktioner')):
            with self.subTest(title=title):
                self.assertNotIn('title', self.show(source, title, 'vi')['fields'])

    def test_second_occupation_in_tail_keeps_whole_title_original(self):
        self.assertNotIn('title', self.show('uradprace', 'zdravotní sestra - administrativní pracovník (m/ž)', 'en')['fields'])

    def test_ambiguous_roles_are_not_split(self):
        for source, title in (('karrierenrw', 'Prüfer*in (w/m/d) für ortsveränderliche elektrische Betriebsmittel'),
                              ('karrierenrw', 'Administrator / Administratorin Cloudinfrastruktur & Applikationsbetrieb'),
                              ('uradprace', 'Ošetřovatel / ošetřovatelka - noční směny')):
            with self.subTest(title=title):
                self.assertNotIn('title', self.show(source, title, 'vi')['fields'])

    def test_spaced_feminine_ending_is_part_of_the_role(self):
        # A piano teacher is not a classroom teacher (live sample, Dec 24).
        self.assertNotIn('title', self.show('choisirpublic', 'Enseignant (e) de Piano - h/f - Mairie de MONTESSON', 'en')['fields'])

    def test_no_split_inside_a_word(self):
        self.assertNotIn('title', self.show('werkennl', 'Stagiair(e) Media & Communicatie', 'en')['fields'])

    def test_reviewed_whole_title_is_unchanged(self):
        translation = self.show('usajobs', 'Registered Nurse', 'vi')
        self.assertTrue(translation['reviewed'])
        self.assertNotIn('original_title_range', translation)
