import subprocess
import sys
import unittest
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]


@unittest.skipUnless(sys.platform.startswith("linux"), "oom_score_adj is Linux-only")
class TranslationChildOomVictimTests(unittest.TestCase):
    def test_child_marks_itself_first_to_be_stopped(self):
        script = ("from utils.offline_translation import prefer_as_oom_victim; prefer_as_oom_victim(); "
                  "print(open('/proc/self/oom_score_adj').read().strip())")
        result = subprocess.run([sys.executable, "-c", script], cwd=BACKEND, capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout.strip(), "1000")

    def test_web_process_keeps_its_own_score(self):
        with open("/proc/self/oom_score_adj") as adj:
            self.assertNotEqual(adj.read().strip(), "1000")


if __name__ == "__main__":
    unittest.main()
