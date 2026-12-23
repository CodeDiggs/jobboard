import unittest
from unittest.mock import patch

from app import create_app
from utils import listing_translation


class TitleMachineTranslationSwitchTests(unittest.TestCase):
    def rows(self):
        return [{'id': 1, 'source': 'local', 'title': 'Senior widget wrangler', 'salary_text': '',
                 'description': 'We build widgets.'}]

    def translate(self, enabled):
        app = create_app({'TESTING': True, 'MACHINE_TRANSLATED_TITLES': enabled, 'LOCAL_TRANSLATION_ENABLED': False,
                          'PUBLIC_TRANSLATION_CACHE_PATH': None, 'SQLALCHEMY_DATABASE_URI': 'sqlite://'})
        seen = []

        def cloud(texts, target):
            seen.extend(texts)
            return {text: 'MT:' + text for text in texts}

        with app.app_context(), patch.object(listing_translation, 'translations_for', side_effect=cloud):
            rows = self.rows()
            listing_translation.translate_listings(rows, 'vi')
        return rows[0], seen

    def test_switched_off_titles_are_never_sent_or_shown(self):
        row, seen = self.translate(False)
        self.assertNotIn('Senior widget wrangler', seen)
        self.assertNotIn('title', row['translation']['fields'])
        self.assertIn('title', row['translation']['missing'])

    def test_switched_on_titles_use_the_model(self):
        row, seen = self.translate(True)
        self.assertIn('Senior widget wrangler', seen)

    def test_production_default_is_off(self):
        app = create_app({'SQLALCHEMY_DATABASE_URI': 'sqlite://'})
        self.assertFalse(app.config['MACHINE_TRANSLATED_TITLES'])
