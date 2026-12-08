import unittest

from flask import Flask

from utils.listing_translation import translate_listings
from utils.site_language import LANGUAGES
from utils.translation_constraints import constrained_text
from utils.translation_text import ListingField, facts_preserved


class EmploymentTermsTests(unittest.TestCase):
    def test_swedish_titles_share_the_card_and_detail_translation(self):
        app = Flask(__name__)
        app.config.update(LOCAL_TRANSLATION_ENABLED=False)
        cases = [
            ('Grundskollärare i hem- och konsumentkunskap till Solängsskolan',
             'Giáo viên môn Kinh tế gia đình và tiêu dùng ở bậc phổ thông bắt buộc · Solängsskolan'),
            ('Lärare Hem- och Konsumentkunskap', 'Giáo viên môn Kinh tế gia đình và tiêu dùng'),
            ('Sektionschef Transport och Utlastning med ansvar för infrastruktur',
             'Trưởng bộ phận vận tải và bốc xếp hàng xuất, phụ trách hạ tầng'),
            ('Sektionschef Logistik och Planering', 'Trưởng bộ phận logistics và lập kế hoạch'),
            ('Sektionschef', 'Trưởng bộ phận')]
        with app.app_context():
            for source, vietnamese in cases:
                for lang in LANGUAGES:
                    row = {'title': source}
                    translate_listings([row], lang, summary=True)
                    self.assertTrue(row['translation']['complete'], (source, lang))
                    heading = row['translation']['fields']['title']
                    if lang == 'vi':
                        self.assertEqual(heading, vietnamese)
                    translate_listings([row], lang)
                    self.assertEqual(row['translation']['fields']['title'], heading)
                    self.assertEqual(row['title'], source)

    def test_workload_and_contract_conditions(self):
        field = ListingField('description', 'Anställningen är en tillsvidareanställning på 60%.', 'sv')
        for lang in LANGUAGES:
            plan = constrained_text(field, lang)
            self.assertTrue(plan.entirely_known)
            self.assertIn('60%', plan.restore(plan.text))
        field = field._replace(text='Om behörighet saknas kan anställningen komma att tidsbegränsas.')
        self.assertEqual(constrained_text(field, 'vi').restore('XQZ0.'),
                         'Nếu bạn chưa đáp ứng yêu cầu về chuyên môn, hợp đồng lao động có thể có thời hạn.')
        self.assertIsNone(constrained_text(field._replace(text='Tjänsten är inte en tillsvidareanställning på 60%.'), 'vi'))
        multi = field._replace(kind='title', text='Lärare i hem- och konsumentkunskap och/eller bild')
        self.assertFalse(constrained_text(multi, 'vi').entirely_known)
        self.assertIn('och/eller bild', constrained_text(multi, 'vi').text)

    def test_qualifications_attach_to_the_correct_role_and_contract(self):
        examples = [
            ('Trygg och engagerad lärare i hem- och konsumentkunskap för årskurs 7–9',
             ('từ lớp 7 đến lớp 9', 'tự tin trong công việc', 'tận tâm với nghề')),
            ('Lärarlegitimation och behörighet att undervisa i kemi i årskurs 4–6',
             ('chứng chỉ hành nghề giáo viên', 'từ lớp 4 đến lớp 6')),
            ('Anställningen är en tillsvidareanställning på 75% under förutsättning att du uppfyller behörighetskraven.',
             ('75%', 'không xác định thời hạn', 'với điều kiện')),
        ]
        for source, parts in examples:
            for lang in LANGUAGES:
                plan = constrained_text(ListingField('description', source, 'sv'), lang)
                self.assertTrue(plan.entirely_known, (source, lang))
                if lang == 'vi':
                    for part in parts:
                        self.assertIn(part, plan.restore(plan.text).lower())

    def test_applications_registry_and_department_terms_have_distinct_scopes(self):
        for source, parts in [
            ('Välkommen med din ansökan redan idag!', ('ứng tuyển ngay hôm nay',)),
            ('Välkommen med er ansökan!', ('ứng tuyển',)),
            ('Belastnings- och misstankeregister', ('án tích', 'người bị tình nghi')),
            ('Interna transporter och utlastning', ('vận chuyển nội bộ và bốc xếp hàng xuất',)),
        ]:
            for lang in LANGUAGES:
                plan = constrained_text(ListingField('description', source, 'sv'), lang)
                self.assertTrue(plan.entirely_known, (source, lang))
                if lang == 'vi':
                    for part in parts:
                        self.assertIn(part, plan.restore(plan.text))
        self.assertIsNone(constrained_text(ListingField('description', 'Välkommen med din ansökan om bygglov.', 'sv'), 'vi'))

    def test_bare_addresses_and_shared_industry_suffix(self):
        field = ListingField('description', 'www.example.org, www.fabrik.se, Fabrik Company Video', 'sv')
        plan = constrained_text(field, 'vi')
        self.assertTrue(plan.entirely_known)
        self.assertEqual(plan.restore(plan.text), 'www.example.org, www.fabrik.se, Video giới thiệu công ty Fabrik')
        self.assertFalse(facts_preserved('See www.fabrik.se', 'Xem www.fabrik.com'))
        self.assertFalse(facts_preserved('See www.fabrik.se', 'Xem trang web'))
        sectors = field._replace(text='kullager-, transport- och tillverkningsindustrin')
        self.assertEqual(constrained_text(sectors, 'vi').restore('XQZ0'),
                         'ngành sản xuất vòng bi, ngành vận tải và ngành sản xuất chế tạo')

    def test_record_checks_preserve_modality_and_contact_spelling(self):
        required = 'Utdrag ur Polismyndighetens belastnings- och misstankeregister skall uppvisas innan anställning.'
        field = ListingField('description', required, 'sv')
        plan = constrained_text(field, 'vi')
        self.assertTrue(plan.entirely_known)
        self.assertIn('Trước khi nhận việc, bạn phải xuất trình', plan.restore(plan.text))
        optional = constrained_text(field._replace(text=required.replace('skall', 'kan')), 'vi')
        self.assertFalse(optional.entirely_known)
        self.assertNotIn('phải', ' '.join(optional.replacements))
        name = constrained_text(field._replace(text='Kontakta HR-specialist Björn Åström för information.'), 'vi')
        self.assertEqual(name.literal_slots, (('XQZ0', 'Björn Åström'),))

    def test_exchanging_a_pay_supplement_retains_the_kind_of_leave(self):
        cases = [
            ('Möjlighet att byta ut semesterdagstillägg mot lediga dagar', 'ngày nghỉ', False),
            ('Möjlighet till utbyte av semesterdagstillägg mot extra betald ledighet', 'thời gian nghỉ thêm có hưởng lương', True),
            ('Växla ditt semestertillägg mot fler semesterdagar', 'ngày phép năm bổ sung', False),
        ]
        for source, leave, paid in cases:
            for target in LANGUAGES:
                plan = constrained_text(ListingField('description', source, 'sv'), target)
                self.assertTrue(plan.entirely_known)
                value = plan.restore(plan.text)
                if target == 'vi':
                    self.assertIn('khoản tiền trả thêm', value)
                    self.assertIn(leave, value)
                    self.assertEqual('có hưởng lương' in value, paid)
        for source in ('Byta semesterdagar mot pengar', 'Växla semestertillägg mot tre lediga dagar'):
            self.assertIsNone(constrained_text(ListingField('description', source, 'sv'), 'vi'))
        conditional = ListingField('description', 'Möjlighet att växla semesterdagstillägg mot fler semesterdagar om verksamheten tillåter.', 'sv')
        self.assertIn('om verksamheten tillåter', constrained_text(conditional, 'vi').text)

    def test_protected_contact_instructions_keep_the_recipient_and_do_not_add_a_name(self):
        named = 'För dig med skyddade personuppgifter hänvisar vi till HR-specialist Åsa Björk för mer information om hur du ansöker.'
        unnamed = 'Om du har skyddade personuppgifter ber vi dig att kontakta den kontaktpersonen som finns angiven i annonsen.'
        for target in LANGUAGES:
            for source in (named, unnamed):
                plan = constrained_text(ListingField('description', source, 'sv'), target)
                self.assertTrue(plan.entirely_known)
                self.assertEqual('Åsa Björk' in plan.restore(plan.text), source == named)
        different = ListingField('description', 'Om du har skyddade personuppgifter ska du inte använda formuläret.', 'sv')
        self.assertIsNone(constrained_text(different, 'vi'))

    def test_grade_ranges_dates_and_employer_figures_are_typed_separately(self):
        field = ListingField('description', 'årskurs 4-6', 'sv')
        self.assertEqual(constrained_text(field, 'ja').restore('XQZ0'), '第4学年から第6学年')
        self.assertIsNone(constrained_text(field._replace(text='Version 4-6.'), 'ja'))
        self.assertIsNone(constrained_text(field._replace(text='årskurs 9-4'), 'ja'))
        field = field._replace(text='Sista ansökningsdag är 2028-02-29.')
        self.assertEqual(constrained_text(field, 'ja').replacements, ('2028年2月29日',))
        self.assertIsNone(constrained_text(field._replace(text='Sista ansökningsdag är 2027-02-29.'), 'ja'))
        for src, expected in [('2 700 anställda', '従業員2,700人'), ('1,5 miljoner euro', '1,500,000')]:
            value = constrained_text(field._replace(text=src), 'ja').restore('XQZ0')
            self.assertIn(expected, value)
        for src in ['5 miljoner kronor', '-5 miljoner euro', 'Modellnummer 2028-02-29']:
            self.assertIsNone(constrained_text(field._replace(text=src), 'ja'))
