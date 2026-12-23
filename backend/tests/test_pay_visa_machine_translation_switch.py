import unittest
from unittest.mock import patch

from app import create_app
from utils import listing_translation

FREE_PAY = 'Excellent remuneration package which includes travel and associated expenses'
RULE_PAY = 'CZK 40,000 – 55,000 monthly'


class PayVisaMachineTranslationSwitchTests(unittest.TestCase):
    def translate(self, rows, enabled):
        app = create_app({'TESTING': True, 'MACHINE_TRANSLATED_PAY_AND_VISA': enabled,
                          'LOCAL_TRANSLATION_ENABLED': False, 'PUBLIC_TRANSLATION_CACHE_PATH': None,
                          'SQLALCHEMY_DATABASE_URI': 'sqlite://'})
        seen = []

        def cloud(texts, target):
            seen.extend(texts)
            return {text: 'MT:' + text for text in texts}

        with app.app_context(), patch.object(listing_translation, 'translations_for', side_effect=cloud):
            listing_translation.translate_listings(rows, 'vi')
        return seen

    def rows(self):
        return [{'id': 1, 'source': 'iompublicservice', 'title': 'Electrician', 'description': '',
                 'salary_text': FREE_PAY, 'visa_type': 'Skilled Worker visa may be available'}]

    def test_switched_off_pay_and_visa_are_never_sent_or_shown(self):
        rows = self.rows()
        seen = self.translate(rows, False)
        self.assertNotIn(FREE_PAY, seen)
        self.assertNotIn('Skilled Worker visa may be available', seen)
        fields = rows[0]['translation']['fields']
        self.assertNotIn('salary_text', fields)
        self.assertNotIn('visa_type', fields)
        self.assertIn('salary_text', rows[0]['translation']['missing'])

    def test_switched_on_pay_uses_the_model(self):
        self.assertIn(FREE_PAY, self.translate(self.rows(), True))

    def test_reviewed_pay_rule_is_unchanged(self):
        on = [{'id': 2, 'source': 'uradprace', 'title': 'Skladník', 'description': '', 'salary_text': RULE_PAY}]
        off = [dict(on[0])]
        self.translate(on, True)
        seen = self.translate(off, False)
        self.assertNotIn(RULE_PAY, seen)
        self.assertEqual(off[0]['translation']['fields']['salary_text'], on[0]['translation']['fields']['salary_text'])
        self.assertNotIn('salary_text', off[0]['translation']['missing'])

    def test_production_default_is_off(self):
        app = create_app({'SQLALCHEMY_DATABASE_URI': 'sqlite://'})
        self.assertFalse(app.config['MACHINE_TRANSLATED_PAY_AND_VISA'])
