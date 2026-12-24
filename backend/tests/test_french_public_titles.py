import unittest

from utils.translation_text import fixed_translation, listing_field


def show(title, target, source='choisirpublic'):
    return fixed_translation(listing_field({'title': title, 'source': source}, 'title'), target)


class FrenchPublicTitleTests(unittest.TestCase):
    def test_grade_code_stays_as_published_after_the_reviewed_role(self):
        self.assertEqual(show('AIDE SOIGNANT 1C/33', 'en'), 'Assistant nurse · 1C/33')
        self.assertEqual(show('MEDECIN RADIOLOGUE 5B/14', 'vi'), 'Bác sĩ chẩn đoán hình ảnh · 5B/14')
        self.assertEqual(show('MEDECIN SPECIALISTE DE MEDECINE DE PREVENTION 5B/14', 'ja'), '産業医 · 5B/14')

    def test_unbracketed_h_f_reads_as_the_reviewed_label(self):
        self.assertEqual(show('Aide-soignant H/F', 'en'), 'Assistant nurse (male/female)')
        self.assertEqual(show('Médecin radiologue F/H', 'cs'), 'Radiolog/radioložka (muži/ženy)')

    def test_unknown_role_with_a_grade_code_stays_original(self):
        self.assertIsNone(show('CHEF DE SECTION GESTION DU PATRIMOINE 5B/14', 'en'))

    def test_grade_code_is_only_read_on_french_titles(self):
        self.assertIsNone(show('Radiologist 5B/14', 'vi', source='usajobs'))
