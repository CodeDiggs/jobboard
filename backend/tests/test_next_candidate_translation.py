import unittest

from utils.translation_text import ListingField, eeas_local_agent_title, keeps_person_role

JORDAN = ('BUDGET AND ACCOUNTS OFFICER LOCAL AGENT GROUP I JOB POSITION NUMBER 231201– '
          'FINANCE AND CONTRACTS AND AUDIT SECTION')


class NextCandidateTranslationTests(unittest.TestCase):
    def test_long_eeas_local_agent_form_uses_reviewed_role_unit_and_number(self):
        field = ListingField('title', JORDAN, 'en', source='eeasjo')
        self.assertEqual(
            eeas_local_agent_title(field, 'vi'),
            'Chuyên viên ngân sách và kế toán – Nhân viên địa phương, nhóm I · '
            'Ban Tài chính, Hợp đồng và Kiểm toán · Mã vị trí 231201')
        self.assertEqual(eeas_local_agent_title(field, 'en'), JORDAN)

    def test_unknown_unit_or_role_keeps_the_original(self):
        unknown_unit = JORDAN.replace('FINANCE AND CONTRACTS AND AUDIT', 'PRESS')
        unknown_role = JORDAN.replace('BUDGET AND ACCOUNTS OFFICER', 'CHAUFFEUR MECHANIC')
        for text in (unknown_unit, unknown_role):
            self.assertIsNone(eeas_local_agent_title(ListingField('title', text, 'en', source='eeasjo'), 'vi'))

    def test_short_form_is_unchanged(self):
        field = ListingField('title', 'Secretary - LOCAL AGENT GROUP III', 'en', source='eeasmd')
        self.assertEqual(eeas_local_agent_title(field, 'vi'), 'Thư ký – Nhân viên địa phương, nhóm III')

    def test_malay_title_must_keep_the_person(self):
        self.assertFalse(keeps_person_role('Communications Intern', 'Latihan Komunikasi', 'ms'))
        self.assertFalse(keeps_person_role('Supervisory Educational Technician',
                                           'Penyeliaan Teknologi Pendidikan', 'ms'))
        self.assertTrue(keeps_person_role('Aviation Safety Inspector', 'Inspektor Keselamatan Penerbangan', 'ms'))
        self.assertTrue(keeps_person_role('Teacher', 'Cikgu', 'ms'))
        self.assertTrue(keeps_person_role('Communications Intern', 'Latihan Komunikasi', 'vi'))


if __name__ == '__main__':
    unittest.main()
