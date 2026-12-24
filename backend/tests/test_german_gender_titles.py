import unittest

from utils.translation_text import fixed_translation, listing_field


def title(text, target, source='karrierenrw'):
    return fixed_translation(listing_field({'title': text, 'source': source}, 'title'), target)


class GermanGenderTitleTests(unittest.TestCase):
    def test_marker_inside_the_word_reuses_the_reviewed_occupation(self):
        self.assertEqual(title('Erzieher*in', 'vi'), 'Nhân viên giáo dục trẻ em')
        self.assertEqual(title('Erzieher/in', 'en'), 'Educator')
        self.assertEqual(title('Elektriker:in', 'fr'), 'Électricien')
        self.assertEqual(title('Elektriker_in', 'vi'), 'Thợ điện')
        self.assertEqual(title('Notfallsanitäter/-in (m/w/d)', 'vi'), 'Nhân viên cấp cứu y tế (m/w/d)')
        self.assertEqual(title('Hausmeister*in (m/w/d)', 'en'), 'Building caretaker (m/w/d)')

    def test_both_forms_must_name_the_same_reviewed_occupation(self):
        self.assertEqual(title('Richter / Richterin', 'vi'), 'Thẩm phán')
        self.assertEqual(title('Ärztin / Arzt', 'ja'), '医師')
        self.assertEqual(title('Bauingenieurin/Bauingenieur', 'en'), 'Civil engineer')

    def test_german_readers_see_the_published_title(self):
        for text in ('Erzieher*in', 'Richter / Richterin', 'Notfallsanitäter/-in (m/w/d)'):
            with self.subTest(text=text):
                self.assertEqual(title(text, 'de'), text)

    def test_near_misses_keep_the_original(self):
        for text in ('Notfallsanitäter:innen', 'Mitarbeiter*in', 'Ärztin / Richter', 'Richter / Richter',
                     'Erzieher*in / Heilerziehungspfleger*in', 'Ausbildung: Notfallsanitäter/-in (m/w/d)',
                     'Erzieher*in im Ganztag', 'Admin/in', 'Teacher/in'):
            with self.subTest(text=text):
                self.assertIsNone(title(text, 'vi'))
