"""Cap glibc's malloc arenas in the web process, without changing the start command (IJB-SRE-0219).

The single web worker serves requests from several threads beside about fifteen
importer and monitor threads. glibc gives busy threads their own malloc arenas,
and memory freed inside an arena is kept for that arena rather than returned to
the system. In a local test, browsing with 8 parallel workers on a 308 MB
database took process memory from 140 to 207 MiB in 12,000 requests by
default, and to 186 MiB with two arenas, at the cost of about 11% more time
for the same requests. The live effect is unproven until the
hourly memory split (#357) reports from Render.

``limit_arenas`` has the effect of MALLOC_ARENA_MAX. It must run before other
threads start, which is why the gunicorn config calls it at import, in the master,
before the worker is forked. On a C library without mallopt (musl, macOS) it does
nothing.
"""
import ctypes
import ctypes.util

M_ARENA_MAX = -8
ARENAS = 2


def _libc():
    try:
        library = ctypes.CDLL(ctypes.util.find_library("c") or "libc.so.6")
    except OSError:
        return None
    return library if hasattr(library, "mallopt") else None


def limit_arenas(arenas=ARENAS, libc=None):
    """True when glibc accepted the cap."""
    libc = libc or _libc()
    if libc is None:
        return False
    try:
        return bool(libc.mallopt(ctypes.c_int(M_ARENA_MAX), ctypes.c_int(arenas)))
    except (AttributeError, OSError):
        return False
