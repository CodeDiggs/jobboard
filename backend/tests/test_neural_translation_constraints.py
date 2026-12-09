import os
import unittest
from pathlib import Path
from tempfile import gettempdir
from unittest.mock import patch
from unittest.mock import Mock

from flask import Flask

from scripts.audit_listing_languages import review_status
from utils import listing_translation as listing
from utils.site_language import LANGUAGES
from utils.translation_constraints import TERMS, constrained_text, decode_model_bytes
from utils.translation_decoding import translate_line
from utils.translation_text import ListingField, facts_preserved, plausible_output

ENGLISH = ("Our team works in several countries and offers a comprehensive employment benefits package "
           "for all employees. You will work closely with local colleagues to improve customer service.")
FRENCH = "Vous devez posséder un permis de travail valide."


class TranslationInputTests(unittest.TestCase):
    def setUp(self):
        app = Flask(__name__)
        app.config.update(LOCAL_TRANSLATION_ENABLED=False, PUBLIC_TRANSLATION_CACHE_PATH=None)
        self.ctx = app.app_context()
        self.ctx.push()
        self.addCleanup(self.ctx.pop)

    def test_bare_employer_paths_survive_translation_pivots(self):
        from utils.translation_text import BARE_WEB_PATH, fact_matches

        for ref in ('gnesta.se/anstallningsformaner', 'jobs.example.org/careers/role-7?lang=sv&ref=4#benefits'):
            source = f'Läs mer på {ref}.'
            item = ListingField('description', source, 'sv')
            self.assertEqual([m[0] for m in fact_matches(source)], [ref])
            for lang in LANGUAGES:
                plan = constrained_text(item, lang)
                self.assertIn(('XQZ0', ref), plan.literal_slots)
                self.assertEqual(plan.restore('XQZ0 で詳細をご確認ください。'), ref + ' で詳細をご確認ください。')
            self.assertFalse(facts_preserved(source, source.replace(ref, ref + 's')))
        self.assertIsNone(BARE_WEB_PATH.search('Datum 2026.12/09.'))

    def test_benefit_examples_and_staff_lower_bound_are_preserved(self):
        source = 'Du har flera fina anställningsförmåner, till exempel utökad föräldraledighet och ett bra försäkringsskydd.'
        for lang in LANGUAGES:
            item = ListingField('description', source, 'sv')
            plan = constrained_text(item, lang)
            self.assertTrue(plan.entirely_known, lang)
            rendered = plan.restore(plan.text)
            self.assertIn(TERMS['extended_parental_leave'][lang], rendered)
            self.assertIn(TERMS['good_insurance_cover'][lang], rendered)
            self.assertNotIn(TERMS['wellness_allowance'][lang], rendered)
        item = ListingField('description', 'Vi har över 3 400 anställda.', 'sv')
        plan = constrained_text(item, 'vi')
        self.assertEqual(plan.restore(plan.text), 'Chúng tôi có hơn 3.400 nhân viên.')
        unknown = source.replace('och', 'eller')
        plan = constrained_text(ListingField('description', unknown, 'sv'), 'vi')
        self.assertFalse(plan and plan.entirely_known)
        acronym = constrained_text(ListingField('description', 'IFO ansvarar för individuellt stöd.', 'sv'), 'ja')
        self.assertEqual(acronym.literal_slots, (('XQZ0', 'IFO'),))

    def test_retry_keeps_age_ranges_and_statute_numbers(self):
        model = Mock()
        model.translate_long.side_effect = ['Prise en charge des enfants de 0 à 18 ans.',
                                            'Prise en charge des enfants de XQZ0 ans.']
        self.assertEqual(translate_line(model, 'Care for children aged 0-18.', 'fr'),
                         'Prise en charge des enfants de 0-18 ans.')
        model.translate_long.side_effect = ['法律（2018年58月58日）に基づきます。', '法律（XQZ0）に基づきます。']
        self.assertEqual(translate_line(model, 'Under the law (2018:585).', 'ja'), '法律（2018:585）に基づきます。')
        model.translate_long.side_effect = ['Prise en charge des enfants de 1 à 18 ans.', 'Prise en charge sans limite.']
        self.assertIsNone(translate_line(model, 'Care for children aged 0-18.', 'fr'))

    def test_regional_growth_and_the_residents_place_stay_attached(self):
        for county, area in [('Blekinge', 'länet'), ('Halland', 'regionen')]:
            source = f'Vi arbetar för att skapa livskvalitet för {county}s invånare och växtkraft för {area}.'
            field = ListingField('description', source, 'sv')
            plan = constrained_text(field, 'en')
            self.assertIn('goda möjligheter', plan.text)
            self.assertIn(('XQZ0', county), plan.literal_slots)
            self.assertNotIn('växtkraft', plan.text)
            vi = constrained_text(field, 'vi')
            self.assertIn(county, vi.replacements[0])
            self.assertIn('thúc đẩy sự phát triển', vi.replacements[0])
            self.assertNotIn('quận', vi.replacements[0])
        self.assertIsNone(constrained_text(ListingField('description', 'God växtkraft för tomatplantorna.', 'sv'), 'vi'))

    def test_numeric_paragraph_keeps_independent_sentences_and_full_original(self):
        text = ("Vårt team utvecklar arbetet tillsammans med andra verksamheter inom kommunen. "
                "Arbetet gäller barn i åldrarna 0-18 år och deras familjer. "
                "Vi följer upp de insatser som har beslutats och samarbetar med andra verksamheter när det behövs.")
        pieces = listing.mixed_language_sentences(text)
        self.assertEqual(''.join(pieces), text)
        self.assertEqual(sum('0-18' in piece for piece in pieces), 1)
        self.assertGreater(len(pieces), 1)

    def test_decoder_restores_only_copied_printable_utf8(self):
        self.assertEqual(decode_model_bytes('Bj<0xC3><0xB6>rk', 'Vid Björk AB'), 'Björk')
        self.assertEqual(decode_model_bytes('hr<0x40>example.org', 'hr@example.org'), 'hr@example.org')
        for bad in ['<0xFF>', '<0x0A>', '<0x41>', '<0xGG>', '<0xC3>']:
            self.assertIsNone(decode_model_bytes(bad, 'Björk'))
        self.assertIsNone(decode_model_bytes('<0x41>', 'literal <0x41> text'))

    def test_native_target_letters_and_percentage_typography(self):
        self.assertEqual(decode_model_bytes('<0xC3><0x8A>tre', 'Be', 'fr'), 'Être')
        self.assertEqual(decode_model_bytes('技艺<0xE5><0xA8><0xB4>熟', 'skilled', 'zh-Hans'), '技艺娴熟')
        for raw in ['<0x40>', '<0x30>', '<0x0A>', '<0x3C>', '<0xD0><0x90>']:
            self.assertIsNone(decode_model_bytes(raw, 'No copied symbols', 'fr'))
        self.assertTrue(facts_preserved('97 % and 2‰', '97% et 2 ‰'))
        for wrong in ['79%', '97‰', '97', '97% and 8%']:
            self.assertFalse(facts_preserved('97 %', wrong))

    def test_retry_requires_the_actual_name_and_every_technical_code(self):
        model = Mock()
        model.translate_long.side_effect = [
            'V XQZ0 XQZ0 jsou dva týmy.', 'V Bj<0xC3><0xB6>rk AB jsou dva týmy.']
        self.assertEqual(translate_line(model, 'At XQZ0 there are two teams.', 'cs', (('XQZ0', 'Björk AB'),)),
                         'V XQZ0 jsou dva týmy.')
        model.translate_long.side_effect = ['该团队负责安全工作。', '该团队负责XQZ0工作。']
        self.assertEqual(translate_line(model, 'The team oversees HSE.', 'zh-Hans'), '该团队负责HSE工作。')
        model.translate_long.side_effect = ['该团队负责安全工作。', '该团队负责XQZ9工作。']
        self.assertIsNone(translate_line(model, 'The team oversees HSE.', 'zh-Hans'))
        model.translate_long.side_effect = ['Le prestataire embauche.', 'Le client recrute.']
        self.assertIsNone(translate_line(model, 'XQZ0 is hiring.', 'fr', (('XQZ0', 'Björk AB'),)))

    def test_malay_decoder_retranslates_the_sentence_with_an_invented_marker(self):
        model = Mock()
        translations = {'Report promptly.': 'Lapor segera. [<0x2B>]', 'Report promptly': 'Lapor segera'}
        model.translate_long.side_effect = translations.__getitem__
        self.assertEqual(translate_line(model, 'Report promptly.', 'ms'), 'Lapor segera.')
        self.assertEqual(model.translate_long.call_args.args, ('Report promptly',))
        translations['Report promptly'] = 'Lapor segera. [+]'
        self.assertIsNone(translate_line(model, 'Report promptly.', 'ms'))

    def test_both_providers_must_keep_facts_and_names(self):
        item = ListingField('description', 'Hos Björk Gymnasium, skriv till team@example.org inom 15 dagar.', 'sv')
        plan = constrained_text(item, 'vi')
        good = 'Tại XQZ0, hãy gửi thư đến XQZ1 trong vòng 15 ngày.'
        self.assertIn('team@example.org', plan.restore(good))
        for bad in [good.replace('XQZ1', 'xqz1'), good.replace('XQZ1', ''), good + ' XQZ1',
                    good.replace('XQZ0', 'XQZ2'), good.replace('XQZ1', 'AXQZ1'), 'XQZ1 XQZ0', 'XQZ0 XQZ1 15.']:
            self.assertIsNone(plan.restore(bad))
        with patch.object(listing, 'translations_for', return_value={plan.text: good.replace('15', '50')}), \
             patch.object(listing, 'local_translations', return_value={}) as native:
            self.assertEqual(listing.machine_translations([item], 'vi'), {})
            masked = native.call_args.args[0][0]
            self.assertEqual(masked.detection_text, item.text)
            self.assertEqual(masked.text, plan.text)
        with patch.object(listing, 'translations_for', return_value={plan.text: good}):
            self.assertEqual(listing.machine_translations([item], 'vi')[item],
                             'Tại Björk Gymnasium, hãy gửi thư đến team@example.org trong vòng 15 ngày.')

    def test_concepts_cover_all_reading_languages_without_an_employer_lookup(self):
        for labels in TERMS.values():
            self.assertEqual(set(labels), set(LANGUAGES))
        for lang in LANGUAGES:
            for src, preserved in [('Tjänsten omfattar 62-85%.', '62-85%'),
                                   ('Uppdraget pågår preliminärt till maj 2031.', '2031'),
                                   ('Anställningen är ett vikariat under 2030.', '2030')]:
                item = ListingField('description', src, '')
                plan = constrained_text(item, lang)
                self.assertTrue(plan.entirely_known)
                self.assertIn(preserved, plan.restore(plan.text))
                self.assertEqual(review_status(item, lang), 'reviewed')
            for src in ['GIS Manager','UTM Specialist']:
                self.assertIn(src.split()[0], listing.machine_translations([ListingField('title', src, '')], lang).popitem()[1])
        for src in ['undervisa på svenska', 'gymnasielärare i svenska skolor', 'gymnasielärare i svenska som andraspråk',
                    'Test av systemet: omfattningen är cirka 40%.', 'Förbättra din ansökan för mobiltelefoner.']:
            self.assertIsNone(constrained_text(ListingField('description', src, ''), 'vi'), src)

    def test_acronym_and_facility_meaning_survive_only_in_the_relevant_domain(self):
        self.assertFalse(plausible_output('ett kompetent HSE-team', 'một nhóm HSEEAGE', 'vi'))
        self.assertTrue(plausible_output('ett kompetent HSE-team', 'HSEチーム', 'ja'))
        physical = ListingField('description', 'Du ansvarar för sitens infrastruktur.', 'sv', domain='industry')
        self.assertIn('anläggningens', constrained_text(physical, 'vi').text)
        for text in ['Besök vår webbplats.', 'Utveckla vår site för e-handel.']:
            self.assertIsNone(constrained_text(physical._replace(text=text), 'vi'))
        other = ListingField('description', 'Universitetet erbjuder kurser för elever och studenter.', 'sv', domain='school')
        self.assertIsNone(constrained_text(other, 'vi'))

    def test_mixed_units_retain_whitespace_and_only_mark_the_untranslated_requirement(self):
        for first, second in [(ENGLISH, FRENCH), ('All applications must be submitted online.',
                                                  'Du måste kunna tala svenska flytande.')]:
            raw = '  ' + first + '  ' + second + '\n'
            units = listing.description_units(ListingField('description', raw, ''), 'en')
            self.assertEqual(''.join(s for s, _ in units), raw)
            translated = {field: field.text for _, field in units if field and field.text != second}
            display, remaining, _ = listing.assemble_description(units, translated, 'en')
            self.assertEqual(display, raw)
            self.assertEqual([display[a:b] for a, b in remaining], [second])
        self.assertEqual(listing.mixed_language_sentences(ENGLISH), [])

    def test_detail_can_attempt_more_short_units_with_the_same_byte_budget(self):
        items = [ListingField('description', 'A unique sentence ' + str(i), 'en') for i in range(75)]
        with patch.dict(self.ctx.app.config, LOCAL_TRANSLATION_ENABLED=True), \
             patch.object(listing, 'translations_for', return_value={}), \
             patch.object(listing, 'memory_available', return_value=True), \
             patch.object(listing, 'run_local_fields', return_value={}) as worker:
            listing.machine_translations(items, 'vi', detail=True)
            self.assertEqual(len(worker.call_args.args[0]), listing.LOCAL_DETAIL_FIELDS)
            listing.machine_translations(items, 'vi')
            self.assertEqual(len(worker.call_args.args[0]), listing.LOCAL_BATCH_FIELDS)
        items = [item._replace(text='a' * 999 + item.text) for item in items]
        keys = {item: i for i, item in enumerate(items)}
        batch = listing.TranslationCache().choose_local_batch(keys, {}, listing.LOCAL_DETAIL_FIELDS)
        self.assertLessEqual(sum(len(x.text) for x in batch), listing.LOCAL_BATCH_CHARS)


@unittest.skipUnless(os.getenv('JOBBOARD_TEST_NEURAL_MODELS') == '1', 'requires pinned Mozilla model files')
class RealTranslationTests(unittest.TestCase):
    def test_card_detail_pivot_and_mixed_work_authorization(self):
        app = Flask(__name__)
        app.config.update(LOCAL_TRANSLATION_ENABLED=True, PUBLIC_TRANSLATION_CACHE_PATH=None,
                          TRANSLATION_MODEL_DIR=os.getenv('JOBBOARD_TRANSLATION_MODEL_DIR') or
                          str(Path(gettempdir()) / 'ijoboard-translation-tests'))
        raw = ('Björk Gymnasium söker nu en kvalificerad gymnasielärare i engelska.\n'
               'Tillträde enligt överenskommelse.\n'
               'Kontakta oss på hr@example.org om du har frågor om tjänsten.\n'
               'Vi ser fram emot din ansökan!')
        row = {'title': 'GIS Manager', 'description': raw}
        with app.app_context():
            listing.translate_listings([row], 'vi', summary=True)
            heading = row['translation']['fields']['title']
            self.assertEqual(heading, 'Quản lý GIS')
            listing.translate_listings([row], 'vi')
            result = row['translation']
            self.assertTrue(result['complete'], result)
            self.assertEqual(result['fields']['title'], heading)
            self.assertEqual(row['description'], raw)
            body = result['fields']['description']
            for fragment in ['Björk Gymnasium', 'môn tiếng Anh', 'hr@example.org', 'hai bên thỏa thuận', 'đơn xin việc']:
                self.assertIn(fragment, body)
            for fragment in ['ứng dụng', '<0x', 'XQZ']:
                self.assertNotIn(fragment, body)
            mixed = {'description': ENGLISH + '  ' + FRENCH}
            listing.translate_listings([mixed], 'en')
            self.assertTrue(mixed['translation']['complete'])
            output = mixed['translation']['fields']['description']
            self.assertTrue(output.startswith(ENGLISH + '  '))
            self.assertRegex(output.lower(), r'must.*valid work permit')
            self.assertNotIn(FRENCH, output)
