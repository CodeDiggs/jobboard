"""Titles that have reviewed wording on the live site must keep it.

A new reviewed occupation that shares a spelling with an existing one makes
both ambiguous, and the title falls back to the original (Dec 23: batch 5
did this to "Účetní", "清潔人員" and "Pracovník úklidu").
These are the most-used live reviewed titles from the saved sample.
"""
import unittest

from utils.translation_text import fixed_translation, listing_field

LANGUAGES = ("en", "cs", "de", "es", "fr", "ms", "vi", "ja", "zh-Hans", "zh-Hant")
LIVE_REVIEWED = (
    ('taiwanjobs', '家庭照顧服務員'),
    ('dfevacancies', 'Teaching Assistant'),
    ('taiwanjobs', '照顧服務員'),
    ('taiwanjobs', '家庭幫傭'),
    ('dfevacancies', 'Learning Support Assistant'),
    ('dfevacancies', 'Class Teacher'),
    ('uradprace', 'Dělníci v oblasti výstavby a údržby budov'),
    ('dfevacancies', 'Midday Supervisor'),
    ('dfevacancies', 'Cover Supervisor'),
    ('dfevacancies', 'Exam Invigilator'),
    ('dfevacancies', 'Headteacher'),
    ('dfevacancies', 'Teacher of English'),
    ('dfevacancies', 'Head of Year'),
    ('dfevacancies', 'Teacher of Maths'),
    ('dfevacancies', 'Higher Level Teaching Assistant'),
    ('usajobs', 'Motor Vehicle Operator'),
    ('dfevacancies', 'Cleaner'),
    ('usajobs', 'Accountant'),
    ('platsbanken', 'Arbetsledare'),
    ('uradprace', 'Dělníci v oblasti výstavby budov'),
    ('uradprace', 'Svářeči'),
    ('uradprace', 'Všeobecní administrativní pracovníci'),
    ('dfevacancies', 'English Teacher'),
    ('dfevacancies', 'Attendance Officer'),
    ('dfevacancies', 'Science Technician'),
    ('dfevacancies', 'Level 3 Teaching Assistant'),
    ('usajobs', 'Cook'),
    ('usajobs', 'Contract Specialist'),
    ('usajobs', 'Budget Analyst'),
    ('werkennl', 'Penitentiair Inrichtingswerker'),
    ('uradprace', 'Skladníci, obsluha manipulačních vozíků'),
    ('dfevacancies', 'Administration Assistant'),
    ('dfevacancies', 'Teacher of Science'),
    ('dfevacancies', 'Teacher of Mathematics'),
    ('dfevacancies', 'Deputy Headteacher'),
    ('dfevacancies', 'Teaching Assistant Level 3'),
    ('dfevacancies', 'Receptionist'),
    ('dfevacancies', 'Level 2 Teaching Assistant'),
    ('usajobs', 'Supply Technician'),
    ('usajobs', 'Maintenance Worker'),
    ('uradprace', 'Účetní'),
    ('taiwanjobs', '清潔人員'),
    ('uradprace', 'Číšník/servírka'),
    ('uradprace', 'Pracovník úklidu (m/ž)'),
)


class LiveReviewedTitleTests(unittest.TestCase):
    def test_live_reviewed_titles_keep_their_wording(self):
        for source, title in LIVE_REVIEWED:
            field = listing_field({"title": title, "source": source}, "title")
            for language in LANGUAGES:
                if language == field.language:
                    continue
                with self.subTest(title=title, language=language):
                    self.assertTrue(fixed_translation(field, language))


if __name__ == "__main__":
    unittest.main()
