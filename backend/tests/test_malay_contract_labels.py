"""Malay "tetap" means permanent, so a fixed-term label must never contain "tempoh tetap"."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class MalayContractLabelTests(unittest.TestCase):
    def test_fixed_term_never_reads_as_permanent(self):
        messages = json.loads((ROOT.parent / "jobboard-frontend" / "src" / "i18n" / "messages" / "ms.json").read_text(encoding="utf-8"))
        wording = [(key, value) for key, value in messages.items() if isinstance(value, str)]
        titles = json.loads((ROOT / "data" / "reviewed_titles.json").read_text(encoding="utf-8"))
        for publisher in titles.values():
            for title, entry in publisher.items():
                if value := entry.get("translations", {}).get("ms"):
                    wording.append((title, value))
        for key, value in wording:
            self.assertNotRegex(value, r"(?i)tempoh tetap", key)
        self.assertEqual(messages["Permanent"], "Tetap")
        for key in ("Term", "Fixed-term", "Fixed-term contract"):
            self.assertNotRegex(messages[key], r"(?i)\btetap\b", key)


if __name__ == "__main__":
    unittest.main()
