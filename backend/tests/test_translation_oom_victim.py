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


class MemoryReportTests(unittest.TestCase):
    def test_reports_v2_limit_and_oom_group(self):
        import tempfile
        from utils.listing_translation import memory_report
        root = Path(tempfile.mkdtemp())
        v2 = root / "v2"
        v2.mkdir()
        (v2 / "memory.max").write_text("536870912\n")
        (v2 / "memory.current").write_text("300000000\n")
        (v2 / "memory.stat").write_text("anon 1\n")
        (v2 / "memory.oom.group").write_text("1\n")
        line = memory_report((v2, root / "v1"))
        self.assertIn("memory.max=536870912", line)
        self.assertIn("memory.oom.group=1", line)
        self.assertIn("memory.stat=readable", line)

    def test_reports_missing_files(self):
        import tempfile
        from utils.listing_translation import memory_report
        root = Path(tempfile.mkdtemp())
        self.assertIn("no cgroup memory files", memory_report((root / "a", root / "b")))


if __name__ == "__main__":
    unittest.main()
