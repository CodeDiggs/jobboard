import unittest

from flask import Flask

from utils.listing_translation import translate_listings
from utils.site_language import LANGUAGES
from utils.translation_text import ListingField, czech_occupation_title, taiwan_structured_title


class QualifiedRoleTests(unittest.TestCase):
    def test_original_role_and_qualifiers_travel_together(self):
        examples = [
            ('uradprace', 'Opravář silničních motorových vozidel - autoelektrikář/diagnostik/autotronik M/Ž',
             ('Thợ điện ô tô', 'Kỹ thuật viên chẩn đoán ô tô', 'Kỹ thuật viên cơ điện tử ô tô', 'nam/nữ')),
            ('uradprace', 'Všeobecná sestra (m/ž)', ('nam/nữ',)),
            ('uradprace', 'Pracovnice/k úklidu kanceláří – pro ID/OZZ', ('Nhân viên vệ sinh văn phòng', 'Dành cho', 'ID/OZZ')),
            ('uradprace', 'Pracovník úklidu kanceláří m/ž přednostně pro OZZ', ('Ưu tiên', 'OZZ', 'nam/nữ')),
            ('uradprace', 'Pracovník úklidu kanceláří pouze pro OZP', ('Chỉ dành cho', 'OZP')),
            ('taiwanjobs', '小型辦公室清潔', ('Nhân viên vệ sinh văn phòng nhỏ',)),
            ('taiwanjobs', '大型辦公室清潔員', ('Nhân viên vệ sinh văn phòng lớn',)),
            ('taiwanjobs', '《12/10艋舺站小徵》打蠟技術員', ('đánh bóng bằng sáp', '12/10', 'Bangka')),
            ('taiwanjobs', '打蠟技術員（12/22徵才）', ('đánh bóng bằng sáp', '12/22')),
        ]
        app = Flask(__name__)
        app.config['LOCAL_TRANSLATION_ENABLED'] = False
        with app.app_context():
            for source, title, expected in examples:
                for lang in LANGUAGES:
                    row = {'source': source, 'title': title}
                    translate_listings([row], lang, summary=True)
                    self.assertTrue(row['translation']['complete'], (source, title, lang))
                    heading = row['translation']['fields'].get('title', row['title'])
                    if lang == 'vi':
                        for part in expected:
                            self.assertIn(part, heading)
                    if lang == ('cs' if source == 'uradprace' else 'zh-Hant'):
                        self.assertEqual(heading, title)
                    translate_listings([row], lang)
                    self.assertEqual(row['translation']['fields'].get('title', row['title']), heading)
                    self.assertEqual(row['title'], title)

    def test_partial_or_ambiguous_qualifiers_do_not_acquire_a_reviewed_heading(self):
        cs = ListingField('title', '', 'cs', 'uradprace')
        for value in ('Diagnostik', 'Diagnostik (M/Ž)', 'Autotronik / neznámá odbornost M/Ž',
                      'Pracovník úklidu kanceláří – nikoli pro OZZ'):
            self.assertIsNone(czech_occupation_title(cs._replace(text=value), 'vi'), value)
        tw = ListingField('title', '', 'zh-Hant', 'taiwanjobs')
        for value in ('《02/31艋舺站小徵》打蠟技術員', '打蠟技術員(13/01徵才)',
                      '《12/10艋舺站小徵》打蠟技術員兼夜班', '小型辦公室清潔兼司機'):
            self.assertIsNone(taiwan_structured_title(tw._replace(text=value), 'vi'), value)
