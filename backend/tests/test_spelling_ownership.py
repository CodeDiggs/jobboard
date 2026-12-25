"""One spelling, one occupation; and no queued change may drop a reviewed title.

Batch 5 (#358) and the Czech waiter alias (#361) each gave a spelling that an
existing occupation already used to a second occupation with different
translations. The engine then can't tell which one is meant, and every title
with that spelling falls back to the original. Both slipped through because
nothing compared the whole catalogue, or the result, with the previous version.

1. Within one language, a spelling (value or alias) may belong to two
   occupations only if both translate it the same way in every reading
   language. KNOWN_SHARED lists the pairs that already shared a spelling on
   main 8983418. They may leave the list but never join it.
2. tests/fixtures/reviewed_title_baseline.json lists titles that showed
   reviewed wording on main 8983418, from two samples of live listings. Each
   must keep it in every language it had. Refresh the file from the released
   main after each release, never from an unreleased branch.
"""
import json
import unittest
from pathlib import Path

from utils.translation_text import fixed_translation, listing_field, occupation_terms

LANGUAGES = ("en", "cs", "de", "es", "fr", "ms", "vi", "ja", "zh-Hans", "zh-Hant")

# Singular and plural entries that share a spelling in languages without a
# plural form. They render the same occupation, so the only loss is a fallback.
KNOWN_SHARED = {
    frozenset({"Driver", "Drivers"}),
    frozenset({"Assistant cook", "Assistant cooks"}),
    frozenset({"CNC machine operator", "CNC machine operators"}),
}

BASELINE = Path(__file__).resolve().parent / "fixtures" / "reviewed_title_baseline.json"


class SpellingOwnershipTests(unittest.TestCase):
    def test_no_spelling_belongs_to_two_occupations(self):
        for spelling, languages in occupation_terms().items():
            for language, senses in languages.items():
                if len(senses) < 2:
                    continue
                names = frozenset(sense["en"] for sense in senses)
                differ = [target for target in LANGUAGES if len({sense.get(target) for sense in senses}) > 1]
                with self.subTest(language=language, spelling=spelling, occupations=sorted(names)):
                    self.assertTrue(not differ or names in KNOWN_SHARED,
                                    f"translations differ in {differ}")

    def test_no_reviewed_title_is_lost(self):
        baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
        for source, title, languages in baseline["titles"]:
            field = listing_field({"title": title, "source": source}, "title")
            for language in languages:
                with self.subTest(source=source, title=title, language=language):
                    self.assertTrue(fixed_translation(field, language))


if __name__ == "__main__":
    unittest.main()
