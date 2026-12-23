import tempfile
import unittest
from pathlib import Path

from app import create_app
from utils.listing_translation import memory_available
from utils.offline_translation import CHILD_ADDRESS_LIMIT

MIB = 1024**2


def cgroup_v2(root, limit, used, inactive=0):
    root.mkdir(parents=True, exist_ok=True)
    (root / "memory.max").write_text(limit)
    (root / "memory.current").write_text(str(used))
    (root / "memory.stat").write_text(f"anon 1\ninactive_file {inactive}\n")


class TranslationHeadroomTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.roots = (self.tmp / "v2", self.tmp / "v1")

    def check(self, env="production"):
        app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        app.config["JOBBOARD_ENV"] = env
        with app.app_context():
            return memory_available(self.roots)

    def test_crash_case_is_refused(self):
        # December 23: 512 MiB instance, parent at about 302 MiB, 210 MiB free passed the old 160 MiB check.
        cgroup_v2(self.roots[0], str(512 * MIB), 302 * MIB)
        self.assertFalse(self.check())

    def test_room_for_the_childs_whole_limit_is_allowed(self):
        cgroup_v2(self.roots[0], str(512 * MIB), 512 * MIB - CHILD_ADDRESS_LIMIT)
        self.assertTrue(self.check())
        self.assertGreaterEqual(CHILD_ADDRESS_LIMIT, 211 * MIB)  # measured peak

    def test_reclaimable_file_cache_counts(self):
        cgroup_v2(self.roots[0], str(512 * MIB), 400 * MIB, inactive=200 * MIB)
        self.assertTrue(self.check())

    def test_cgroup_v1_is_read(self):
        root = self.roots[1]
        root.mkdir(parents=True)
        (root / "memory.limit_in_bytes").write_text(str(512 * MIB))
        (root / "memory.usage_in_bytes").write_text(str(200 * MIB))
        (root / "memory.stat").write_text("total_inactive_file 0\n")
        self.assertTrue(self.check())

    def test_unreadable_limit_fails_closed_in_production_only(self):
        self.assertFalse(self.check("production"))
        self.assertTrue(self.check("development"))

    def test_unlimited_cgroup_is_allowed(self):
        cgroup_v2(self.roots[0], "max", 900 * MIB)
        self.assertTrue(self.check())


if __name__ == "__main__":
    unittest.main()
