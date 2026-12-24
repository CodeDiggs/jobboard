"""Keep large imports and the local translation child from running at the same time.

The instance has 512 MiB and Render's cgroup kills every process in it together
(memory.oom.group=1, IJB-SRE-0212). A translation child needs up to 256 MiB and a
large import can grow the web process quickly, so the two never overlap:

* A translation child starts only when no large import is running or waiting.
  Otherwise the reader is shown the original text, as when memory is short.
* A large import waits for a running child to finish. The child is bounded by
  its own time budget, after which it is killed, so the wait is bounded too.

Translation never waits for an import, so the two sides cannot deadlock. Small,
frequent imports are not covered, so they cannot keep translation off.
"""
import time
from contextlib import contextmanager
from threading import Condition


class MemoryTurns:
    def __init__(self):
        self.changed = Condition()
        self.importing = 0
        self.waiting = 0
        self.child = False
        self.skipped = 0  # Children refused because a large import was running or waiting.

    @contextmanager
    def large_import(self, name, logger=None):
        started = time.monotonic()
        with self.changed:
            # Registering first keeps new children from starting while this import waits.
            self.waiting += 1
            try:
                self.changed.wait_for(lambda: not self.child)
            finally:
                self.waiting -= 1
            self.importing += 1
            skipped_before = self.skipped
        running = time.monotonic()
        try:
            yield
        finally:
            with self.changed:
                self.importing -= 1
                skipped = self.skipped - skipped_before
                self.changed.notify_all()
            if logger is not None:
                # One line per large import, at WARNING because production drops INFO. It shows the
                # lock working live: how long translation was held off and how often a reader was refused.
                logger.warning("Memory turn: import %s waited %.0f s for translation, held the turn %.0f s, "
                               "%d translation batch(es) skipped", name, running - started,
                               time.monotonic() - running, skipped)


    @contextmanager
    def translation_child(self):
        """Yields True when a child may start now. Never waits."""
        with self.changed:
            allowed = not (self.child or self.importing or self.waiting)
            if allowed:
                self.child = True
            elif self.importing or self.waiting:
                self.skipped += 1
        try:
            yield allowed
        finally:
            if allowed:
                with self.changed:
                    self.child = False
                    self.changed.notify_all()


TURNS = MemoryTurns()
