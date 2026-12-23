from pathlib import Path
from unicodedata import normalize
import unittest
from unittest.mock import Mock, patch

from flask import Flask

from utils import listing_translation, offline_translation
from utils.site_language import LANGUAGES
from utils.translation_text import facts_preserved, fixed_translation, listing_field, plausible_output


class OccupationWordingTests(unittest.TestCase):
    def test_shared_civil_service_and_diplomatic_occupations(self):
        # Source-shaped title fixtures and independent comparator fixtures,
        # not claims that the comparator listings are currently published.
        examples = (
            ("drhfpnc", "Gestionnaire des carrières RH", "Chuyên viên quản lý quá trình công tác của nhân sự"),
            ("choisirpublic", "Gestionnaire des carrières du personnel", "Chuyên viên quản lý quá trình công tác của nhân sự"),
            ("eeascivilposts", "Nurse", "Điều dưỡng viên"),
            ("local", "Nurse", "Điều dưỡng viên"),
            ("drhfpnc", "Gestionnaire recrutement", "Chuyên viên tuyển dụng"),
            ("choisirpublic", "Gestionnaire de recrutement", "Chuyên viên tuyển dụng"),
            ("drhfpnc", "Archiviste", "Chuyên viên lưu trữ"),
            ("leforem", "Archiviste", "Chuyên viên lưu trữ"),
            ("dfatvn", "Senior Public Diplomacy Officer", "Cán bộ cấp cao phụ trách ngoại giao công chúng"),
            ("local", "Senior public diplomacy officer", "Cán bộ cấp cao phụ trách ngoại giao công chúng"),
            ("local", "Operating room nurse", "Điều dưỡng phòng mổ"),
            ("local", "Intensive care nurse", "Điều dưỡng hồi sức tích cực"),
            ("local", "General care nurse", "Điều dưỡng đa khoa"),
            ("local", "Assistant nurse", "Phụ tá điều dưỡng"),
        )
        with Flask(__name__).app_context():
            for source, original, vi in examples:
                for lang in LANGUAGES:
                    with self.subTest(source=source, title=original, lang=lang):
                        row = {"source": source, "title": original}
                        rendered = fixed_translation(listing_field(row, "title"), lang)
                        self.assertIsNotNone(rendered)
                        self.assertTrue(facts_preserved(original, rendered))
                        if lang == "vi":
                            self.assertEqual(rendered, vi)
                        if lang == "fr" and source in ("drhfpnc", "choisirpublic"):
                            self.assertEqual(rendered, original)
                        for summary in (True, False):
                            current = dict(row)
                            listing_translation.translate_listings([current], lang, summary=summary)
                            self.assertEqual(current["title"], original)
                            self.assertEqual(current["translation"]["fields"].get("title", original), rendered)
                            self.assertTrue(current["translation"]["complete"])
                            self.assertTrue(current["translation"]["reviewed"])
        # Keep the conservative single-token ambiguity protection.
        self.assertIsNone(fixed_translation(
            listing_field({"source": "platsbanken", "title": "Conductor"}, "title"), "en"))
        self.assertEqual(fixed_translation(
            listing_field({"source": "choisirpublic", "title": "Archiviste"}, "title"), "vi"),
            "Chuyên viên lưu trữ")
        # "carrières" alone can refer to quarries; no blanket HR mapping.
        row = {"source": "local", "title": "Gestionnaire des carrières"}
        self.assertIsNone(fixed_translation(listing_field(row, "title"), "vi"))

    def test_dutch_property_management_requires_employer_and_place_context(self):
        from utils.translation_text import property_management_title
        examples = (
            ("Objectmanager Sint Maarten", "Rijksvastgoedbedrijf (Ministerie van BZK)", "Sint Maarten"),
            ("Objectmanager Utrecht", "Voorbeeld Vastgoedbeheer", "Utrecht"),
            ("Objectmanager", "Voorbeeld Vastgoedmanagement", "Rotterdam"),
        )
        with Flask(__name__).app_context():
            for original, company, region in examples:
                for lang in LANGUAGES:
                    row = {"source": "werkennl", "title": original, "company": company, "region": region}
                    field = listing_field(row, "title")
                    rendered = property_management_title(field, lang)
                    self.assertIsNotNone(rendered, (original, lang))
                    self.assertTrue(facts_preserved(original, rendered))
                    if original != "Objectmanager":
                        self.assertTrue(rendered.endswith(" – " + region))
                    if lang == "vi":
                        expected = "Chuyên viên quản lý bất động sản"
                        if original != "Objectmanager":
                            expected += " – " + region
                        self.assertEqual(rendered, expected)
                    for summary in (True, False):
                        current = dict(row)
                        listing_translation.translate_listings([current], lang, summary=summary)
                        self.assertEqual(current["title"], original)
                        self.assertEqual(current["translation"]["fields"].get("title", original), rendered)
                        self.assertTrue(current["translation"]["complete"])
        for original, company, region in (
            ("Objectmanager Sint Maarten", "Voorbeeld Beveiliging", "Sint Maarten"),
            ("Objectmanager Utrecht", "Voorbeeld Vastgoedbeheer", "Rotterdam"),
            ("Objectmanager Rijk", "Rijksvastgoedbedrijf", "Utrecht"),
            ("Objectmanager Utrecht parttime", "Voorbeeld Vastgoedbeheer", "Utrecht"),
            ("Objectmanager", "Voorbeeld Beveiliging", "Utrecht"),
        ):
            row = {"source": "werkennl", "title": original, "company": company, "region": region}
            self.assertIsNone(property_management_title(listing_field(row, "title"), "vi"), original)

    def test_property_management_corroborates_canonical_country_without_inventing_town(self):
        from utils.countries import COUNTRIES
        from utils.translation_text import property_management_title
        # The actual Dutch island importer uses the ISO country name and an
        # empty town when the publisher has not specified Philipsburg.
        row = {"source": "werkensx", "title": "Objectmanager Sint Maarten",
               "company": "Rijksvastgoedbedrijf", "country": COUNTRIES["SX"].name,
               "region": ""}
        self.assertEqual(row["country"], "Sint Maarten (Dutch part)")
        with Flask(__name__).app_context():
            for lang in LANGUAGES:
                field = listing_field(row, "title")
                rendered = property_management_title(field, lang)
                self.assertIsNotNone(rendered, lang)
                self.assertTrue(rendered.endswith(" – Sint Maarten"))
                self.assertTrue(facts_preserved(row["title"], rendered))
                if lang == "vi":
                    self.assertEqual(rendered, "Chuyên viên quản lý bất động sản – Sint Maarten")
                for summary in (True, False):
                    listing = dict(row)
                    listing_translation.translate_listings([listing], lang, summary=summary)
                    self.assertEqual(listing["title"], row["title"])
                    self.assertEqual(listing["region"], "")
                    self.assertEqual(listing["country"], row["country"])
                    self.assertEqual(listing["translation"]["fields"].get("title", row["title"]), rendered)
                    self.assertTrue(listing["translation"]["complete"])
        for changed in ({"country": COUNTRIES["MF"].name}, {"country": "Aruba"},
                        {"country": "Netherlands"}, {"country": ""},
                        {"company": "Voorbeeld Beveiliging"}, {"company": None},
                        {"title": "Objectmanager Sint Maarten parttime"}):
            candidate = dict(row, **changed)
            self.assertIsNone(property_management_title(listing_field(candidate, "title"), "vi"), changed)

    def test_recruitment_wanted_requires_known_role_and_corroborated_location(self):
        from utils.translation_text import recruitment_wanted_title

        examples = (
            ("Multi-organ transplant surgeon wanted in Abu Dhabi", "Abu Dhabi",
             "United Arab Emirates", "Tuyển bác sĩ phẫu thuật ghép đa tạng tại Abu Dhabi"),
            # Independent occupational fixture; not a claim of an active vacancy.
            ("Bicycle mechanic wanted in Oslo", "Oslo, Norway", "Norway",
             "Tuyển thợ sửa xe đạp tại Oslo"),
        )
        with Flask(__name__).app_context():
            for original, region, country, expected in examples:
                for lang in LANGUAGES:
                    for summary in (True, False):
                        row = {"source": "platsbanken", "title": original, "company": "Example employer",
                               "country": country, "region": region}
                        field = listing_field(row, "title")
                        rendered = recruitment_wanted_title(field, lang)
                        self.assertIsNotNone(rendered, (lang, original))
                        self.assertTrue(facts_preserved(original, rendered))
                        self.assertIn(field.context, rendered)
                        if lang == "en":
                            self.assertEqual(rendered, original)
                        if lang == "vi":
                            self.assertEqual(rendered, expected)
                        listing_translation.translate_listings([row], lang, summary=summary)
                        self.assertEqual(row["title"], original)
                        self.assertEqual(row["translation"]["fields"].get("title", original), rendered)
                        self.assertTrue(row["translation"]["complete"])
        for original, region in (
            ("Multi-organ transplant surgeon wanted by police", "Abu Dhabi"),
            ("Multi-organ transplant surgeon wanted in connection with an investigation", "Abu Dhabi"),
            ("Multi-organ transplant surgeon not wanted in Abu Dhabi", "Abu Dhabi"),
            ("Unknown occupation wanted in Abu Dhabi", "Abu Dhabi"),
            ("Multi-organ transplant surgeon wanted in Dubai", "Abu Dhabi"),
            ("Multi-organ transplant surgeon wanted in Abu Dhabi for questioning", "Abu Dhabi"),
            ("Multi-organ transplant surgeon wanted in Abu Dhabi", ""),
        ):
            field = listing_field({"title": original, "source": "platsbanken", "region": region}, "title")
            self.assertIsNone(recruitment_wanted_title(field, "vi"), original)

    def test_known_occupation_and_corroborated_employer_label(self):
        from utils.translation_text import named_employer_title

        examples = (
            ('Bicycle Mechanic - Bike Brothers Norway', 'Bike Brothers', 'Thợ sửa xe đạp – Bike Brothers Norway'),
            ('Maintenance technician – Example Workshop', 'Example Workshop', 'Kỹ thuật viên bảo trì – Example Workshop'),
            ('Bike mechanic - Example Cycles Sweden', 'Example Cycles', 'Thợ sửa xe đạp – Example Cycles Sweden'),
        )
        with Flask(__name__).app_context():
            for original, company, vi in examples:
                for lang in LANGUAGES:
                    field = listing_field({'source': 'platsbanken', 'title': original, 'company': company}, 'title')
                    value = named_employer_title(field, lang)
                    self.assertIsNotNone(value, (lang, original))
                    self.assertTrue(facts_preserved(original, value))
                    if lang == 'en':
                        self.assertEqual(value, original)
                    if lang == 'vi':
                        self.assertEqual(value, vi)
                    for summary in (True, False):
                        row = {'source': 'platsbanken', 'title': original, 'company': company}
                        listing_translation.translate_listings([row], lang, summary=summary)
                        self.assertEqual(row['title'], original)
                        self.assertTrue(row['translation']['complete'], (lang, row))
                        self.assertEqual(row['translation']['fields'].get('title', original), value)
        for original, company in (
            ('Bicycle Mechanic - Bike Brothers Norway', 'Another Employer'),
            ('Bicycle Mechanic - Bike Brothers Norway (temporary)', 'Bike Brothers'),
            ('Bicycle Mechanic - Bike Brothers without experience', 'Bike Brothers'),
            ('Unrecognized occupation - Bike Brothers Norway', 'Bike Brothers'),
        ):
            field = listing_field({'source': 'platsbanken', 'title': original, 'company': company}, 'title')
            self.assertIsNone(named_employer_title(field, 'vi'), original)

    def test_annual_leave_relief_uses_published_profession_and_scope(self):
        from utils.site_language import ui_text

        def title(source, language, description=''):
            return fixed_translation(listing_field({'source': 'platsbanken', 'title': source,
                                                     'description': description}, 'title'), language)

        for lang in LANGUAGES:
            self.assertEqual(title('Semestervikarie kurator till Medicinkliniken', lang),
                             ' · '.join(ui_text(lang, key) for key in ('Healthcare social worker', 'Internal medicine department', 'Annual leave cover')))
            self.assertIn(ui_text(lang, 'Annual leave cover in {year}', year='2028'),
                          title('Dietist semestervikariat 2028, Luleå', lang))
        self.assertIsNone(title('Kurator semestervikariat 2027, Umeå', 'vi', 'Utställningar på konstmuseet.'))
        self.assertIsNone(title('Semestervikarie kurator till konstmuseet', 'vi'))
        self.assertIsNone(title('Semestervikarie dietist eller kurator', 'vi'))

    def test_placement_roles_and_experience_keep_alternatives(self):
        from utils.translation_text import REVIEWED_TERMS as terms

        def translated(kind, text, lang='vi'):
            return fixed_translation(listing_field({'source': 'platsbanken', kind: text}, kind), lang)

        coordinator = 'Praktiksamordnare till arbetsmarknadsenheten'
        instructor = 'Arbetshandledare på arbetsmarknadsenheten'
        source = '• Du har erfarenhet av arbetsgivarkontakter, arbetsmarknadsinsatser, matchning, samordning eller annat liknande arbete.'
        for lang in LANGUAGES:
            for role, heading in [('Praktiksamordnare', coordinator), ('Arbetshandledare', instructor)]:
                self.assertEqual(translated('title', heading, lang),
                                 translated('title', role, lang) + ' · ' + terms['employment_services_unit'][lang])
            result = translated('description', source, lang)
            self.assertTrue(result.startswith('• '), lang)
            for activity in ('employer_liaison', 'employment_support_measures', 'job_matching', 'coordination_activity', 'similar_work'):
                self.assertIn(terms[activity][lang], result)
        self.assertEqual(translated('title', coordinator), 'Điều phối viên thực tập · Bộ phận việc làm')
        self.assertIn('hoặc công việc tương tự', translated('description', source))
        self.assertIn('và công việc tương tự', translated('description', source.replace(' eller ', ' och ')))
        self.assertIsNone(translated('description', source.replace('samordning', 'ledning av byggprojekt')))
        self.assertIsNone(translated('description', source.replace('Du har', 'Du behöver inte ha')))
        self.assertIsNone(translated('description', 'Du har erfarenhet av matchning eller samordning.'))
        self.assertIsNone(translated('title', coordinator + ' eller annan enhet'))
        with Flask(__name__).app_context():
            row = {'source': 'platsbanken', 'title': coordinator, 'description': source}
            listing_translation.translate_listings([row], 'vi')
            self.assertTrue(row['translation']['complete'])
            self.assertEqual(row['description'], source)
            self.assertIn('hoặc công việc tương tự', row['translation']['fields']['description'])

    def test_clinical_counseling_preserves_people_actions_and_scope(self):
        from utils.published_fields import reviewed_description_parts
        from utils.translation_text import REVIEWED_TERMS as terms

        def render(text, language):
            field = listing_field({'source': 'platsbanken', 'description': text}, 'description')
            return fixed_translation(field, language)

        treatment = ('Dina arbetsuppgifter omfattar psykosocialt behandlingsarbete bestående av '
                     'kris- och stödsamtal med patienter och närstående')
        visit = 'Arbetet innebär bland annat att du träffar patienter och deras anhöriga för kris och stödsamtal.'
        focus = 'Du arbetar på ett professionellt sätt där du ständigt har patienten i fokus.'
        fit = 'Stor vikt läggs vid personlig lämplighet.'
        advice = ', rådgivning och vägledning i sociala frågor'
        partners = ' samt kontakter med andra vårdgivare och samarbetspartner'
        for lang in LANGUAGES:
            with self.subTest(lang=lang):
                basic = render(treatment + '.', lang)
                self.assertIn(terms['patients_and_loved_ones'][lang], basic)
                self.assertNotIn(terms['social_advice_and_guidance'][lang], basic)
                self.assertNotIn(terms['contact_care_providers_and_partners'][lang], basic)
                self.assertIn(terms['social_advice_and_guidance'][lang], render(treatment + advice + '.', lang))
                self.assertIn(terms['contact_care_providers_and_partners'][lang], render(treatment + partners + '.', lang))
                self.assertIn(terms['patients_and_relatives'][lang], render(visit, lang))
                self.assertIn(terms['patient_centered_work'][lang], render(focus, lang))
                self.assertEqual(render(fit, lang), terms['importance_of_personal_fit'][lang])

        self.assertIn('bệnh nhân và những người thân thiết với họ', render(treatment + advice + partners + '.', 'vi'))
        self.assertIn('gặp gỡ bệnh nhân và người thân của họ', render(visit, 'vi'))
        self.assertNotIn('người thân', render(visit.replace(' och deras anhöriga', ''), 'vi'))
        self.assertIsNone(render(visit.replace(' och deras anhöriga', ' utan deras anhöriga'), 'vi'))
        self.assertIsNone(render(visit.replace('patienter och', 'patienter eller'), 'vi'))
        self.assertIsNone(render(focus.replace('ständigt', 'inte'), 'vi'))
        para = 'En inledning. ' + visit + ' ' + focus + '\xa0' + fit
        parts = reviewed_description_parts(para, 'platsbanken')
        self.assertEqual(''.join(parts), para)
        self.assertTrue({visit, focus, fit}.issubset(part.strip() for part in parts))

        with Flask(__name__).app_context():
            for lang in LANGUAGES:
                source = visit + ' ' + focus
                row = {'source': 'platsbanken', 'description': source}
                listing_translation.translate_listings([row], lang)
                self.assertTrue(row['translation']['complete'], lang)
                self.assertIn(terms['patient_centered_work'][lang], row['translation']['fields']['description'])
                self.assertEqual(row['description'], source)

    def test_swedish_care_roles_and_units_preserve_scope(self):
        from utils.site_language import ui_text
        from utils.swedish_assignments import care_unit

        cases = [
            ('Socialsekreterare till IFO:s vuxenmottagning', 'Social services caseworker',
             'Adult intake, individual and family social services (IFO)', ''),
            ('Dietist till Rehabkliniken, Region Blekinge', 'Dietitian', 'Rehabilitation clinic', ' · Region Blekinge'),
            ('Socialsekreterare till Individ- och familjeomsorgen, Kramfors kommun', 'Social services caseworker',
             'Individual and family social services', ' · Kramfors kommun'),
            ('Dietist till barnavdelningen 12', 'Dietitian', 'Pediatric ward', ' 12'),
        ]
        for lang in LANGUAGES:
            for source, role, unit, suffix in cases:
                actual = fixed_translation(listing_field({'source': 'platsbanken', 'title': source}, 'title'), lang)
                term = fixed_translation(listing_field({'title': role}, 'title'), lang)
                self.assertEqual(actual, term + ' · ' + ui_text(lang, unit) + suffix)
        self.assertIsNone(care_unit('till barnavdelningen eller annan enhet', 'vi'))
        self.assertIsNone(care_unit('till IFO:s ungdomsmottagning', 'vi'))

    def test_swedish_care_credentials_preferences_and_contract_dates(self):
        from utils.published_fields import reviewed_description_parts
        from utils.site_language import ui_text

        def translated(text, lang):
            return fixed_translation(listing_field({'source': 'platsbanken', 'description': text}, 'description'), lang)

        contract = ('Tillträde tidigast 1 februari 2027  eller enligt överenskommelse till och med 2027-12-31')
        licence = 'Du ska vara legitimerad dietist, gärna med erfarenhet av yrket och patientgrupperna.'
        for lang in LANGUAGES:
            self.assertIn(ui_text(lang, 'Experience in this profession and with these patient groups is preferred.'),
                          translated(licence, lang))
            self.assertTrue(translated('Du måste vara legitimerad tandläkare.', lang))
            self.assertTrue(translated('Krav: Utbildning som dietist.', lang))
            extension = ui_text(lang, 'An extension may be possible.')
            self.assertIn(extension, translated(contract + ' med eventuell möjlighet till förlängning.', lang))
            self.assertNotIn(extension, translated(contract + '.', lang))
        self.assertIsNone(translated(contract.replace('2027-12-31', '2027-01-31') + '.', 'vi'))
        self.assertIsNone(translated('Du behöver inte vara legitimerad dietist.', 'vi'))
        self.assertIsNone(reviewed_description_parts('Det innebär inte att du ska vara legitimerad dietist.', 'platsbanken'))
        mixed = 'Allmänt, bl.a. om tjänsten.  ' + licence + ' Avdelning 12.'
        parts = reviewed_description_parts(mixed, 'platsbanken')
        self.assertEqual(''.join(parts), mixed)
        self.assertIn('Allmänt, bl.a. om tjänsten.', parts)

    def test_eeas_country_placements_on_cards_and_details(self):
        # Source titles captured before expiry. The shorter heading does not
        # say anything about funding, the applicant's degree or two vacancies.
        guinean = "Stage subventionné pour jeunes diplômés au sein de la Délégation de l’UE en République de Guinée"
        cabo = "Trainee at the Political, Press and Information section of the EU Delegation to Cabo Verde"
        terms = {
            "en": ("Funded traineeship for young graduates", "Republic of Guinea", "Trainee at", "Cabo Verde", "Press"),
            "cs": ("Financovaná stáž", "Guinejské republice", "Stážista", "Kapverdách", "tisk"),
            "de": ("Gefördertes Praktikum", "Republik Guinea", "Praktikant", "Cabo Verde", "Presse"),
            "es": ("prácticas con financiación", "República de Guinea", "Persona en prácticas", "Cabo Verde", "Prensa"),
            "fr": ("Stage subventionné", "République de Guinée", "Stagiaire", "Cap-Vert", "presse"),
            "ms": ("latihan amali yang dibiayai", "Republik Guinea", "Pelatih", "Cabo Verde", "Akhbar"),
            "vi": ("thực tập có tài trợ", "tại Cộng hòa Guinea", "Thực tập sinh", "tại Cabo Verde", "Báo chí"),
            "ja": ("助成金付き", "ギニア共和国", "研修生", "カーボベルデ", "報道"),
            "zh-Hans": ("提供资助", "几内亚共和国", "实习生", "佛得角", "新闻"),
            "zh-Hant": ("提供補助", "幾內亞共和國", "實習生", "維德角", "新聞"),
        }
        expected_vi = {
            "eeasgn": "Chương trình thực tập có tài trợ dành cho người mới tốt nghiệp – "
                      "Phái đoàn Liên minh châu Âu tại Cộng hòa Guinea",
            "eeascv": "Thực tập sinh – Ban Chính trị, Báo chí và Thông tin, Phái đoàn Liên minh châu Âu tại Cabo Verde",
        }
        self.assertEqual(set(terms), set(LANGUAGES))
        with patch.object(listing_translation, "translations_for", return_value={}) as remote, \
                patch.object(listing_translation, "local_translations", return_value={}) as local:
            for source, title, original in (("eeasgn", guinean, "fr"), ("eeascv", cabo, "en")):
                for lang, markers in terms.items():
                    for summary in (True, False):
                        with self.subTest(source=source, lang=lang, summary=summary):
                            row = dict(source=source, title=title, apply_url="https://example.org/" + source,
                                       application_method="publisher")
                            before = row.copy()
                            listing_translation.translate_listings([row], lang, summary=summary)
                            self.assertEqual({k: row[k] for k in before}, before)
                            outcome = row["translation"]
                            self.assertTrue(outcome["reviewed"] and outcome["complete"])
                            self.assertFalse(outcome["missing"])
                            self.assertEqual("title" in outcome["fields"], lang != original)
                            result = outcome["fields"].get("title", title)
                            self.assertTrue(facts_preserved(title, result))
                            for term in (markers[:2] if source == "eeasgn" else markers[2:]):
                                self.assertIn(term, result)
                            if source == "eeascv":
                                self.assertNotIn(markers[0], result)
                            if lang == "vi":
                                self.assertEqual(result, expected_vi[source])
            self.assertFalse(any(c.args[0] for c in remote.call_args_list + local.call_args_list))

    def test_eeas_country_title_variants_and_independent_department(self):
        french = "Stage subventionné pour jeunes diplômés au sein de la Délégation de l'Union européenne en Norvège"
        english = "Trainee at the Trade & Agriculture Section of the European Union Delegation in Cuba"
        for source, title, extracted in (
                ("eeasno", normalize("NFD", french), "tại Na Uy"),
                ("eeascu", english.replace(" ", "\u00a0"), "Ban Thương mại và Nông nghiệp, Phái đoàn Liên minh châu Âu tại Cuba")):
            field = listing_field({"source": source, "title": title}, "title")
            self.assertIn(extracted, fixed_translation(field, "vi"))
            for lang in LANGUAGES:
                self.assertIsNotNone(fixed_translation(field, lang), lang)
        self.assertEqual(fixed_translation(listing_field({"source": "eeasno", "title": french}, "title"), "fr"), french)

    def test_eeas_unverified_place_travel_and_qualifiers_are_not_rewritten(self):
        french = "Stage subventionné pour jeunes diplômés au sein de la Délégation de l’UE en République de Guinée"
        english = "Trainee at the Political, Press and Information section of the EU Delegation to Cabo Verde"
        controls = (
            ("eeascv", "Travel to Cabo Verde for a meeting at the EU Delegation"),
            ("eeasgn", "La délégation se rend en République de Guinée"),
            ("eeascv", english.replace("Trainee", "Travel")),
            ("eeascv", english.replace("Cabo Verde", "Unknown host")),
            ("eeascv", english.replace("Cabo Verde", "Cuba")),
            ("eeascv", english.replace("Political, Press and Information", "Unknown")),
            ("eeascv", english.replace("section", "section (acting)")),
            ("eeascv", english + " and Senegal"),
            ("eeascv", english + " – unpaid option"),
            ("eeasgn", french + " (six mois)"),
            ("eeasgn", french.replace("subventionné", "non subventionné")),
            ("eeasgn", french.replace("Guinée", "Guinée équatoriale")),
            ("eeasgn", french.replace("en République", "vers la République")),
            ("eeasno", french), ("eeaswto", english), ("local", english), ("local", french),
        )
        for source, title in controls:
            field = listing_field({"source": source, "title": title}, "title")
            for lang in LANGUAGES:
                with self.subTest(source=source, title=title, lang=lang):
                    self.assertIsNone(fixed_translation(field, lang))

    def test_eeas_title_does_not_mark_untranslated_conditions_complete(self):
        # Synthetic source details exercise partial translation without
        # creating a second vacancy or claiming to have translated the body.
        examples = (
            ("eeasgn", "Stage subventionné pour jeunes diplômés au sein de la Délégation de l’UE en République de Guinée",
             "Nationalité guinéenne requise, allocation mensuelle."),
            ("eeascv", "Trainee at the Political, Press and Information section of the EU Delegation to Cabo Verde",
             "One funded placement, possible starts 2027-04-01 or 2027-10-01."),
        )
        with patch.object(listing_translation, "translations_for", return_value={}), \
                patch.object(listing_translation, "local_translations", return_value={}):
            for source, title, body in examples:
                row = dict(source=source, title=title, description=body, apply_url="https://example.org/" + source)
                before = row.copy()
                listings = listing_translation.translate_listings([row], "vi")
                self.assertEqual(len(listings), 1)
                self.assertEqual({k: row[k] for k in before}, before)
                status = row["translation"]
                self.assertFalse(status["complete"])
                self.assertEqual(status["missing"], ["description"])
                self.assertEqual(set(status["fields"]), {"title"})

    def test_eeas_grant_summary_requires_explicit_citizenship_and_monthly_support(self):
        body = "Stage réservé aux citoyens guinéens. Une subvention mensuelle est prévue."
        markers = {
            "en": ("only to Guinean citizens", "monthly grant"),
            "cs": ("pouze občanům Guineje", "měsíčním příspěvkem"),
            "de": ("Nur Personen mit guineischer Staatsangehörigkeit", "monatlicher Zuschuss"),
            "es": ("reservadas a personas con nacionalidad guineana", "ayuda mensual"),
            "fr": ("réservé aux citoyens guinéens", "subvention mensuelle"),
            "ms": ("hanya terbuka kepada warganegara Guinea", "elaun bulanan"),
            "vi": ("chỉ dành cho công dân Guinea", "trợ cấp hằng tháng"),
            "ja": ("ギニア国籍の方に限られます", "毎月、助成金"),
            "zh-Hans": ("仅限几内亚公民", "每月提供补助"),
            "zh-Hant": ("僅限幾內亞公民", "每月提供補助"),
        }
        field = listing_field({"source": "eeasgn", "description": body}, "description")
        self.assertEqual(set(markers), set(LANGUAGES))
        for lang, checks in markers.items():
            rendered = fixed_translation(field, lang)
            for part in checks:
                self.assertIn(part, rendered)
            self.assertTrue(facts_preserved(body, rendered))
            self.assertEqual(fixed_translation(field._replace(text=normalize("NFD", body)), lang),
                             normalize("NFD", body) if lang == "fr" else rendered)
        self.assertEqual(fixed_translation(field, "fr"), body)
        self.assertIn("công dân Cuba", fixed_translation(
            field._replace(source="eeascu", text=body.replace("guinéens", "cubains")), "vi"))
        for other in ("local", "eeascv", "eeaswto"):
            self.assertIsNone(fixed_translation(field._replace(source=other), "vi"))
        for text in (body.replace("guinéens", "cubains"), body.replace("citoyens", "résidents"),
                     body.replace("mensuelle", "annuelle"), body.replace("subvention", "rémunération"),
                     body.replace("est prévue", "n’est pas prévue"), body + " Sous conditions.",
                     body.replace("mensuelle", "mensuelle de 500 EUR"), body.split(".")[0] + "."):
            self.assertIsNone(fixed_translation(field._replace(text=text), "vi"), text)

    def test_eeas_funded_placements_name_the_host_mission_in_vietnamese(self):
        original = "Funded traineeship for young graduates at the EU Delegation to "
        heading = "Chương trình thực tập có tài trợ dành cho người mới tốt nghiệp – Phái đoàn Liên minh châu Âu tại "
        for source, title, expected in (
            ("eeascu", "EEAS Vacancy: " + original + "CUBA - Political, Press and Information Section",
             "Thông báo tuyển dụng của EEAS: " + heading + "Cuba (Ban Chính trị, Báo chí và Thông tin)"),
            ("eeasmk", original + "North Macedonia", heading + "Bắc Macedonia"),
            ("eeasno", original + "Norway", heading + "Na Uy"),
        ):
            for summary in (True, False):
                row = {"source": source, "title": title}
                with self.subTest(source=source, summary=summary), Flask(__name__).app_context():
                    listing_translation.translate_listings([row], "vi", summary=summary)
                    self.assertEqual(row["title"], title)
                    self.assertEqual(row["translation"]["fields"]["title"], expected)
                    self.assertTrue(row["translation"]["reviewed"])
        for source, title in (
            ("eeasno", original + "Norway and Iceland"),
            ("eeascu", original + "CUBA - Unpaid alternative"),
            ("eeascu", "EU delegation travels to Cuba"),
            ("platsbanken", original + "Norway"),
        ):
            self.assertIsNone(fixed_translation(listing_field({"source": source, "title": title}, "title"), "vi"))

    def test_named_hiring_sections_keep_role_specialty_and_department_distinct(self):
        from utils.translation_text import institutional_section_title

        examples = (
            # Both original titles are published EEAS Washington notices.
            ('eeasus', 'Policy Officer (Energy), Global Issues & Innovation (GIN) Section',
             'Chuyên viên chính sách năng lượng, Ban Các vấn đề toàn cầu và Đổi mới (GIN)'),
            ('eeasus', 'Secretary in the Trade & Agriculture Section',
             'Thư ký tại Ban Thương mại và Nông nghiệp'),
            # Compositional regression fixtures: change the role, join and
            # source without changing the known institutional meaning.
            ('eeasnz', 'Senior Policy Officer (Energy) – Global Issues and Innovation (GIN) Section',
             'Chuyên viên chính sách cấp cao năng lượng, Ban Các vấn đề toàn cầu và Đổi mới (GIN)'),
            ('eeascu', 'Secretary in the Political, Press and Information Section',
             'Thư ký tại Ban Chính trị, Báo chí và Thông tin'),
            ('local', 'Secretary in the Trade and Agriculture Section',
             'Thư ký tại Ban Thương mại và Nông nghiệp'),
        )
        with Flask(__name__).app_context():
            for source, original, expected in examples:
                field = listing_field({'source': source, 'title': original}, 'title')
                self.assertEqual(institutional_section_title(field, 'vi'), expected, original)
                self.assertEqual(institutional_section_title(field, 'en'), original)
                self.assertTrue(facts_preserved(original, expected))
                for lang in LANGUAGES:
                    rendered = institutional_section_title(field, lang)
                    self.assertIsNotNone(rendered, (lang, original))
                    self.assertTrue(facts_preserved(original, rendered), (lang, rendered))
                    if '(GIN)' in original:
                        self.assertEqual(rendered.count('(GIN)'), 1, (lang, rendered))
                    if lang != 'en':
                        self.assertNotIn('Policy Officer', rendered)
                        self.assertNotIn('Trade & Agriculture Section', rendered)
                    for summary in (True, False):
                        multilingual = {'source': source, 'title': original}
                        listing_translation.translate_listings([multilingual], lang, summary=summary)
                        self.assertEqual(multilingual['title'], original)
                        self.assertEqual(multilingual['translation']['fields'].get('title', original), rendered)
                        self.assertTrue(multilingual['translation']['complete'])
                for summary in (True, False):
                    row = {'source': source, 'title': original}
                    listing_translation.translate_listings([row], 'vi', summary=summary)
                    self.assertEqual(row['title'], original)
                    translation = row['translation']
                    self.assertEqual(translation['fields']['title'], expected)
                    self.assertTrue(translation['complete'] and translation['reviewed'])
        for original in (
            'Policy Officer (Climate), Global Issues & Innovation (GIN) Section',
            'Secretary in the Unreviewed Section',
            'Secretary in Section 2 of the handbook',
            'Secretary in the Trade & Agriculture Section 2',
            'Secretary in the Trade & Agriculture Section (temporary)',
            'Policy Officer (Energy), Global Issues & Innovation (gin) Section',
            'Read the Trade & Agriculture Section',
            'Secretary or Policy Officer in the Trade & Agriculture Section',
        ):
            field = listing_field({'source': 'eeasus', 'title': original}, 'title')
            self.assertIsNone(institutional_section_title(field, 'vi'), original)
        self.assertIsNone(institutional_section_title(
            listing_field({'source': 'eeasus', 'description': examples[1][1]}, 'description'), 'vi'))

    def test_eeas_political_section_and_local_agent_grades(self):
        # Live EEAS titles on December 23, 2026: Washington 211648 showed
        # "Nhân viên chính trị trong bộ phận chính trị" and Moldova 197136
        # rendered Local Agent as "đại lý" (a sales agent or dealer).
        examples = (
            ('eeasus', 'Political Officer in the Political Section', 'Chuyên viên chính trị tại Ban Chính trị'),
            ('eeascu', 'Secretary in the Political Section', 'Thư ký tại Ban Chính trị'),
            ('eeasmd', 'SECRETARY - LOCAL AGENT GROUP III', 'Thư ký – Nhân viên địa phương, nhóm III'),
            ('eeasus', 'Political Officer – Local Agent Group I', 'Chuyên viên chính trị – Nhân viên địa phương, nhóm I'),
        )
        with Flask(__name__).app_context():
            for source, original, expected in examples:
                field = listing_field({'source': source, 'title': original}, 'title')
                self.assertEqual(fixed_translation(field, 'vi'), expected, original)
                self.assertEqual(fixed_translation(field, 'en'), original)
                for lang in LANGUAGES:
                    rendered = fixed_translation(field, lang)
                    self.assertIsNotNone(rendered, (lang, original))
                    self.assertTrue(facts_preserved(original, rendered), (lang, rendered))
                    if lang != 'en':
                        self.assertNotIn('LOCAL AGENT', rendered.upper())
                        self.assertNotIn('Political', rendered)
                    if 'GROUP' in original.upper():
                        self.assertIn(original.split()[-1].upper(), rendered)
                row = {'source': source, 'title': original}
                listing_translation.translate_listings([row], 'vi')
                self.assertEqual(row['title'], original)
                self.assertEqual(row['translation']['fields']['title'], expected)
                self.assertTrue(row['translation']['complete'] and row['translation']['reviewed'])
                self.assertNotIn('đại lý', expected)
            for source, original in (
                    ('local', 'Political Officer'),
                    ('local', 'SECRETARY - LOCAL AGENT GROUP III'),
                    ('eeasus', 'Political Officer'),
                    ('eeasus', 'Political Officer in the Unreviewed Section'),
                    ('eeasmd', 'SECRETARY - LOCAL AGENT GROUP VII'),
                    ('eeasmd', 'SECRETARY - LOCAL AGENT GROUP III (temporary)'),
                    ('eeasmd', 'UNKNOWN ROLE - LOCAL AGENT GROUP III'),
                    ('eeasmd', 'SECRETARY OR DRIVER - LOCAL AGENT GROUP III'),
                    ('eeasmd', 'Travel agent - Local Agent Group II'),
                    # The long Jordan form is reviewed only with a reviewed role and unit.
                    ('eeasjo', 'BUDGET AND ACCOUNTS OFFICER LOCAL AGENT GROUP I JOB POSITION NUMBER 231201'
                               '– PROCUREMENT SECTION'),
                    ('eeasjo', 'CHAUFFEUR MECHANIC LOCAL AGENT GROUP I JOB POSITION NUMBER 231201'
                               '– FINANCE AND CONTRACTS AND AUDIT SECTION'),
            ):
                field = listing_field({'source': source, 'title': original}, 'title')
                with self.subTest(source=source, original=original):
                    self.assertIsNone(fixed_translation(field, 'vi'))

    def test_reviewed_short_swedish_care_titles(self):
        with Flask(__name__).app_context():
            for title, expected in (
                    ('Specialistundersköterska till Boken', 'Phụ tá điều dưỡng chuyên khoa · till Boken'),
                    ('Undersköterskor till vård- och omsorgsboende', 'Phụ tá điều dưỡng · Viện dưỡng lão')):
                row = {'source': 'platsbanken', 'title': title}
                with patch.object(listing_translation, 'translations_for', return_value={}), \
                        patch.object(listing_translation, 'local_translations', return_value={}):
                    listing_translation.translate_listings([row], 'vi')
                self.assertEqual(row['translation']['fields']['title'], expected)
                self.assertEqual(row['title'], title)

    def test_swedish_till_destination_is_not_travel_in_vietnamese(self):
        # Live: "Svetsare till laxfabrik i norra Norge" → "Thợ hàn · đến nhà máy cá hồi …".
        row = {'source': 'platsbanken', 'title': 'Svetsare till laxfabrik i norra Norge'}
        tail = 'đến nhà máy cá hồi ở miền bắc Na Uy'
        with Flask(__name__).app_context(), \
                patch.object(listing_translation, 'translations_for', return_value={}), \
                patch.object(listing_translation, 'local_translations',
                             side_effect=lambda fields, target, **_: {f: tail for f in fields if f.kind == 'title_qualifier'}):
            listing_translation.translate_listings([row], 'vi')
        rendered = row['translation']['fields']['title']
        self.assertNotIn('đến', rendered)
        self.assertIn('làm việc tại nhà máy cá hồi', rendered)

    def test_policy_portfolios_preserve_role_and_each_explicit_area(self):
        from utils.translation_text import policy_portfolio_title

        examples = {
            "Policy Officer (Connectivity, Energy)": {
                "en": "Policy Officer (Connectivity, Energy)",
                "cs": "Pracovník pro tvorbu politik (Propojenost infrastruktury, Energetika)",
                "de": "Referent für Politikentwicklung (Infrastrukturvernetzung, Energie)",
                "es": "Especialista en políticas (Conectividad de infraestructuras, Energía)",
                "fr": "Chargé de mission en politiques publiques (Connectivité des infrastructures, Énergie)",
                "ms": "Pegawai dasar (Kesalinghubungan infrastruktur, Tenaga)",
                "vi": "Chuyên viên chính sách (Kết nối hạ tầng, Năng lượng)",
                "ja": "政策担当官（インフラ連結性、エネルギー）",
                "zh-Hans": "政策专员（基础设施互联互通、能源）",
                "zh-Hant": "政策專員（基礎設施互聯互通、能源）",
            },
        }
        with Flask(__name__).app_context():
            for original, expected in examples.items():
                self.assertEqual(set(expected), set(LANGUAGES))
                for source in ("enestam", "eeasus", "local"):
                    for lang, value in expected.items():
                        field = listing_field({"source": source, "title": original}, "title")
                        self.assertEqual(policy_portfolio_title(field, lang), value)
                        self.assertTrue(facts_preserved(original, value))
                        for summary in (True, False):
                            row = {"source": source, "title": original}
                            listing_translation.translate_listings([row], lang, summary=summary)
                            self.assertEqual(row["title"], original)
                            self.assertEqual(row["translation"]["fields"].get("title", original), value)
                            self.assertTrue(row["translation"]["complete"])
        def title(text, target="vi"):
            return policy_portfolio_title(listing_field({"source": "local", "title": text}, "title"), target)
        self.assertEqual(title("Senior Policy Officer (Energy, Digital Connectivity)"),
                         "Chuyên viên chính sách cấp cao (Năng lượng, Kết nối số)")
        self.assertEqual(title("Policy Officer (Renewable Energy, Connectivity)"),
                         "Chuyên viên chính sách (Năng lượng tái tạo, Kết nối hạ tầng)")
        self.assertEqual(title("Policy Officer (Energy)"), "Chuyên viên chính sách (Năng lượng)")
        for unknown in ("Policy Officer (Connectivity, Unknown portfolio)",
                        "Policy Officer (Connectivity, Connectivity)",
                        "Policy Officer (Connectivity or Energy)",
                        "Policy Officer (Energy,)",
                        "Policy Officer (Energy, Connectivity) (Engels)",
                        "Policy Officer (Energy), Trade & Agriculture Section",
                        "Policy Officer (Energy, Connectivity) - temporary",
                        "Network Engineer (Connectivity, Energy)",
                        "Policy Officer (Connectivity, Energy, B2)",
                        "Policy Officer (Energy and transport)"):
            self.assertIsNone(title(unknown), unknown)

    def test_institutional_hiring_titles_have_reviewed_all_language_senses(self):
        from utils.translation_text import institutional_section_title

        original = 'Policy Officer (Energy), Global Issues & Innovation (GIN) Section'
        terms = {
            'cs': ('Pracovník pro tvorbu politik', 'energetika', 'Oddělení globálních otázek'),
            'de': ('Referent für Politikentwicklung', 'Energie', 'Abteilung Globale Fragen'),
            'es': ('Especialista en políticas', 'energía', 'Sección de Asuntos Globales'),
            'fr': ('Chargé de mission en politiques publiques', 'énergie', 'Section des enjeux mondiaux'),
            'ms': ('Pegawai dasar', 'tenaga', 'Bahagian Isu Global'),
            'vi': ('Chuyên viên chính sách', 'năng lượng', 'Ban Các vấn đề toàn cầu'),
            'ja': ('政策担当官', 'エネルギー', 'グローバル課題'),
            'zh-Hans': ('政策专员', '能源', '全球议题'),
            'zh-Hant': ('政策專員', '能源', '全球議題'),
        }
        field = listing_field({'source': 'eeasus', 'title': original}, 'title')
        for lang, (role, specialty, unit) in terms.items():
            value = institutional_section_title(field, lang)
            for part in (role, specialty, unit, '(GIN)'):
                self.assertIn(part, value, lang)
            self.assertLess(value.index(role), value.index(unit), lang)
            self.assertNotIn('Policy Officer', value, lang)
            self.assertNotIn('(金)', value, lang)
            self.assertIsNone(institutional_section_title(
                field._replace(text='Policy Officer (Energy), Section 2 of the handbook'), lang))

    def test_eeas_plural_placements_distinguish_missions_and_departments(self):
        opening = "Funded traineeships for young graduates at the EU Delegation to "
        intro = "Các vị trí thực tập có tài trợ dành cho người mới tốt nghiệp"
        for source, host, suffix in (
            ("eeasungeneva", "the United Nations and other international organisations in Geneva - Multiple sections",
             " tại nhiều bộ phận của Phái đoàn Liên minh châu Âu bên cạnh Liên Hợp Quốc và các tổ chức quốc tế khác tại Geneva"),
            ("eeasch", "Switzerland and Liechtenstein", " – Phái đoàn Liên minh châu Âu phụ trách Thụy Sĩ và Liechtenstein"),
            ("eeasis", "Iceland", " – Phái đoàn Liên minh châu Âu tại Iceland"),
        ):
            field = listing_field({"source": source, "title": opening + host}, "title")
            self.assertEqual(fixed_translation(field, "vi"), intro + suffix)
        field = listing_field({"source": "eeasgy", "title": opening.replace("traineeships", "traineeship")
                               + "Guyana, Suriname and CARICOM"}, "title")
        self.assertIn("phụ trách Guyana, Suriname và Cộng đồng Caribe (CARICOM)", fixed_translation(field, "vi"))

    def test_funded_placements_at_international_organizations_on_cards_and_details(self):
        prefix = "Funded traineeship for young graduates at the EU "
        wto = prefix + "Permanent Mission to the World Trade Organization"
        un = prefix.replace("traineeship", "traineeships") + (
            "Delegation to the United Nations and other international organisations in Geneva - Multiple sections")
        # Independent checks for the opportunity, accreditation, permanent status and sections.
        terms = {
            "cs": ("Financovaná stáž", "Stálá mise", "při Světové obchodní organizaci", "Více oddělení"),
            "de": ("Gefördertes Praktikum", "Ständige Vertretung", "bei der Welthandelsorganisation", "Mehrere Abteilungen"),
            "es": ("prácticas con financiación", "Misión Permanente", "ante la Organización Mundial del Comercio", "Varios departamentos"),
            "fr": ("Stage financé", "Mission permanente", "auprès de l’Organisation mondiale du commerce", "Plusieurs services"),
            "ms": ("latihan amali yang dibiayai", "Perwakilan Tetap", "Pertubuhan Perdagangan Dunia", "Beberapa bahagian"),
            "vi": ("Chương trình thực tập có tài trợ", "Phái đoàn thường trực", "bên cạnh Tổ chức Thương mại Thế giới", "tại nhiều bộ phận"),
            "ja": ("助成金付きインターンシップ", "常駐代表部", "世界貿易機関", "複数の部署"),
            "zh-Hans": ("实习岗位（提供资助）", "欧盟常驻", "世界贸易组织", "多个部门"),
            "zh-Hant": ("提供補助的應屆畢業生實習職缺", "歐盟常駐", "世界貿易組織", "多個部門"),
        }
        self.assertEqual(set(terms), set(LANGUAGES) - {"en"})
        with Flask(__name__).app_context():
            for language in LANGUAGES:
                for summary in (True, False):
                    for source, original in (("eeaswto", wto), ("eeasungeneva", un)):
                        row = {"source": source, "title": original}
                        with self.subTest(source=source, language=language, summary=summary):
                            listing_translation.translate_listings([row], language, summary=summary)
                            self.assertEqual(row["title"], original)
                            outcome = row["translation"]
                            self.assertTrue(outcome["complete"] and outcome["reviewed"])
                            if language == "en":
                                self.assertNotIn("title", outcome["fields"])
                                continue
                            heading = outcome["fields"]["title"]
                            if original == wto:
                                for term in terms[language][:3]:
                                    self.assertIn(term, heading)
                            else:
                                self.assertIn(terms[language][3], heading)
                                self.assertNotIn(terms[language][1], heading)
        field = listing_field({"source": "eeaswto", "title": wto}, "title")
        variant = wto.replace("Permanent Mission", "Delegation").replace("Organization", "Organisation")
        self.assertEqual(fixed_translation(field._replace(text=variant), "vi"),
                         "Chương trình thực tập có tài trợ dành cho người mới tốt nghiệp – "
                         "Phái đoàn Liên minh châu Âu bên cạnh Tổ chức Thương mại Thế giới")
        for text in (wto.replace("Funded", "Unfunded"), wto + " Foundation", wto + " - Applications closed"):
            self.assertIsNone(fixed_translation(field._replace(text=text), "vi"))
        self.assertIsNone(fixed_translation(field._replace(source="platsbanken"), "vi"))

    def test_tutor_headlines_keep_subject_location_and_published_frequency(self):
        for title, expected in (
            ("Allakando läxhjälp Upplands Väsby, privatlärare, Matematik", "Gia sư môn Toán tại Upplands Väsby · Allakando"),
            ("Allakando läxhjälp Ronneby, privatlärare 2 lektioner/vecka, Matematik",
             "Gia sư môn Toán tại Ronneby · Allakando · 2 buổi/tuần"),
            ("Allakando läxhjälp, Höganäs, privatlärare 1-2 lektioner/vecka, Franska",
             "Gia sư tiếng Pháp tại Höganäs · Allakando · 1-2 buổi/tuần"),
        ):
            row = {"source": "platsbanken", "company": "Allakando AB", "title": title}
            self.assertEqual(fixed_translation(listing_field(row, "title"), "vi"), expected)
            self.assertIsNone(fixed_translation(listing_field(dict(row, company="Other employer"), "title"), "vi"))
        row["title"] = "Allakando läxhjälp Ronneby, privatlärare, Matematik eller Spanska"
        self.assertIsNone(fixed_translation(listing_field(row, "title"), "vi"))

    def test_dutch_police_trainees_and_employer_nationality_requirement(self):
        title = listing_field({"source": "rcnbq", "title": "KPCN Aspirant Agenten"}, "title")
        self.assertEqual(fixed_translation(title, "en"), "Police recruits · KPCN")
        self.assertEqual(fixed_translation(title, "vi"), "Học viên cảnh sát · KPCN")
        for wording in ("Nederlandse nationaliteit.", "Het Nederlanderschap."):
            field = listing_field({"source": "rcnbq", "description": wording}, "description")
            for language in LANGUAGES:
                self.assertTrue(fixed_translation(title, language))
                self.assertIsNotNone(fixed_translation(field, language))
            self.assertEqual(fixed_translation(field, "vi"), "Ứng viên phải có quốc tịch Hà Lan.")
            self.assertIsNone(fixed_translation(field._replace(text=wording.rstrip(".") + " is een pré."), "vi"))

    def test_recruitment_contact_and_identifier_lines_keep_original_values(self):
        row = {"source": "platsbanken", "company": "Nouryon Surface Chemistry AB", "description":
               "If you have any questions about the recruitment process or your application or need assistance, please contact: jobs@example.org"}
        field = listing_field(row, "description")
        self.assertEqual(fixed_translation(field, "vi"),
            "Nếu có thắc mắc về quy trình tuyển dụng hoặc hồ sơ ứng tuyển, hay cần hỗ trợ, bạn vui lòng liên hệ: jobs@example.org")
        for text in ("Unionen: Anna Svensson – anna@example.org", "Akademikerna: Jon Larsson – jon@example.org",
                     "#WeAreNouryon #GrowWithUs"):
            for language in LANGUAGES:
                self.assertEqual(fixed_translation(field._replace(text=text), language), text)
        for text in ("Unionen: Anna söker förstärkning", "#WeAreNouryon – Join our team"):
            self.assertIsNone(fixed_translation(field._replace(text=text), "vi"))

    def test_simplified_chinese_cnc_and_workplace_lines_preserve_source_facts(self):
        for source, title in (("uradprace", "Obsluha CNC stroje (m/ž)"),
                              ("platsbanken", "Vi söker en CNC-operatör"),
                              ("leforem", "CNC Operator (F/H/X)")):
            rendered = fixed_translation(listing_field({"source": source, "title": title}, "title"), "zh-Hans")
            self.assertIn("数控（CNC）机床操作员", rendered)
            self.assertTrue(facts_preserved(title, rendered))
        for text, expected in (("Location: Södra Vi, Vimmerby, Sweden", "Nơi làm việc: Södra Vi, Vimmerby, Thụy Điển"),
                               ("Location: Oslo, Norway", "Nơi làm việc: Oslo, Na Uy")):
            field = listing_field({"source": "platsbanken", "description": text}, "description")
            self.assertEqual(fixed_translation(field, "vi"), expected)
            self.assertEqual(fixed_translation(field, "en"), text)

    def test_lean_engineering_preserves_industry_and_technical_occupation(self):
        examples = (
            ("Lean Engineer – Automotive", "Kỹ sư cải tiến quy trình theo phương pháp Lean · Ngành ô tô"),
            ("Lean Manufacturing Engineer – Manufacturing", "Kỹ sư sản xuất tinh gọn (Lean) · Ngành sản xuất"),
        )
        for original, expected in examples:
            field = listing_field({"source": "platsbanken", "title": original}, "title")
            self.assertEqual(fixed_translation(field, "vi"), expected)
            for language in LANGUAGES:
                result = fixed_translation(field, language)
                self.assertIsNotNone(result, (original, language))
                self.assertTrue(facts_preserved(original, result))
        self.assertIsNone(fixed_translation(listing_field({"title": "Lean Engineer – Automotive or Sales"}, "title"), "vi"))

    def test_swedish_subject_and_taiwan_cost_accounting_titles(self):
        examples = (
            ("platsbanken", "Gymnasielärare i svenska", "Giáo viên môn tiếng Thụy Điển ở bậc THPT"),
            ("platsbanken", "Gymnasielärare i matematik", "Giáo viên môn toán ở bậc THPT"),
            ("taiwanjobs", "成本會計（台北）", "Kế toán chi phí · Đài Bắc"),
            ("taiwanjobs", "成本會計（高雄）", "Kế toán chi phí · Cao Hùng"),
        )
        for source, original, expected in examples:
            field = listing_field({"source": source, "title": original}, "title")
            self.assertEqual(fixed_translation(field, "vi"), expected)
            for target in LANGUAGES:
                self.assertIsNotNone(fixed_translation(field, target), (original, target))
                self.assertTrue(facts_preserved(original, fixed_translation(field, target)))
        self.assertFalse(plausible_output(examples[0][1], "Giáo viên trung học ở Thụy Điển", "vi"))
        self.assertTrue(plausible_output(examples[0][1], examples[0][2], "vi"))
        self.assertIsNone(fixed_translation(listing_field({"source": "platsbanken",
            "title": "Gymnasielärare i svenska och engelska"}, "title"), "vi"))

    def test_french_heavy_vehicle_mechanics_are_not_mechanisms(self):
        from utils.site_language import LANGUAGES
        examples = (
            ("Mécanicien PL - SDIS de La Réunion", "Thợ sửa xe hạng nặng · SDIS de La Réunion"),
            ("Mécanicienne PL - SDIS de la Guadeloupe", "Thợ sửa xe hạng nặng · SDIS de la Guadeloupe"),
            ("Mécanicien(ne) PL", "Thợ sửa xe hạng nặng"),
            ("Mécanicien poids lourds", "Thợ sửa xe hạng nặng"),
        )
        for original, expected in examples:
            field = listing_field({"source": "choisirpublic", "title": original}, "title")
            self.assertEqual(fixed_translation(field, "vi"), expected)
            for target in LANGUAGES:
                with self.subTest(original=original, target=target):
                    self.assertIsNotNone(fixed_translation(field, target))
                    self.assertTrue(facts_preserved(original, fixed_translation(field, target)))
        self.assertEqual(fixed_translation(listing_field({"source": "choisirpublic",
            "title": examples[0][0]}, "title"), "zh-Hans"), "重型车辆维修技师 · SDIS de La Réunion")
        self.assertIsNone(fixed_translation(listing_field({"source": "choisirpublic",
            "title": "Mécanicien PL - permis obligatoire"}, "title"), "vi"))
        self.assertIsNone(fixed_translation(listing_field({"source": "choisirpublic", "title": "PL"}, "title"), "vi"))
        self.assertFalse(plausible_output(examples[0][0], "Cơ chế PL - SDIS de La Réunion", "vi"))
        self.assertFalse(plausible_output(examples[0][0], "系统性PL - 留尼汪岛", "zh-Hans"))
        self.assertTrue(plausible_output(examples[0][0], examples[0][1], "vi"))
        self.assertTrue(plausible_output(examples[0][0], "Heavy vehicle mechanic · SDIS de La Réunion", "en"))

    def test_human_resources_titles_distinguish_specialist_and_seniority(self):
        examples = (
            ("HR Business Partner", "Chuyên viên đối tác nhân sự (HRBP)"),
            ("Human Resources Business Partner", "Chuyên viên đối tác nhân sự (HRBP)"),
            ("Senior HR Business Partner", "Chuyên viên đối tác nhân sự cấp cao (HRBP)"),
            ("HR-specialist", "Chuyên viên nhân sự"),
        )
        for original, expected in examples:
            field = listing_field({"title": original, "source": "platsbanken"}, "title")
            self.assertEqual(fixed_translation(field, "vi"), expected)
            for target in LANGUAGES:
                value = fixed_translation(field, target)
                self.assertIsNotNone(value, (original, target))
                self.assertTrue(facts_preserved(original, value))
        self.assertIsNone(fixed_translation(listing_field({"title": "HR Business Partner or HR Manager"}, "title"), "vi"))

    def test_research_titles_keep_the_specialty_and_seniority(self):
        from utils.site_language import ui_text
        examples = (
            ("Scientist - Asphalt Applications", "Scientist in {specialty}", "Asphalt applications"),
            ("Senior Scientist – Paints and Coatings", "Senior scientist in {specialty}", "Paints and coatings"),
        )
        for original, template, specialty in examples:
            for language in LANGUAGES:
                row = {"title": original, "source": "platsbanken"}
                with self.subTest(original=original, language=language):
                    with patch.object(listing_translation, "translations_for", return_value={}) as cloud, \
                            patch.object(listing_translation, "local_translations", return_value={}) as local:
                        listing_translation.translate_listings([row], language, summary=True)
                        self.assertFalse(list(cloud.call_args.args[0]))
                        self.assertFalse(local.call_args.args[0])
                    translation = row["translation"]
                    self.assertTrue(translation["complete"])
                    self.assertTrue(translation["reviewed"])
                    self.assertEqual(translation["fields"].get("title", original), original if language == "en" else
                                     ui_text(language, template, specialty=ui_text(language, specialty)))
        self.assertIsNone(fixed_translation(listing_field({"title": "Scientist – Asphalt Applications or Sales"}, "title"), "vi"))

    def test_live_swedish_and_taiwan_title_patterns_in_all_reading_languages(self):
        from utils.site_language import ui_text
        examples = (
            ('platsbanken', 'Röntgensjuksköterska – uppdrag i Hallands län',
             'Kỹ thuật viên chẩn đoán hình ảnh · Đợt công tác tại tỉnh Halland'),
            ('platsbanken', 'Operationssjuksköterska – uppdrag i Stockholms län',
             'Điều dưỡng phòng mổ · Đợt công tác tại tỉnh Stockholm'),
            ('taiwanjobs', '《12/10艋舺站小徵》日班／夜班 保全員 (百貨)',
             'Nhân viên bảo vệ · Ca ngày/ca đêm · Cửa hàng bách hóa · Buổi tuyển dụng ngày 12/10 (tháng/ngày) tại Trạm dịch vụ việc làm Bangka'),
            ('taiwanjobs', '《12/10艋舺站小徵》日班／夜班 保全員 (大巨蛋)',
             'Nhân viên bảo vệ · Ca ngày/ca đêm · Taipei Dome (Đài Bắc) · Buổi tuyển dụng ngày 12/10 (tháng/ngày) tại Trạm dịch vụ việc làm Bangka'),
            ('taiwanjobs', '夜班保全員(商辦)', 'Nhân viên bảo vệ · Ca đêm · Tòa nhà văn phòng'),
        )
        for source, original, expected_vi in examples:
            for language in LANGUAGES:
                with self.subTest(source=source, original=original, target=language):
                    row = {'title': original, 'source': source}
                    field = listing_field(row, 'title')
                    value = fixed_translation(field, language)
                    self.assertIsNotNone(value)
                    self.assertTrue(facts_preserved(original, value))
                    if language == 'vi':
                        self.assertEqual(value, expected_vi)
                    if source == 'taiwanjobs' and language == 'zh-Hant':
                        self.assertEqual(value, original)
                    with patch.object(listing_translation, 'translations_for', return_value={}) as cloud, \
                            patch.object(listing_translation, 'local_translations', return_value={}) as local:
                        listing_translation.translate_listings([row], language, summary=True)
                        self.assertFalse(list(cloud.call_args.args[0]))
                        self.assertFalse(local.call_args.args[0])
                    self.assertTrue(row['translation']['complete'])
                    self.assertTrue(row['translation']['reviewed'])
        for source, text in (
            ('platsbanken', 'Röntgensjuksköterska – uppdrag i okänd ort'),
            ('taiwanjobs', '《13/40艋舺站小徵》日班保全員(百貨)'),
            ('taiwanjobs', '《12/10未知站小徵》日班保全員(百貨)'),
            ('taiwanjobs', '日班保全員(其他地點)'),
        ):
            self.assertIsNone(fixed_translation(listing_field({'source': source, 'title': text}, 'title'), 'vi'))

    def test_french_contract_abbreviations_only_in_labelled_fields(self):
        from utils.site_language import ui_text
        from utils.employment_terms import employment_line, qualified_title
        for acronym, message in (("CDD", "Fixed-term"), ("CDI", "Permanent")):
            original = f"Type de contrat: {acronym}"
            for language in LANGUAGES:
                with self.subTest(original=original, language=language):
                    self.assertEqual(employment_line(original, language), original if language == "fr" else
                                     ui_text(language, "Contract type: {value}", value=ui_text(language, message)))
            self.assertIsNone(qualified_title(f"Technicien {acronym}", "choisirpublic"))
        self.assertIsNone(employment_line("Type de contrat: CDD ou CDI", "vi"))
        self.assertIsNone(employment_line("Contract type: CDI", "vi"))

    def test_swedish_schedules_preserve_workload_times_and_weekend_frequency(self):
        examples = (
            ('Arbetstid \tSkiftarbete: dag, kväll och natt, alla dagar',
             'Lịch làm việc: Làm việc theo ca · ban ngày, buổi tối và ban đêm · Có ca làm tất cả các ngày trong tuần'),
            ('Arbetsschema: 100 % tjänst, treskift (dag, kväll och natt), varannan helg',
             'Lịch làm việc: 100 % · Chế độ ba ca (ban ngày, buổi tối và ban đêm) · Làm việc cuối tuần cách tuần'),
            ('Arbetstider: dag eller natt', 'Lịch làm việc: ban ngày hoặc ban đêm'),
            ('Arbetstid: Dag/kväll/helg', 'Lịch làm việc: ban ngày/buổi tối/cuối tuần'),
            ('Arbetstider: 2-skift', 'Lịch làm việc: Chế độ 2 ca'),
            ('Anställningsform: Vikariat, deltid 75,5 %',
             'Loại hợp đồng: Hợp đồng thay thế người tạm vắng · Bán thời gian · 75,5 %'),
        )
        for source, expected in examples:
            field = listing_field({'description': source}, 'description')
            self.assertEqual(fixed_translation(field, 'vi'), expected)
            for lang in LANGUAGES:
                value = fixed_translation(field, lang)
                self.assertTrue(value and facts_preserved(source, value), (lang, source, value))
        for incomplete in ('Arbetstid: dag eller kanske natt', 'Arbetstid: inga nattpass',
                           'Arbetstid: dag och kväll eller natt', 'Arbetstider: natt, om du vill',
                           'Arbetsschema: treskift (dag och natt), ingen helg', 'Anställningsform: Vikariat eller tillsvidare'):
            self.assertIsNone(fixed_translation(listing_field({'description': incomplete}, 'description'), 'vi'))

    def test_free_text_working_times_keep_negation_and_alternating_weekends(self):
        for original, correct, wrong in [
                ('Du arbetar varannan helg.', 'Bạn làm việc cuối tuần cách tuần.', 'Bạn làm việc mỗi cuối tuần.'),
                ('Teamet har inga nattpass.', 'Nhóm không làm ca đêm.', 'Nhóm làm ca đêm.'),
                ('Det ingår inget helgarbete.', 'Công việc không yêu cầu làm cuối tuần.', 'Công việc có ca cuối tuần.')]:
            self.assertTrue(plausible_output(original, correct, 'vi'))
            self.assertFalse(plausible_output(original, wrong, 'vi'))

    def test_machine_operators_and_masons_keep_trade_and_recruitment_destination(self):
        for title, expected in (
                ('CNC-operatörer sökes till Norge', 'Tuyển dụng: Nhân viên vận hành máy CNC · Nơi làm việc: Na Uy'),
                ('Murare sökes till Moss i Norge', 'Tuyển dụng: Thợ xây · Nơi làm việc: Moss, Na Uy')):
            with Flask(__name__).app_context(), patch.object(listing_translation, 'translations_for', return_value={}), \
                    patch.object(listing_translation, 'local_translations', return_value={}):
                for summary in (False, True):
                    row = {'title': title, 'source': 'platsbanken', 'country': 'Norway'}
                    listing_translation.translate_listings([row], 'vi', summary=summary)
                    self.assertEqual(row['translation']['fields']['title'], expected)
                    self.assertEqual(row['title'], title)
        named = listing_field({'title': 'Murare sökes till Byggare i Norge', 'company': 'Byggare i Norge'}, 'title')
        self.assertTrue(fixed_translation(named, 'vi').endswith('Nơi làm việc: Byggare i Norge'))
        self.assertFalse(plausible_output('CNC-operatörer sökes till Norge', 'Các nhà khai thác CNC áp dụng cho Na Uy', 'vi'))
        self.assertFalse(plausible_output('CNC-operatör sökes till Lund', 'CNC machine operators apply to Lund', 'en'))
        self.assertTrue(plausible_output('CNC-operatör sökes till Lund', 'Hiring a CNC machine operator in Lund', 'en'))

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
             'Giáo viên dạy các môn văn hóa ở bậc trung học phổ thông (nam/nữ)'),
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
        for original in ('Elmontör med eller utan erfarenhet', 'Ingen elmontör sökes för Nordverk',
                         'Elmontör till enheten endast på helger', 'Kock eller elmontör till teamet'):
            row = {'title': original}
            with Flask(__name__).app_context(), patch.object(listing_translation, 'translations_for', return_value={}), \
                    patch.object(listing_translation, 'local_translations', return_value={}):
                listing_translation.translate_listings([row], 'vi')
                self.assertEqual(row['translation']['fields'], {})

    def test_qualifier_can_finish_independently_without_rewriting_the_occupation(self):
        title, tail = 'Elmontör sökes för Nordverk (heltid)', 'för Nordverk'
        expected = 'Tuyển dụng: Thợ lắp thiết bị điện · {} · Toàn thời gian'
        row = {'title': title}
        with Flask(__name__).app_context(), patch.object(listing_translation, 'translations_for', return_value={}) as cloud, \
                patch.object(listing_translation, 'local_translations', return_value={}) as local:
            for wrong in ({tail: 'cho Nordbank'}, {tail: 'bắt buộc đến Nordverk'}, {tail: tail},
                          {'Elmontör sökes för Nordverk': 'Máy đo điện cho Nordverk'}):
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

    def test_seasonal_work_and_places_are_independent_of_the_employer_and_occupation(self):
        title = 'Undersköterska sökes för vinteruppdrag på Vestlandet  - Norge'
        row = {'title': title, 'description': 'Undersköterska sökes för vinteruppdrag på Vestlandet\nEmploi Helse AS'}
        expected = 'Tuyển dụng: Phụ tá điều dưỡng · Đợt làm việc mùa đông · Nơi làm việc: Vestlandet'
        with Flask(__name__).app_context(), patch.object(listing_translation, 'translations_for', return_value={}), \
                patch.object(listing_translation, 'local_translations', return_value={}):
            listing_translation.translate_listings([row], 'vi')
            self.assertEqual(row['translation']['fields']['title'], expected + ', Na Uy')
            self.assertEqual(row['translation']['fields']['description'].splitlines()[0], expected)
            self.assertEqual(row['title'], title)
        for season, english in [('vinter', 'Winter'), ('vår', 'Spring'), ('sommar', 'Summer'), ('höst', 'Autumn')]:
            text = f'Elmontör till {season}uppdrag i Kiruna!'
            field = listing_field({'title': text}, 'title')
            for lang in LANGUAGES:
                value = fixed_translation(field, lang)
                self.assertTrue(value and 'Kiruna' in value and facts_preserved(text, value), (lang, text, value))
            self.assertIn(english + ' work assignment', fixed_translation(field, 'en'))
        for tail in ('för vinteruppdrag i Kiruna uteslutande på helger', 'för vinteruppdrag i Kiruna – tills vidare'):
            self.assertIsNone(fixed_translation(listing_field({'title': 'Elmontör ' + tail}, 'title'), 'vi'))
        standalone = listing_field({'title': 'Höstuppdrag i Varberg!'}, 'title')
        self.assertEqual(fixed_translation(standalone, 'vi'), 'Đợt làm việc mùa thu · Nơi làm việc: Varberg!')

    def test_staffing_does_not_become_homework_or_a_different_season(self):
        source = 'Teamet erbjuder sommaruppdrag under 6 veckor.'
        for lang, good, incorrect in [
                ('vi', 'Nhóm có đợt làm việc mùa hè kéo dài 6 tuần.',
                 ['Nhóm có các bài tập mùa hè kéo dài 6 tuần.', 'Đợt làm việc mùa đông kéo dài 6 tuần.',
                  'Công việc của nhóm gồm các bài tập mùa hè trong 6 tuần.']),
                ('en', 'The team offers summer assignments for 6 weeks.',
                 ['The team offers summer exercises for 6 weeks.', 'The team offers winter work for 6 weeks.'])]:
            self.assertTrue(plausible_output(source, good, lang))
            for wrong in incorrect:
                self.assertFalse(plausible_output(source, wrong, lang), wrong)
        self.assertTrue(plausible_output('Sommarövningar i 6 veckor.', 'Các bài tập mùa hè kéo dài 6 tuần.', 'vi'))

    def test_a_named_workplace_keeps_its_publisher_spelling_in_both_views(self):
        cases = [
            ({'title': 'Elmontör sökes till Norge'}, 'Nơi làm việc: Na Uy', True),
            ({'title': 'Elmontör sökes till Nordverk', 'company': 'Nordverk'}, 'Nơi làm việc: Nordverk', True),
            ({'title': 'Elmontör sökes till Kiruna', 'region': 'Kiruna'}, 'Nơi làm việc: Kiruna', True),
            ({'title': 'Elmontör sökes till Neoplan'}, 'Nơi làm việc: Neoplan', False),
            ({'title': 'Elmontör sökes till Nordverk (heltid)'}, 'Nơi làm việc: Nordverk · Toàn thời gian', False),
        ]
        with Flask(__name__).app_context(), patch.object(listing_translation, 'translations_for', return_value={}), \
                patch.object(listing_translation, 'local_translations', return_value={}):
            for item, suffix, complete in cases:
                for summary in (False, True):
                    row = item.copy()
                    listing_translation.translate_listings([row], 'vi', summary=summary)
                    t = row['translation']
                    self.assertEqual(t['fields']['title'], 'Tuyển dụng: Thợ lắp thiết bị điện · ' + suffix)
                    self.assertEqual(t['complete'], complete)
                    self.assertNotIn('original_title_range', t)
        for name in ('Dig', 'ett nytt uppdrag', 'kunden i Kiruna', 'Kiruna eller Luleå'):
            self.assertIsNone(fixed_translation(listing_field({'title': 'Elmontör sökes till ' + name}, 'title'), 'vi'))
