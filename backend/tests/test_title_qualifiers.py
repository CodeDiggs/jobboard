import unittest

from utils.translation_text import fixed_translation, listing_field


def title(text, target, source='usajobs'):
    return fixed_translation(listing_field({'title': text, 'source': source}, 'title'), target)


class TitleQualifierTests(unittest.TestCase):
    def test_reviewed_role_with_reviewed_specialty(self):
        self.assertEqual(title('Medical Support Assistant (Office Automation)', 'vi'),
                         'Trợ lý hành chính y tế (tin học văn phòng)')
        self.assertEqual(title('Physician - Primary Care', 'vi'), 'Bác sĩ · chăm sóc ban đầu')
        self.assertEqual(title('Physician (Primary Care)', 'ja'), '医師（プライマリケア）')
        self.assertEqual(title('Clinical Pharmacist - Outpatient', 'fr'), title('Clinical Pharmacist', 'fr') + ' · soins ambulatoires')
        self.assertEqual(title('Teaching Assistant - EYFS', 'vi', 'dfevacancies'), 'Trợ giảng · bậc mầm non (EYFS)')

    def test_a_statute_name_keeps_its_published_spelling(self):
        self.assertEqual(title('AIRCRAFT MECHANIC (TITLE 32)', 'vi'), 'Thợ bảo dưỡng và sửa chữa máy bay (TITLE 32)')

    def test_english_titles_are_left_to_the_english_path(self):
        # As with a role followed by a code, nothing is rewritten for English readers.
        self.assertIsNone(title('Physician - Primary Care', 'en'))

    def test_near_misses_keep_the_original(self):
        for text in ('Physician - Cardiology', 'Nurse (Oncology)', 'Physician - Primary Care - Dallas',
                     'Unknown Role (Primary Care)', 'Physician (Primary Care) (Office Automation)',
                     'Physician (Primary Care', 'Human Resources Specialist (MILITARY)', 'Physician - '):
            with self.subTest(text=text):
                self.assertIsNone(title(text, 'vi'))
