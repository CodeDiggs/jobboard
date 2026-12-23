import unittest

from utils.offline_translation import HAN_ONLY
from utils.translation_text import REPETITION, ListingField, keeps_hiring_meaning, title_parts


class TitleMarkerTranslationTests(unittest.TestCase):
    def test_inner_gender_marker_moves_to_the_end_unchanged(self):
        field = ListingField('title', 'Volljurist*in (w/m/d) im Justitiariat der FernUniversität in Hagen', 'de')
        self.assertEqual(title_parts(field, 'fr'),
                         ('Volljurist*in im Justitiariat der FernUniversität in Hagen', ' (w/m/d)'))

    def test_trailing_marker_is_still_kept_verbatim(self):
        field = ListingField('title', 'Rechnungsprüfer/in für den Bereich Verwaltung (m/w/d)', 'de')
        self.assertEqual(title_parts(field, 'zh-Hans'),
                         ('Rechnungsprüfer/in für den Bereich Verwaltung', ' (m/w/d)'))

    def test_unbracketed_czech_marker_uses_the_reviewed_label(self):
        field = ListingField('title', 'Finanční účetní M/Ž', 'cs')
        self.assertEqual(title_parts(field, 'fr'), ('Finanční účetní', ' (H/F)'))
        self.assertEqual(title_parts(field, 'zh-Hans'), ('Finanční účetní', ' (男/女)'))

    def test_han_only_headings_exclude_kana(self):
        self.assertTrue(HAN_ONLY.fullmatch('大夜洗地'))
        self.assertTrue(HAN_ONLY.fullmatch('支援大夜(1224小徵)'))
        self.assertFalse(HAN_ONLY.fullmatch('看護師・パート'))
        self.assertFalse(HAN_ONLY.fullmatch('Cleaner'))

    def test_wanted_in_place_must_keep_recruitment_meaning(self):
        source = 'Multi-organ transplant surgeon wanted in Abu Dhabi'
        self.assertFalse(keeps_hiring_meaning(source, 'Bác sĩ phẫu thuật cấy ghép đa cơ quan bị truy nã ở Abu Dhabi', 'vi'))
        self.assertTrue(keeps_hiring_meaning(source, 'Tuyển bác sĩ phẫu thuật cấy ghép đa cơ quan tại Abu Dhabi', 'vi'))

    def test_degenerate_transliteration_is_detected(self):
        found = [m[0] for m in REPETITION.finditer('早期儿童教育助理,维拉杰马基托托托托托德托科托科托科')]
        self.assertEqual(found, ['托托托托托', '托科托科托科'])
        for normal in ('谢谢', 'Clerk III', 'Senior Senior', '康图拉康图拉维利纳'):
            self.assertIsNone(REPETITION.search(normal))


if __name__ == '__main__':
    unittest.main()
