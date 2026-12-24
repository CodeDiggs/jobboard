import unittest

from utils.translation_text import ListingField, fixed_translation
from utils.school_titles import school_title


def title(text, target, source='qldeducation'):
    return school_title(ListingField('title', text, None, source=source), target)


class SchoolTitleTests(unittest.TestCase):
    def test_queensland_teacher_titles_use_reviewed_parts_and_keep_the_school_name(self):
        self.assertEqual(title('Teacher - Primary, Year 1, Chatswood Hills State School', 'vi'),
                         'Giáo viên tiểu học – Lớp 1 – Chatswood Hills State School')
        self.assertEqual(title('Teacher - Secondary, Multiple Opportunities, Kirwan State High School (Townsville)', 'de'),
                         'Lehrkraft der Sekundarstufe – Mehrere Stellen – Kirwan State High School (Townsville)')
        self.assertEqual(title('Teacher - Primary, Prep-6, Leichhardt State School', 'cs'),
                         'Učitel na prvním stupni – přípravný ročník (Prep) až 6. ročník – Leichhardt State School')
        self.assertEqual(title('Teacher - Secondary, Year 7-12, Science, Bremer State High School', 'zh-Hant'),
                         '中學教師 – 7至12年級 – 科學 – Bremer State High School')
        self.assertEqual(fixed_translation(ListingField('title', 'Teacher - Primary, Year 1, Chatswood Hills State School',
                                                        None, source='qldeducation'), 'es'),
                         'Maestro de primaria – Curso 1 – Chatswood Hills State School')

    def test_reviewed_role_at_a_school(self):
        self.assertEqual(title('Cleaner - Thornton State School', 'vi'), 'Nhân viên vệ sinh – Thornton State School')

    def test_reviewed_role_with_a_code_keeps_the_code(self):
        self.assertEqual(title('Higher Level Teaching Assistant (HLTA)', 'vi', 'dfevacancies'), 'Trợ giảng bậc cao (HLTA)')
        self.assertEqual(title('Recreation Assistant NF-02', 'de', 'usajobs'), 'Assistenz für Freizeitangebote NF-02')
        self.assertEqual(title('Recreation Aid NF-01', 'vi', 'usajobs'), 'Nhân viên hỗ trợ hoạt động giải trí NF-01')
        self.assertEqual(title('Child and Youth Program Assistant CY-01/02', 'vi', 'usajobs'),
                         'Trợ lý chương trình thiếu nhi và thanh thiếu niên CY-01/02')
        for text in ('Nurse (Oncology)', 'Human Resources Specialist (MILITARY)', 'Physician (PT) - Neurology',
                     'Cook (CYS) NA-06', 'Storage Specialist NF-02', 'Nurse (PACT Outpatient)'):
            with self.subTest(text=text):
                self.assertIsNone(title(text, 'vi', 'usajobs'))

    def test_near_misses_keep_the_original(self):
        for text in (
            'Teacher - Primary, Year 2/3 (0.6), Foo State School',      # load fraction outside the vocabulary
            'Teacher - Primary, Year 5, Somewhere',                     # not a school name
            'Teacher - Primary, Year 6-2, Foo State School',            # reversed range
            'Teacher - Primary, Kindergarten - Year 2, Foo State School',
            'Teacher - Primary, Unknown Subject, Foo State School',
            'Teacher, Primary, Prep, Carole Park State School',         # different separator
            'EOI - Head of Department - Science - Stretton State College',
            'Principal (Level 3) - Glennie Heights State School',      # role not reviewed
            'Cleaner - Mountain Creek State High School (2 Positions)',
            'Area Cleaning Supervisor (within the Barnsley area)',
            'Teacher - Secondary, Multiple Opportunities, Charters Towers School of Distance Education',
            'Teacher - Primary, 5, Foo State School',                   # a bare number is not a year
        ):
            with self.subTest(text=text):
                self.assertIsNone(title(text, 'vi'))
        self.assertIsNone(title('Teacher - Primary, Year 1, Chatswood Hills State School', 'en'))


if __name__ == '__main__':
    unittest.main()
