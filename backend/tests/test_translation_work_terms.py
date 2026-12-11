import unittest

from flask import Flask

from utils.listing_translation import translate_listings
from utils.site_language import LANGUAGES
from utils.translation_constraints import constrained_text
from utils.translation_text import ListingField, facts_preserved, fixed_translation, listing_field, needs_title_description


class EmploymentTermsTests(unittest.TestCase):
    def test_embassy_internship_compensation_recipient_and_eligibility(self):
        from utils.internship_translation import TERMS, embassy_internship_title, internship_allowance, internship_summary

        description = ("Paid embassy internship. Applicants must have Dutch nationality and remain "
                       "enrolled at a recognized educational institution throughout the internship. "
                       "See the employer’s notice for the specific course and language requirements.")
        app = Flask(__name__)
        app.config.update(LOCAL_TRANSLATION_ENABLED=False)
        self.assertEqual(set(TERMS), set(LANGUAGES))
        with app.app_context():
            for city in ("Kampala", "Maputo", "Example City"):
                for lang in LANGUAGES:
                    for summary in (True, False):
                        original = {"title": f"Stage bij de Nederlandse Ambassade te {city}",
                                    "source": "werkenstages", "description": description,
                                    "salary_text": "EUR 800 per month (internship allowance)"}
                        row = original.copy()
                        translate_listings([row], lang, summary=summary)
                        t = row["translation"]
                        self.assertTrue(t["complete"], (lang, city, t))
                        self.assertTrue(t["reviewed"], (lang, city, t))
                        for key in ("title", "description", "salary_text"):
                            self.assertEqual(row[key], original[key])
                        fields = t["fields"]
                        self.assertIn(city, fields.get("title", row["title"]))
                        self.assertTrue(facts_preserved(row["salary_text"], fields.get("salary_text", row["salary_text"])))
                        if lang == "vi":
                            self.assertEqual(fields["title"], f"Thực tập tại Đại sứ quán Hà Lan ở {city}")
                            self.assertEqual(fields["salary_text"], "Thực tập sinh nhận phụ cấp 800 EUR mỗi tháng.")
                            if not summary:
                                self.assertIn("Kỳ thực tập có phụ cấp tại đại sứ quán.", fields["description"])
                                self.assertIn("phải có quốc tịch Hà Lan", fields["description"])
                                self.assertIn("trong suốt thời gian thực tập", fields["description"])
                                self.assertIn("xem thông báo của nhà tuyển dụng", fields["description"])
        self.assertEqual(internship_allowance("USD 650 per month (internship allowance)", "vi"),
                         "Thực tập sinh nhận phụ cấp 650 USD mỗi tháng.")
        self.assertEqual(internship_allowance("EUR 812.5 per month (internship allowance)", "vi"),
                         "Thực tập sinh nhận phụ cấp 812.5 EUR mỗi tháng.")
        self.assertEqual(internship_summary("Paid embassy internship.", "vi", "other"),
                         "Kỳ thực tập có phụ cấp tại đại sứ quán.")
        for text in ("EUR 800 per month (internship fee)", "EUR 800 per year (internship allowance)",
                     "EUR 800 per month (internship allowance) if eligible", "EUR 0 per month (internship allowance)"):
            self.assertIsNone(internship_allowance(text, "vi"))
        self.assertIsNone(internship_summary(description, "vi", "other"))
        self.assertIsNone(internship_summary("Unpaid embassy internship.", "vi", "werkenstages"))
        self.assertIsNone(internship_summary(description.replace("must", "need not"), "vi", "werkenstages"))
        self.assertIsNone(embassy_internship_title("Stage bij de Nederlandse Ambassade te Kampala (unpaid)", "vi", "werkenstages"))

    def test_english_contact_and_benefit_labels_remain_complete_and_scoped(self):
        from utils.english_listing_translation import english_short_statement
        from utils.site_language import ui_text

        source = "What’s In It for You\n🏃‍♀️ Generous wellness allowance\n🤒 Insurance package\nEmail: hiring@example.org"
        app = Flask(__name__)
        app.config.update(LOCAL_TRANSLATION_ENABLED=False)
        with app.app_context():
            for lang in LANGUAGES:
                row = {'source': 'platsbanken', 'description': source}
                translate_listings([row], lang)
                t = row['translation']
                self.assertTrue(t['complete'], (lang, t))
                self.assertFalse(t.get('missing'))
                self.assertFalse(t.get('original_description_ranges'))
                value = t['fields'].get('description', source)
                self.assertTrue(facts_preserved(source, value))
                self.assertIn("hiring@example.org", value)
                self.assertIn("🏃‍♀️", value)
                self.assertIn("🤒", value)
                if lang == 'en':
                    self.assertEqual(value, source)
                else:
                    self.assertIn(ui_text(lang, "What we offer"), value)
                for line in source.splitlines()[1:]:
                    self.assertIn(english_short_statement(line, lang), value)
        self.assertEqual(english_short_statement("Email: other@example.org", 'zh-Hans'),
                         "电子邮箱: other@example.org")
        self.assertEqual(english_short_statement("🤒 Insurance package.", 'vi'), "🤒 Gói bảo hiểm.")
        for unknown in ("No insurance package", "Insurance package subject to approval",
                        "Generous wellness allowance only after one year",
                        "Email: hiring@example.org or apply online",
                        "Email: hiring@example.org\nNo other applications"):
            self.assertIsNone(english_short_statement(unknown, 'vi'), unknown)

    def test_role_and_named_facility_are_confirmed_on_the_card_and_in_the_description(self):
        app = Flask(__name__)
        app.config.update(LOCAL_TRANSLATION_ENABLED=False)
        for site, town in [('Parkgården', 'Dalum'), ('Sjögläntan', 'Åmål')]:
            title = f'Undersköterska sökes till {site}'
            paragraph = f'Just nu söker vi en undersköterska till {site} i {town}.'
            row = {'id': 1, 'source': 'platsbanken', 'title': title, 'region': 'Västra Götalands län'}
            self.assertTrue(needs_title_description(row))
            with app.app_context():
                for lang in LANGUAGES:
                    card, detail = row.copy(), dict(row, description=paragraph)
                    translate_listings([card], lang, summary=True, title_descriptions={1: paragraph})
                    translate_listings([detail], lang)
                    rendered = detail['translation']['fields']
                    self.assertTrue(card['translation']['complete'] and detail['translation']['complete'], lang)
                    self.assertEqual(card['translation']['fields']['title'], rendered['title'])
                    self.assertIn(site, rendered['title'])
                    self.assertIn(site, rendered['description'])
                    self.assertIn(town, rendered['description'])
                    if lang == 'vi':
                        self.assertIn('đang tuyển phụ tá điều dưỡng', rendered['description'])
                    self.assertNotIn('description', card['translation']['fields'])
            for other in (paragraph.replace(site, 'En annan plats'), paragraph.replace('undersköterska', 'lärare'),
                          'Om det blir aktuellt: ' + paragraph, paragraph.replace('söker vi', 'söker vi inte')):
                self.assertFalse(listing_field(row, 'title', title_description=other).context)
            self.assertFalse(needs_title_description(dict(row, source='local')))

    def test_short_swedish_fields_keep_names_contact_numbers_and_a_distinct_job_title(self):
        for lang in LANGUAGES:
            field = ListingField('description', 'Vill du jobba i Mjölby Kommun?', '', 'platsbanken')
            self.assertIn('Mjölby', fixed_translation(field, lang))
            other = field._replace(text='Vill du arbeta i Upplands-Bro kommun?')
            self.assertIn('Upplands-Bro', fixed_translation(other, lang))
            contact = field._replace(text='Åsa Öberg, telefon 010-123 45 67')
            value = fixed_translation(contact, lang)
            self.assertIn('Åsa Öberg', value)
            self.assertTrue(facts_preserved(contact.text, value))
            self.assertIsNone(fixed_translation(field._replace(text='Vill du inte jobba i Mjölby kommun?'), lang))
        row = {'source': 'platsbanken', 'title': 'Projektledare | Karlstad'}
        self.assertEqual(listing_field(row, 'title').language, 'sv')
        self.assertNotEqual(listing_field(dict(row, title='Project manager | Karlstad'), 'title').language, 'sv')
        self.assertNotEqual(listing_field(dict(row, source='nav'), 'title').language, 'sv')
        for role, translation in [('Arbetsmarknadscoach', 'Chuyên viên hỗ trợ tìm việc'),
                                  ('Arbetskonsulent', 'Chuyên viên tư vấn việc làm')]:
            field = listing_field(dict(row, title=role), 'title')
            self.assertEqual(fixed_translation(field, 'vi'), translation)

    def test_machining_tasks_and_recruiting_sentence_keep_the_occupational_meanings(self):
        app = Flask(__name__)
        app.config.update(LOCAL_TRANSLATION_ENABLED=False)
        text = ('Vi söker nu CNC-operatörer till en etablerad industriverksamhet. '
                'Arbetet innefattar bland annat CNC-bearbetning, verktygsbyten, enklare justeringar, '
                'kontrollmätning och löpande kontroll av detaljer.')
        with app.app_context():
            for lang in LANGUAGES:
                row = {'source': 'platsbanken', 'description': text}
                translate_listings([row], lang)
                self.assertTrue(row['translation']['complete'], lang)
                value = row['translation']['fields']['description']
                self.assertTrue(facts_preserved(text, value))
                if lang == 'vi':
                    for part in ('nhân viên vận hành máy CNC', 'gia công CNC', 'thay dụng cụ cắt', 'đo kiểm kích thước'):
                        self.assertIn(part, value)
        for altered in ('Arbetet innefattar bland annat truckkörning och kontrollmätning.',
                        'Arbetet innefattar bland annat CNC-bearbetning och konstruktion.'):
            plan = constrained_text(ListingField('description', altered, 'sv', 'platsbanken'), 'vi')
            self.assertTrue(plan is None or not plan.entirely_known)

    def test_industrial_prose_is_complete_without_a_model_and_preserves_unknown_text(self):
        from utils.industrial_translation import industrial_statement, industrial_parts

        originals = (
            'Som CNC-operatör arbetar du i produktionen med våra CNC-styrda maskiner.',
            'Du ansvarar för att rigga, justera och köra maskinerna samt säkerställa att produktionen flyter på med rätt kvalitet och effektivitet.',
            'Vi söker dig som har erfarenhet av CNC-bearbetning.',
            'Du är praktiskt lagd, noggrann och trivs i en roll där du får arbeta nära maskiner, detaljer och produktion.',
        )
        source = ' '.join(originals[:2]) + '\n\n' + ' '.join(originals[2:])
        self.assertEqual(''.join(industrial_parts(source)), source)
        self.assertEqual([p.strip() for p in industrial_parts(source) if p.strip()], list(originals))
        app = Flask(__name__)
        app.config.update(LOCAL_TRANSLATION_ENABLED=False)
        with app.app_context():
            for lang in LANGUAGES:
                expected = [industrial_statement(sentence, lang) for sentence in originals]
                self.assertTrue(all(expected), lang)
                for raw, translated in zip(originals, expected):
                    self.assertTrue(facts_preserved(raw, translated), (lang, raw, translated))
                row = {'source': 'platsbanken', 'description': source}
                translate_listings([row], lang)
                self.assertEqual(row['description'], source)
                t = row['translation']
                self.assertTrue(t['complete'], (lang, t))
                self.assertFalse(t.get('missing'), lang)
                self.assertFalse(t.get('original_description_ranges'), lang)
                for value in expected:
                    self.assertIn(value, t['fields']['description'], lang)
        self.assertEqual(industrial_statement(originals[2], 'zh-Hans'), '我们正在招聘具有CNC加工经验的人员。')
        self.assertIn('我们的CNC数控机床', industrial_statement(originals[0], 'zh-Hans'))
        other = originals[0].replace('Som ', 'I rollen som ').replace('våra ', '')
        self.assertIn('CNC数控机床', industrial_statement(other, 'zh-Hans'))
        self.assertNotIn('我们的', industrial_statement(other, 'zh-Hans'))
        self.assertEqual(industrial_statement(originals[2].replace('dig som har', 'en person med'), 'zh-Hans'),
                         industrial_statement(originals[2], 'zh-Hans'))
        unknown = (
            originals[0].replace('CNC-styrda maskiner', 'manuella maskiner'),
            originals[1].replace('rigga, justera och köra', 'rigga, reparera och köra'),
            originals[2].replace('har erfarenhet', 'inte har erfarenhet'),
            originals[3].replace('noggrann och trivs', 'noggrann men trivs'),
            'Du kan arbeta med CNC-styrda maskiner vid behov.',
        )
        for sentence in unknown:
            self.assertIsNone(industrial_statement(sentence, 'zh-Hans'), sentence)
            self.assertEqual(''.join(industrial_parts(sentence)), sentence)

    def test_industrial_experience_preserves_the_process_and_requirement_strength(self):
        from utils.qualification_terms import PREFERRED, qualification

        first = 'Erfarenhet av både fräsning och svarvning och att arbeta med korta ställtider är meriterande.'
        second = ('Det är meriterande om du har tidigare erfarenhet av CNC-maskiner, svarvning eller fräsning, '
                  'alternativt en teknisk utbildning eller erfarenhet från industrin.')
        for source, expected in [(first, ('cả về phay lẫn tiện', 'thời gian chuẩn bị máy ngắn')),
                                 (second, ('máy CNC, tiện hoặc phay', 'đào tạo kỹ thuật', 'hay có kinh nghiệm'))]:
            claim = qualification(source)
            self.assertEqual(claim.message, PREFERRED)
            value = claim.render(source, 'vi')
            self.assertTrue(facts_preserved(source, value))
            for phrase in ('Ưu tiên', *expected):
                self.assertIn(phrase, value)
        # Independent process names and connectors for the two original employers.
        terms = {
            'en': ('milling', 'turning', 'both milling and turning', 'turning or milling', 'setup times'),
            'cs': ('frézováním', 'soustružením', 'frézováním i soustružením', 'soustružením nebo frézováním', 'seřízení'),
            'de': ('Fräsen', 'Drehen', 'sowohl im Fräsen als auch im Drehen', 'Drehen oder Fräsen', 'Rüstzeiten'),
            'es': ('fresado', 'torneado', 'tanto en fresado como en torneado', 'torneado o fresado', 'preparación'),
            'fr': ('fraisage', 'tournage', 'à la fois en fraisage et en tournage', 'tournage ou en fraisage', 'réglage'),
            'ms': ('operasi kisar', 'operasi larik', 'kedua-dua operasi kisar dan operasi larik', 'operasi larik atau operasi kisar', 'persediaan mesin'),
            'vi': ('phay', 'tiện', 'cả về phay lẫn tiện', 'tiện hoặc phay', 'chuẩn bị máy'),
            'ja': ('フライス加工', '旋削加工', 'フライス加工と旋削加工の両方', '旋削加工またはフライス加工', '段取り時間'),
            'zh-Hans': ('铣削', '车削', '同时具备铣削和车削', '车削或铣削', '机床准备时间'),
            'zh-Hant': ('銑削', '車削', '同時具備銑削與車削', '車削或銑削', '機台整備時間'),
        }
        from utils.qualification_terms import technical_experience, MACHINING_TERMS
        self.assertEqual(set(terms), set(LANGUAGES))
        for lang, (mill, turn, both, either, setup) in terms.items():
            value = qualification(first).render(first, lang)
            self.assertIn(both, value, lang)
            self.assertIn(setup, value, lang)
            self.assertTrue(facts_preserved(first, value), lang)
            alternate = qualification(second).render(second, lang)
            self.assertIn(either, alternate, lang)
            self.assertIn(MACHINING_TERMS[lang]['other_qualifications'], alternate, lang)
            self.assertTrue(facts_preserved(second, alternate), lang)
            reversed_pair = technical_experience('erfarenhet av både svarvning och fräsning', lang)
            self.assertLess(reversed_pair.index(turn), reversed_pair.index(mill), lang)
            self.assertNotIn(setup, reversed_pair, lang)
            for unknown in ('erfarenhet av både fräsning och fräsning',
                            'erfarenhet av både fräsning och svarvning men inte på cnc-maskiner',
                            'erfarenhet av cnc-maskiner, svarvning och fräsning',
                            'erfarenhet av cnc-maskiner, svarvning eller fräsning, men inte teknisk utbildning'):
                self.assertIsNone(technical_experience(unknown, lang), (lang, unknown))
        for topic in ('erfarenhet av produktutveckling', 'erfarenhet av försäljning'):
            claim = qualification(f'Har du {topic} ser vi det som meriterande.')
            self.assertEqual((claim.item, claim.message), (topic, PREFERRED))
        alternatives = ('Har du erfarenhet av produktutveckling, internationella projekt eller '
                        'etablerade projektstyrningsmetoder och verktyg ser vi det som meriterande.')
        value = qualification(alternatives).render(alternatives, 'vi')
        self.assertIn('các dự án quốc tế hoặc các phương pháp và công cụ quản lý dự án đã được áp dụng', value)
        self.assertIsNone(qualification('Har du inte erfarenhet av produktutveckling ser vi det som meriterande.'))
        self.assertIsNone(qualification('Har du erfarenhet av svarvning ser vi det inte som meriterande.'))

    def test_employer_preference_headings_are_not_moral_merit_or_requirements(self):
        from utils.qualification_terms import PREFERRED, qualification
        from utils.site_language import ui_text

        headings = (
            ('Vi ser det som meriterande om du har:', 'Preferred qualifications'),
            ('Vi ser detta som meriterande om du:', 'Preferred qualifications'),
            ('Vi ser det som meriterande om du även har:', 'Preferred qualifications'),
            ('Vi ser det som meriterande om du har erfarenhet av:', 'Preferred experience'),
        )
        for source, message in headings:
            claim = qualification(source)
            self.assertIsNotNone(claim, source)
            self.assertEqual((claim.language, claim.message, claim.item), ('sv', message, ''))
            for lang in LANGUAGES:
                punctuation = '：' if lang in ('ja', 'zh-Hans', 'zh-Hant') else '\u00a0:' if lang == 'fr' else ':'
                field = ListingField('description', source, 'sv', 'platsbanken')
                self.assertEqual(fixed_translation(field, lang), ui_text(lang, message) + punctuation)
        self.assertEqual(fixed_translation(ListingField('description', headings[0][0], 'sv', 'platsbanken'), 'vi'),
                         'Điều kiện ưu tiên:')
        inline = 'Vi ser det som meriterande om du har erfarenhet av försäljning.'
        claim = qualification(inline)
        self.assertEqual((claim.message, claim.item), (PREFERRED, 'erfarenhet av försäljning'))
        self.assertTrue(claim.render(inline, 'vi').startswith('Ưu tiên:'))
        other = qualification('Vi ser det som meriterande om du har tidigare erfarenhet från industrimiljöer eller industrimaskiner.')
        self.assertEqual((other.message, other.item), (PREFERRED, 'tidigare erfarenhet från industrimiljöer eller industrimaskiner'))
        app = Flask(__name__)
        app.config.update(LOCAL_TRANSLATION_ENABLED=False)
        with app.app_context():
            original = 'Kvalifikationskrav:\n• B-körkort\n' + headings[0][0] + '\u00a0\n• C-körkort'
            for lang in LANGUAGES:
                row = {'source': 'platsbanken', 'description': original}
                translate_listings([row], lang)
                value = row['translation']['fields']['description']
                self.assertTrue(row['translation']['complete'], lang)
                self.assertTrue(facts_preserved(original, value), lang)
                preferred = value.index(ui_text(lang, 'Preferred qualifications'))
                self.assertLess(value.index(ui_text(lang, 'Required qualifications')), preferred, lang)
                self.assertIn('B', value[:preferred], lang)
                self.assertIn('C', value[preferred:], lang)
        for source in (
            'Vi ser det inte som meriterande om du har:',
            'Vi ser det som meriterande om du inte har:',
            'Vi ser det som meriterande om du har erfarenhet av försäljning, men det är ett krav.',
            'Vi ser det som meriterande om du har erfarenhet av försäljning eller inte.',
            'Vi ser det som mycket meriterande om du har:',
        ):
            self.assertIsNone(qualification(source), source)

    def test_localized_full_dates_preserve_every_calendar_and_adjacent_fact(self):
        for month in ('juli', 'July'):
            source = f'20 CNC: 1 {month} 2026, 2 december 2026, 40 SEK.'
            good = '20 CNC: ngày 1 tháng 7 năm 2026, ngày 2 tháng 12 năm 2026, 40 SEK.'
            self.assertTrue(facts_preserved(source, good))
            for bad in (good.replace('tháng 7', 'tháng 8'), good.replace('2 tháng', '32 tháng'),
                        good.replace('CNC', ''), good.replace('40 SEK', '400 SEK'),
                        good.replace('20 CNC: ', '').replace(', ngày 2', ', 20 CNC ngày 2'),
                        good.replace('ngày 2 tháng 12 năm 2026, ', '')):
                self.assertFalse(facts_preserved(source, bad))
        self.assertFalse(facts_preserved('31 februari 2026', '31 tháng 2 năm 2026'))

    def test_named_employment_methods_preserve_the_kind_of_placement_and_alternatives(self):
        from utils.specialist_terms import reviewed_specialist_sentence, specialist_meaning_preserved

        ips = 'Individual Placement and Support (IPS)'
        inverse = 'IPS (Individual Placement and Support)'
        wording = 'mô hình sắp xếp việc làm và hỗ trợ cá nhân (IPS)'
        se = 'mô hình việc làm có hỗ trợ'
        for source in (ips, inverse):
            self.assertEqual(reviewed_specialist_sentence('Kunskap om ' + source + '.', 'vi'), 'Kiến thức về ' + wording + '.')
            self.assertTrue(specialist_meaning_preserved(source, wording, 'vi'))
            self.assertFalse(specialist_meaning_preserved(source, 'Vị trí và Hỗ trợ Cá nhân (IPS)', 'vi'))
        cases = (
            ('Vi arbetar med Supported Employment (SE) och ' + ips + '.', (se + ' (SE)', wording)),
            ('Kunskap om ' + inverse + ' eller Case Management.', (wording,)),
            ('Erfarenhet av att arbeta med Supported Employment eller ' + inverse, (se, wording)),
        )
        for source, names in cases:
            field = ListingField('description', source, '', 'platsbanken')
            plan = constrained_text(field, 'vi')
            self.assertEqual(plan.replacements, names)
            if 'eller' in source:
                self.assertIn('eller', plan.text)
        field = ListingField('description', 'Experience of ' + inverse + ' is preferred.', 'en')
        self.assertEqual(constrained_text(field, 'vi').language, 'en')
        self.assertEqual(reviewed_specialist_sentence('Du behöver inte ha erfarenhet av ' + ips + '.', 'vi'),
                         'Bạn không cần có kinh nghiệm về ' + wording + '.')
        for source in ('En skärm med IPS-panel.', 'We offer supported employment and workplace training.', 'SE (Stockholm)'):
            self.assertIsNone(constrained_text(field._replace(text=source), 'vi'))

    def test_machine_tool_code_keeps_its_identity_across_publisher_capitalization(self):
        from scripts.audit_listing_languages import review_status
        from utils.translation_text import fact_counts

        for title in ('Cnc-operatör', 'CNC-operatör', 'cnc-operatörer'):
            field = ListingField('title', title, 'sv', 'platsbanken')
            for target in LANGUAGES:
                self.assertEqual(review_status(field, target), 'reviewed', (title, target))
        self.assertEqual(fact_counts('Cnc-operatör'), {'Cnc': 1})
        self.assertTrue(facts_preserved('Cnc-operatör', 'CNC工作機械オペレーター'))
        for source, value in [('Cnc-operatör', 'Nhân viên vận hành máy'), ('Cnc / CNC', 'CNC'),
                              ('McNcson', 'CNC'), ('Cnc-20', 'CNC-21'), ('Cnc och EUR', 'CNC och eur'),
                              ('https://example.org/Cnc', 'https://example.org/CNC')]:
            self.assertFalse(facts_preserved(source, value))

    def test_municipal_job_and_public_services_remain_distinct_through_details(self):
        app = Flask(__name__)
        app.config.update(LOCAL_TRANSLATION_ENABLED=False)
        social = ('Tjänsten är placerad på socialförvaltningen som arbetar för att erbjuda invånarna i Gnesta kommun '
                  'en god och tillgänglig service utifrån individens egna behov.')
        education = ('Tjänsten är placerad på Utbildningsförvaltningen som är en av Mjölby kommuns sex förvaltningar '
                     'och ansvarar för förskola, grundskola, gymnasieskola, anpassad grund- och gymnasieskola och vuxenutbildning.')
        original = social + ' ' + education
        with app.app_context():
            for lang in LANGUAGES:
                row = {'description': original, 'source': 'platsbanken'}
                translate_listings([row], lang)
                self.assertTrue(row['translation']['complete'], lang)
                self.assertEqual(row['description'], original)
                text = row['translation']['fields']['description']
                self.assertIn('Gnesta', text)
                self.assertIn('Mjölby', text)
                if lang == 'vi':
                    for part in ('Vị trí này thuộc bộ phận phụ trách dịch vụ xã hội.', 'các dịch vụ có chất lượng',
                                 'Vị trí này thuộc bộ phận phụ trách giáo dục.', 'một trong sáu', 'giáo dục người lớn'):
                        self.assertIn(part, text)
                elif lang == 'en':
                    self.assertIn('This position is in the social services department.', text)
                    self.assertIn('adapted compulsory and upper secondary schools, and adult education', text)

        field = ListingField('description', social.replace('på socialförvaltningen', 'inom utbildningsförvaltningen')
                             .replace('Gnesta', 'Upplands-Bro'), 'sv', 'platsbanken')
        self.assertIn('education department', fixed_translation(field, 'en'))
        self.assertIn('Upplands-Bro', fixed_translation(field, 'vi'))
        for source in ('Den digitala tjänsten är placerad på socialförvaltningen.', 'Tjänsten är placerad i säkerhetsklass.',
                       social.replace('är placerad', 'är inte placerad')):
            other = field._replace(text=source)
            self.assertIsNone(fixed_translation(other, 'vi'))
            self.assertIsNone(constrained_text(other, 'vi'))
        self.assertIsNone(fixed_translation(field._replace(source='unknown'), 'vi'))

    def test_welfare_divisions_retain_grouping_order_and_optional_acronym(self):
        items = ['funktionsnedsättning', 'hemtjänst och hälso- och sjukvård i hemmet',
                 'individ- och familjeomsorg', 'vård- och omsorgsboenden']
        def listing(services):
            text = 'Sektor välfärd består av de fyra verksamheterna ' + ', '.join(services[:-1]) + ' samt ' + services[-1] + '.'
            return ListingField('description', text, 'sv', 'platsbanken')
        for lang in LANGUAGES:
            for acronym in ('', ' (IFO)'):
                ordered = [items[2] + acronym, items[1], items[3], items[0]]
                text = fixed_translation(listing(ordered), lang)
                self.assertTrue(text, lang)
                self.assertEqual('IFO' in text, bool(acronym))
                if lang == 'vi':
                    terms = ['dịch vụ xã hội cho cá nhân và gia đình', 'hỗ trợ sinh hoạt và chăm sóc sức khỏe tại nhà',
                             'chăm sóc tại các cơ sở nội trú', 'hỗ trợ người khuyết tật']
                    self.assertEqual(sorted(terms, key=text.index), terms)
        for altered in ([*items[:3], items[0]], [*items[:3], 'förskola'], items[:3]):
            self.assertIsNone(fixed_translation(listing(altered), 'en'))

    def test_applicant_profiles_keep_confidence_listening_and_employer_perspective(self):
        person = 'Du är en trygg och engagerad person som har lätt för att skapa förtroendefulla relationer.'
        lead = ('För att lyckas i rollen tror vi att du är en trygg och engagerad ledare som har lätt för att skapa '
                'förtroende och bygga starka samarbeten.')
        listen = ('Du är lyhörd, tålmodig och uthållig och har förmåga att motivera människor även när utvecklingen tar tid.')
        row = {'description': ' '.join((person, lead, listen)), 'source': 'platsbanken'}
        app = Flask(__name__)
        app.config.update(LOCAL_TRANSLATION_ENABLED=False)
        with app.app_context():
            for lang in LANGUAGES:
                translate_listings([row], lang)
                self.assertTrue(row['translation']['complete'], lang)
                if lang == 'vi':
                    result = row['translation']['fields']['description']
                    for expected in ('Bạn tự tin, tận tâm', 'Theo chúng tôi', 'lãnh đạo tự tin', 'dễ tạo được niềm tin',
                                     'Bạn biết lắng nghe', 'động viên người khác'):
                        self.assertIn(expected, result)
        field = ListingField('description', person.replace('person', 'ledare'), 'sv', 'platsbanken')
        self.assertIn('leader', fixed_translation(field, 'en'))
        other = field._replace(text='Du är en trygg och engagerad ledare med lång erfarenhet.')
        self.assertIn('självsäker', constrained_text(other, 'en').text)
        for source in ('Vi erbjuder en trygg och säker verksamhet.', 'Du är en trygg och van förare.',
                       person.replace('har lätt', 'inte har lätt')):
            self.assertIsNone(fixed_translation(field._replace(text=source), 'vi'))
        self.assertIsNone(constrained_text(field._replace(text='Vi erbjuder en trygg och säker verksamhet.'), 'vi'))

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
