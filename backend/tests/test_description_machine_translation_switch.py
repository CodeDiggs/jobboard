import unittest
from unittest.mock import patch

from app import create_app
from utils import listing_translation

FREE_TEXT = ('Du kommer att arbeta med total måleriarbeten, invändigt. '
             'Vi söker dig som är noggrann, självgående och tar ansvar för ditt arbete.')
FEDERAL = ('Hiring paths: The public\nAppointment: Permanent\nSchedule: Full-time\n'
           'Applications close 2026-12-30. See the official announcement for eligibility and duties.')


class DescriptionMachineTranslationSwitchTests(unittest.TestCase):
    def translate(self, rows, enabled):
        app = create_app({'TESTING': True, 'MACHINE_TRANSLATED_DESCRIPTIONS': enabled,
                          'LOCAL_TRANSLATION_ENABLED': False, 'PUBLIC_TRANSLATION_CACHE_PATH': None,
                          'SQLALCHEMY_DATABASE_URI': 'sqlite://'})
        seen = []

        def cloud(texts, target):
            seen.extend(texts)
            return {text: 'MT:' + text for text in texts}

        with app.app_context(), patch.object(listing_translation, 'translations_for', side_effect=cloud):
            listing_translation.translate_listings(rows, 'vi')
        return seen

    def swedish(self):
        return [{'id': 1, 'source': 'platsbanken', 'title': 'Målare', 'salary_text': '', 'description': FREE_TEXT}]

    def test_switched_off_free_text_is_never_sent_or_shown(self):
        rows = self.swedish()
        seen = self.translate(rows, False)
        self.assertFalse(any('måleriarbeten' in text for text in seen))
        translation = rows[0]['translation']
        self.assertNotIn('MT:', translation['fields'].get('description', ''))
        self.assertIn('description', translation['missing'])
        self.assertEqual(rows[0]['description'], FREE_TEXT)

    def test_switched_on_free_text_uses_the_model(self):
        seen = self.translate(self.swedish(), True)
        self.assertTrue(any('måleriarbeten' in text for text in seen))

    def test_reviewed_federal_summary_is_unchanged(self):
        on = [{'id': 2, 'source': 'usajobs', 'title': 'Program Analyst', 'salary_text': '', 'description': FEDERAL}]
        off = [dict(on[0])]
        self.translate(on, True)
        seen = self.translate(off, False)
        self.assertFalse(any('Hiring paths' in text for text in seen))
        description = off[0]['translation']['fields']['description']
        self.assertEqual(description, on[0]['translation']['fields']['description'])
        self.assertIn('Hạn nộp hồ sơ: 2026-12-30', description)
        self.assertNotIn('description', off[0]['translation']['missing'])

    def test_production_default_is_off(self):
        app = create_app({'SQLALCHEMY_DATABASE_URI': 'sqlite://'})
        self.assertFalse(app.config['MACHINE_TRANSLATED_DESCRIPTIONS'])
