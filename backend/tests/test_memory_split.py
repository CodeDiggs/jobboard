"""The hourly memory line separates process memory from reclaimable file cache (IJB-SRE-0218)."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

from utils import hosted_refresh
from utils.listing_translation import memory_split, memory_split_line

MiB = 1 << 20


def write(directory, files):
    directory.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (directory / name).write_text(text)


class MemorySplitTest(unittest.TestCase):
    def test_cgroup_v2_split(self):
        with TemporaryDirectory() as tmp:
            v2 = Path(tmp) / "v2"
            write(v2, {"memory.current": str(330 * MiB), "memory.max": str(512 * MiB),
                       "memory.stat": f"anon {150 * MiB}\nfile {175 * MiB}\nkernel 4096\nshmem {MiB}\n"
                                      f"active_file {160 * MiB}\ninactive_file {15 * MiB}\n"})
            split = memory_split((v2, Path(tmp) / "v1"))
        self.assertEqual(split, {"used": 330, "limit": 512, "anon": 150, "file": 175,
                                 "active_file": 160, "inactive_file": 15, "shmem": 1})
        self.assertEqual(memory_split_line(split), "used 330 MiB of 512 MiB: process memory 150 MiB, "
                                                   "file cache 175 MiB (active 160, inactive 15), shared 1 MiB")

    def test_cgroup_v1_totals_and_no_limit(self):
        with TemporaryDirectory() as tmp:
            v1 = Path(tmp) / "v1"
            write(v1, {"memory.usage_in_bytes": str(200 * MiB), "memory.limit_in_bytes": str(1 << 62),
                       "memory.stat": f"rss 1\ncache 2\ntotal_rss {120 * MiB}\ntotal_cache {80 * MiB}\n"
                                      f"total_active_file {50 * MiB}\ntotal_inactive_file {30 * MiB}\ntotal_shmem 0\n"})
            split = memory_split((Path(tmp) / "v2", v1))
        self.assertEqual(split, {"used": 200, "limit": None, "anon": 120, "file": 80,
                                 "active_file": 50, "inactive_file": 30, "shmem": 0})

    def test_unreadable_gives_none_and_no_line(self):
        with TemporaryDirectory() as tmp:
            self.assertIsNone(memory_split((Path(tmp) / "a", Path(tmp) / "b")))
        app = MagicMock()
        with patch.object(hosted_refresh, "memory_split", return_value=None):
            hosted_refresh.log_memory_split(app)
        app.logger.warning.assert_not_called()

    def test_bulk_loop_logs_once_per_hour_and_frequent_loop_never(self):
        for group, expected in (("bulk", 1), ("frequent", 0)):
            app = MagicMock()
            passes = iter([True, True, True, False])
            with patch.object(hosted_refresh, "refresh_worker_running", side_effect=lambda _: next(passes)), \
                    patch.object(hosted_refresh, "refresh_due"), patch.object(hosted_refresh.time, "sleep"), \
                    patch.object(hosted_refresh, "memory_split", return_value={"used": 1, "limit": 2, "anon": 1, "file": 0,
                                                                               "active_file": 0, "inactive_file": 0, "shmem": 0}):
                hosted_refresh.run_refresh_loop(app, group)
            lines = [c for c in app.logger.warning.call_args_list if c.args[0] == "Memory split: %s"]
            self.assertEqual(len(lines), expected, group)


if __name__ == "__main__":
    unittest.main()
