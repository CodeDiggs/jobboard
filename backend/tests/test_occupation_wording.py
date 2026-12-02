from pathlib import Path
from unicodedata import normalize
import unittest
from unittest.mock import Mock, patch

from flask import Flask

from utils import listing_translation, offline_translation
from utils.site_language import LANGUAGES
from utils.translation_text import facts_preserved, fixed_translation, listing_field, plausible_output


class OccupationWordingTests(unittest.TestCase):
    def test_reviewed_words_transfer_across_formatting_and_preserve_the_publishers_tags(self):
        fixtures = (
            ('uradprace', 'KUCHAŘ / KUCHAŘKA', 'Đầu bếp'),
            ('uradprace', normalize('NFD', 'RECEPČNÍ') + '  (M/Ž) (ZamK)', 'Nhân viên lễ tân  (M/Ž) (ZamK)'),
            ('uradprace', 'OBSLUHA\u00a0STROJŮ NA BALENÍ, PLNĚNÍ A ETIKETOVÁNÍ (MODK)',
             'Công nhân vận hành máy đóng gói, chiết rót và dán nhãn (MODK)'),
            ('leforem', 'mécanicien industriel (h / f / x)', 'Thợ cơ khí công nghiệp (h / f / x)'),
            ('uradprace', 'SENIOR ÚČETNÍ', 'Kế toán viên cấp cao'),
            ('leforem', 'Comptable (H/F/X)', 'Kế toán viên (H/F/X)'),
            ('uradprace', 'POMOCNÝ / Á KUCHAŘ / KA (DPČ)', 'Phụ bếp (DPČ)'),
            ('uradprace', 'Učitelé všeobecně vzdělávacích předmětů na středních školách (m/ž)',
             'Giáo viên dạy các môn văn hóa ở bậc trung học phổ thông (m/ž)'),
        )
        for source, title, expected in fixtures:
            with self.subTest(title=title):
                field = listing_field({'source': source, 'title': title}, 'title')
                self.assertEqual(fixed_translation(field, 'vi'), expected)
                self.assertTrue(facts_preserved(title, expected))
                self.assertEqual(fixed_translation(field, 'cs' if source == 'uradprace' else 'fr'), title)

    def test_hiring_phrases_preserve_the_occupation_and_punctuation(self):
        for text, expected in (
                ('Elmontör sökes!', 'Tuyển dụng: Thợ lắp thiết bị điện!'),
                ('Vi söker en undersköterska.', 'Tuyển dụng: Phụ tá điều dưỡng.'),
                ('Poste à pourvoir : Magasinier (H/F/X)', 'Tuyển dụng: Nhân viên kho (H/F/X)'),
                ('Now hiring: Senior accountant', 'Tuyển dụng: Kế toán viên cấp cao'),
                ('Elmontör sökes (heltid)', 'Tuyển dụng: Thợ lắp thiết bị điện · Toàn thời gian')):
            self.assertEqual(fixed_translation(listing_field({'title': text}, 'title'), 'vi'), expected)
        for text in ('Elmontör sökes endast vid behov', 'Ingen elmontör sökes', 'Nu söker vi inte en elmontör'):
            self.assertIsNone(fixed_translation(listing_field({'title': text}, 'title'), 'vi'))

    def test_role_alternatives_employer_scope_and_original_meaning_survive_reuse(self):
        for source, text in [('uradprace', 'Kuchař / skladník'), ('uradprace', 'ÚČETNÍ PRO MZDY'),
                             ('uradprace', 'Řidiči nákladních automobilů (včetně tahačů)'),
                             ('leforem', 'Mécanicien industriel (équipe de nuit)'),
                             ('other-publisher', 'OBSLUHA STROJŮ NA BALENÍ, PLNĚNÍ A ETIKETOVÁNÍ'),
                             ('platsbanken', 'Veteraner till städuppdrag!')]:
            self.assertIsNone(fixed_translation(listing_field({'source': source, 'title': text}, 'title'), 'vi'), text)
        scoped = {'source': 'platsbanken', 'company': 'Veterankraft AB', 'title': 'VETERANER TILL STÄDUPPDRAG!'}
        self.assertIsNone(fixed_translation(listing_field(scoped, 'title'), 'vi'))
        for title, expected in [('Phụ bếp', None), ('Pomocní kuchaři', 'Assistant cooks'), ('Pomocný kuchař', 'Assistant cook')]:
            self.assertEqual(fixed_translation(listing_field({'title': title}, 'title'), 'en'), expected)
        self.assertIsNone(fixed_translation(listing_field({'title': 'Conductor'}, 'title'), 'vi'))
        self.assertEqual(fixed_translation(listing_field({'title': 'Elmontör', 'source': 'uradprace'}, 'title'), 'vi'), 'Thợ lắp thiết bị điện')

    def test_currency_codes_may_touch_chinese_text_and_must_be_whole_latin_words(self):
        source = 'PLNĚNÍ nádob, odměna 350 PLN.'
        self.assertTrue(facts_preserved(source, 'Chiết rót vào bình, thù lao 350 PLN.'))
        self.assertTrue(facts_preserved('PLN 350', '报酬PLN 350'))
        self.assertFalse(facts_preserved(source, 'Chiết rót vào bình, thù lao 350 EUR.'))
        self.assertFalse(facts_preserved(source, 'Chiết rót vào bình, thù lao 350.'))
        source = 'SKLADNÍK/CE s řidičským průkazem C/CE'
        self.assertTrue(facts_preserved(source, 'Nhân viên kho có bằng lái hạng C/CE'))
        self.assertTrue(facts_preserved(normalize('NFD', source), 'Nhân viên kho có bằng lái hạng C/CE'))
        self.assertFalse(facts_preserved(source, 'Nhân viên kho có bằng lái hạng CE'))
        self.assertFalse(facts_preserved('Licence CE', 'Bằng lái'))
        link = 'https://example.org/SKLADNÍK/CE'
        self.assertFalse(facts_preserved(link, link.lower()))
        markup = listing_translation.protected_html(source)
        self.assertIn('SKLADNÍK/CE', markup)
        self.assertIn('<span class="notranslate">C/CE</span>', markup)

    def test_card_and_detail_share_reviewed_occupations_in_all_reading_languages(self):
        originals = [('platsbanken', 'Elmontör'), ('platsbanken', 'Undersköterska'),
                     ('platsbanken', 'Operationssjuksköterska'), ('leforem', 'commis de cuisine (H/F/X)'),
                     ('uradprace', 'Řidiči nákladních automobilů (kromě tahačů)'),
                     ('uradprace', 'Řidiči osobních a malých dodávkových automobilů (kromě taxikářů a řidičů zdravotnické dopravní služby)')]
        with Flask(__name__).app_context(), patch.object(listing_translation, 'translations_for', return_value={}) as cloud, \
                patch.object(listing_translation, 'local_translations', return_value={}) as local:
            for lang in LANGUAGES:
                for source, title in originals:
                    summary, detail = ({'title': title, 'source': source} for _ in range(2))
                    listing_translation.translate_listings([summary], lang, summary=True)
                    listing_translation.translate_listings([detail], lang)
                    self.assertEqual(summary['translation'], detail['translation'])
                    self.assertTrue(detail['translation']['reviewed'], (lang, title))
                    self.assertEqual(detail['title'], title)
                    target = detail['translation']['fields'].get('title', title)
                    self.assertTrue(facts_preserved(title, target))
                    if lang == 'vi' and 'tahačů' in title:
                        self.assertIn('không bao gồm tài xế xe đầu kéo', target)
                    if lang == 'vi' and 'taxikářů' in title:
                        self.assertIn('không bao gồm tài xế taxi và tài xế vận chuyển người bệnh', target)
            self.assertFalse(any(list(call.args[0]) for call in cloud.call_args_list + local.call_args_list))

    def test_models_must_keep_an_occupation_in_unfamiliar_titles_and_descriptions(self):
        source = 'Erfaren elmontör sökes till verkstaden.'
        good = 'Xưởng đang tuyển thợ lắp thiết bị điện có kinh nghiệm.'
        bad = 'Xưởng đang tuyển máy đo điện có kinh nghiệm.'
        for original, faithful, wrong in [(source, good, bad),
                ('Vi söker undersköterskor för nattpass.', 'Tuyển phụ tá điều dưỡng làm ca đêm.', 'Tuyển bác sĩ làm ca đêm.'),
                ('Operationssjuksköterska till en ny enhet', 'Điều dưỡng phòng mổ cho đơn vị mới', 'Điều dưỡng viên cho đơn vị mới')]:
            self.assertTrue(plausible_output(original, faithful, 'vi'))
            self.assertFalse(plausible_output(original, wrong, 'vi'))
        self.assertTrue(plausible_output('Elmätaren finns i verkstaden.', 'Máy đo điện ở trong xưởng.', 'vi'))
        model = Mock(); model.translate_long.return_value = 'The workshop needs an electrical meter.'
        with patch.object(offline_translation, 'load_model', return_value=model):
            self.assertEqual(list(offline_translation.leg('sv-en', {0: source}, Path('.'))), [])
            model.translate_long.return_value = 'The workshop needs an experienced electrical fitter.'
            self.assertEqual(list(offline_translation.leg('sv-en', {0: source}, Path('.'))), [(0, model.translate_long.return_value)])


class OccupationQualifierTests(unittest.TestCase):
    def test_reviewed_interest_agrees_across_titles_and_languages(self):
        titles = ('Elmontör med mekaniskt intresse', 'Elmontör med intresse för mekanik')
        for lang in LANGUAGES:
            field = listing_field({'title': titles[0]}, 'title')
            value = fixed_translation(field, lang)
            self.assertEqual(value, fixed_translation(field._replace(text=titles[1]), lang))
            self.assertTrue(value and facts_preserved(titles[0], value))
        self.assertEqual(fixed_translation(field, 'vi'), 'Thợ lắp thiết bị điện · Có hứng thú với cơ khí')
        for original in ('Elmontör med eller utan erfarenhet', 'Ingen elmontör sökes till Nordverk',
                         'Elmontör till enheten endast på helger', 'Kock eller elmontör till teamet'):
            row = {'title': original}
            with Flask(__name__).app_context(), patch.object(listing_translation, 'translations_for', return_value={}), \
                    patch.object(listing_translation, 'local_translations', return_value={}):
                listing_translation.translate_listings([row], 'vi')
                self.assertEqual(row['translation']['fields'], {})

    def test_qualifier_can_finish_independently_without_rewriting_the_occupation(self):
        title, tail = 'Elmontör sökes till Nordverk (heltid)', 'till Nordverk'
        expected = 'Tuyển dụng: Thợ lắp thiết bị điện · {} · Toàn thời gian'
        row = {'title': title}
        with Flask(__name__).app_context(), patch.object(listing_translation, 'translations_for', return_value={}) as cloud, \
                patch.object(listing_translation, 'local_translations', return_value={}) as local:
            for wrong in ({tail: 'cho Nordbank'}, {tail: 'bắt buộc đến Nordverk'}, {tail: tail},
                          {'Elmontör sökes till Nordverk': 'Máy đo điện cho Nordverk'}):
                cloud.return_value = wrong
                listing_translation.translate_listings([row], 'vi')
                state = row['translation']
                display = state['fields']['title']
                self.assertEqual(display, expected.format(tail))
                start, end = state['original_title_range']
                self.assertEqual(display[start:end], tail)
                self.assertEqual(state['original_title_qualifier_language'], 'sv')
                self.assertEqual(state['missing'], ['title'])
            field = next(f for f in local.call_args.args[0] if f.kind == 'title_qualifier')
            self.assertEqual((field.text, field.language), (tail, 'sv'))
            cloud.return_value = {}
            local.return_value = {field: 'cho Nordverk'}
            listing_translation.translate_listings([row], 'vi', summary=True)
            self.assertEqual(row['translation']['fields']['title'], expected.format('cho Nordverk'))
            self.assertTrue(row['translation']['complete'])
            self.assertFalse(row['translation']['reviewed'])
            self.assertNotIn('original_title_range', row['translation'])
            cloud.return_value = {tail: '为Nordverk'}
            local.return_value = {}
            listing_translation.translate_listings([row], 'zh-Hans')
            self.assertIn('为Nordverk', row['translation']['fields']['title'])
            self.assertEqual(row['title'], title)
