"""Rules learned from reading reviewed wording against the source titles.

Each rule catches a mistake that a single reviewer made at least once:
a fixed-term post read as permanent, a level word dropped, a word with the
wrong professional sense, or a publisher marker left untranslated.
"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT.parent / "jobboard-frontend" / "src" / "i18n" / "messages"
LANGUAGES = ("cs", "de", "es", "fr", "ms", "vi", "ja", "zh-Hans", "zh-Hant")

SENIOR = {"cs": r"senior|seniorn|vedoucí|starší", "de": r"senior|leitend|erfahren|ober", "es": r"s[ée]nior|principal|superior",
          "fr": r"senior|principal|confirmé|chef", "ms": r"kanan", "vi": r"cao cấp|chính|lâu năm|cấp cao|bậc cao",
          "ja": r"上級|シニア|主任|上席", "zh-Hans": r"高级|资深|高年资", "zh-Hant": r"資深|高級|高年資"}
DEPUTY = {"cs": r"zástup", "de": r"stellvertret|vize", "es": r"adjunt|subdirect|vice|segund", "fr": r"adjoint|sous-|vice",
          "ms": r"timbalan|naib", "vi": r"phó", "ja": r"副|次長", "zh-Hans": r"副", "zh-Hant": r"副"}
SCHOOL_SUBJECTS = ("Inglés", "Matemáticas", "Ciencias", "Historia", "Música", "Geografía", "Física", "Química", "Biología",
                   "Francés", "Alemán", "Informática", "Religión", "Educación Física", "Lengua")


def reviewed_pairs():
    """(English meaning, language, wording) for every reviewed occupation and title."""
    terms = json.loads((ROOT / "data" / "occupation_terms.json").read_text(encoding="utf-8"))
    for english, entry in terms.items():
        for language in LANGUAGES:
            if entry.get(language):
                yield english, language, entry[language]
    titles = json.loads((ROOT / "data" / "reviewed_titles.json").read_text(encoding="utf-8"))
    for publisher in titles.values():
        for title, entry in publisher.items():
            if entry.get("language") != "en":
                continue
            for language, wording in entry.get("translations", {}).items():
                yield title, language, wording


def catalog_pairs():
    for language in LANGUAGES:
        messages = json.loads((FRONTEND / f"{language}.json").read_text(encoding="utf-8"))
        for key, wording in messages.items():
            if isinstance(wording, str):
                yield key, language, wording


class WordingRuleTests(unittest.TestCase):
    def test_malay_fixed_term_never_reads_as_permanent(self):
        # "bertempoh tetap" can be read as "permanent"; say "kontrak bertempoh" or "kontrak sementara".
        for key, language, wording in [*reviewed_pairs(), *catalog_pairs()]:
            if language == "ms" and re.search(r"tempoh tetap", wording, re.I):
                self.fail(f"{key}: {wording}")

    def test_opposite_labels_cannot_be_read_as_each_other(self):
        # "Tetap" (permanent) inside "Bertempoh tetap" (fixed-term) let a reader take one for the other.
        pairs = (("Term", "Permanent"), ("Fixed-term", "Permanent"), ("Fixed-term contract", "Permanent"),
                 ("Temporary", "Permanent"), ("Full-time", "Part-time"), ("Day shift", "Night shift"),
                 ("Closes {date}", "closed"), ("Closes {date}", "expired"))
        for language in LANGUAGES:
            messages = json.loads((FRONTEND / f"{language}.json").read_text(encoding="utf-8"))
            for first, second in pairs:
                a = messages[first].replace("{date}", "").strip(" :").casefold()
                b = messages[second].replace("{date}", "").strip(" :").casefold()
                self.assertNotEqual(a, b, f"{language}: {first} / {second}")
                self.assertFalse(re.search(rf"(?<!\w){re.escape(b)}(?!\w)", a) or re.search(rf"(?<!\w){re.escape(a)}(?!\w)", b),
                                 f"{language}: {first} '{messages[first]}' / {second} '{messages[second]}'")

    def test_spanish_temporary_post_is_not_a_permanent_civil_servant(self):
        for key, language, wording in catalog_pairs():
            if language == "es" and re.search(r"fixed-term|temporary", key, re.I):
                self.assertNotRegex(wording, r"(?i)funcionari", key)

    def test_forensic_care_is_not_forensic_medicine(self):
        # Dutch "forensisch" care is youth justice work; es/cs/ms "forense" means forensic medicine.
        for key, language, wording in reviewed_pairs():
            if language in ("es", "cs", "ms", "fr"):
                self.assertNotRegex(wording, r"(?i)forens", f"{key} ({language})")

    def test_level_words_survive(self):
        for key, language, wording in reviewed_pairs():
            for word, markers in (("senior", SENIOR), ("deputy", DEPUTY)):
                # A grade name kept verbatim, such as "(Senior Executive Officer)", keeps its level.
                if re.search(rf"\b{word}\b", key, re.I) and language in markers and not re.search(rf"\b{word}\b", wording, re.I):
                    self.assertRegex(wording, rf"(?i){markers[language]}", f"{key} ({language}): {wording}")

    def test_spanish_school_subjects_are_lower_case(self):
        pattern = re.compile(r"\bde (" + "|".join(SCHOOL_SUBJECTS) + r")\b")
        for key, language, wording in reviewed_pairs():
            if language == "es":
                self.assertIsNone(pattern.search(wording), f"{key}: {wording}")

    def test_czech_plus_gender_marker_uses_the_reading_language(self):
        from app import create_app
        from utils.translation_text import fixed_translation, listing_field
        app = create_app()
        with app.app_context():
            field = listing_field({"title": "SKLADNÍK (m+ž)", "source": "uradprace"}, "title")
            self.assertEqual(fixed_translation(field, "es"), "Operario/a de almacén (hombre/mujer)")
            self.assertEqual(fixed_translation(field, "en"), "Warehouse worker (male/female)")


if __name__ == "__main__":
    unittest.main()
