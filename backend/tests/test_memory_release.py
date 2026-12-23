"""The web process caps glibc malloc arenas before its threads start (IJB-SRE-0219)."""
import ctypes
import importlib
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from utils import memory_release

BACKEND = Path(__file__).resolve().parents[1]
ARENA_COUNT = r"""
import ctypes, os, sys, tempfile, threading
sys.path.insert(0, sys.argv[1])
if sys.argv[2] == "cap":
    from utils.memory_release import limit_arenas
    assert limit_arenas()
def work():
    keep = [bytearray(2000) for _ in range(20000)]
    del keep[::2]
threads = [threading.Thread(target=work) for _ in range(8)]
[t.start() for t in threads]; [t.join() for t in threads]
libc = ctypes.CDLL("libc.so.6")
f = tempfile.TemporaryFile(); out = libc.fdopen(os.dup(f.fileno()), b"w")
libc.malloc_info(0, out); libc.fflush(out); f.seek(0)
print(f.read().count(b"<heap nr="))
"""


def glibc():
    try:
        return hasattr(ctypes.CDLL("libc.so.6"), "malloc_info")
    except OSError:
        return False


class MemoryReleaseTest(unittest.TestCase):
    def test_mallopt_called_with_arena_max(self):
        libc = MagicMock()
        libc.mallopt.return_value = 1
        self.assertTrue(memory_release.limit_arenas(libc=libc))
        option, value = libc.mallopt.call_args.args
        self.assertEqual((option.value, value.value), (-8, 2))

    def test_refused_or_missing_mallopt_is_false(self):
        libc = MagicMock()
        libc.mallopt.return_value = 0
        self.assertFalse(memory_release.limit_arenas(libc=libc))
        with patch.object(memory_release, "_libc", return_value=None):
            self.assertFalse(memory_release.limit_arenas())

    @unittest.skipUnless(sys.platform.startswith("linux") and glibc(), "glibc only")
    def test_cap_limits_arenas_for_threads_started_later(self):
        counts = {}
        for mode in ("default", "cap"):
            result = subprocess.run([sys.executable, "-c", ARENA_COUNT, str(BACKEND), mode],
                                    capture_output=True, text=True, timeout=60, env={**os.environ, "MALLOC_ARENA_MAX": ""})
            self.assertEqual(result.returncode, 0, result.stderr)
            counts[mode] = int(result.stdout.strip())
        self.assertEqual(counts["cap"], 2)
        self.assertGreater(counts["default"], 2)

    def test_gunicorn_config_caps_only_in_production(self):
        for env, expected in (("production", True), ("development", False)):
            with patch.dict(os.environ, {"JOBBOARD_ENV": env}), \
                    patch("utils.memory_release.limit_arenas", return_value=True) as cap:
                sys.modules.pop("render_gunicorn", None)
                config = importlib.import_module("render_gunicorn")
            self.assertEqual(config.ARENAS_LIMITED, expected, env)
            self.assertEqual(cap.called, expected, env)
        sys.modules.pop("render_gunicorn", None)


if __name__ == "__main__":
    unittest.main()
