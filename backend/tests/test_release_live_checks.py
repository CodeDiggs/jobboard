import json
import unittest

from scripts.dispatch_skipped_live_checks import matches, select
from scripts.wait_for_release import wait


def workflow(push_paths=None, dispatch=True, push=True):
    on = {}
    if push:
        on["push"] = {"branches": ["main"], **({"paths": push_paths} if push_paths is not None else {})}
    if dispatch:
        on["workflow_dispatch"] = None
    # JSON is valid YAML, so the tests need no YAML library. Live checks carry the skip condition.
    return json.dumps({"on": on, "jobs": {"live": {"if": "!contains(message, '[skip render]')"}}})


class PathFilterTests(unittest.TestCase):
    def test_github_glob_rules(self):
        self.assertTrue(matches(["backend/data/visa_*.json"], ["backend/data/visa_guides.json"]))
        self.assertFalse(matches(["backend/data/visa_*.json"], ["backend/data/sub/visa_guides.json"]))
        self.assertTrue(matches(["backend/**"], ["backend/utils/x/y.py"]))
        self.assertTrue(matches(["**/live_*.py"], ["jobboard-frontend/tests/live_visa_directory.py"]))
        self.assertFalse(matches(["backend/**", "!backend/tests/**"], ["backend/tests/test_x.py"]))


class SelectionTests(unittest.TestCase):
    workflows = {
        "visa-live-smoke.yml": workflow(["backend/data/visa_*.json", "jobboard-frontend/src/App.tsx"]),
        "live-recruitment-title.yml": workflow(["backend/utils/translation_text.py"]),
        "marketplace.yml": workflow(None, dispatch=False),
        "every-push.yml": workflow(None),
        "on-demand.yml": workflow(push=False),
        "publisher-verify.yml": json.dumps({"on": {"push": {"branches": ["main"], "paths": ["backend/data/*.json"]},
                                                   "workflow_dispatch": None}}),
        "release-live-checks.yml": workflow(None),
    }

    def run_select(self, skipped, head):
        return select(self.workflows, skipped, head, "release-live-checks.yml", parse=json.loads)

    def test_a_check_touched_only_by_a_skipped_merge_is_started(self):
        # Group B: #300 merged with [skip render], #296 deployed.
        self.assertEqual(self.run_select(["backend/data/visa_guides.json"], ["backend/utils/title_identity.py"]),
                         ["visa-live-smoke.yml"])

    def test_checks_github_already_started_are_not_started_twice(self):
        self.assertEqual(self.run_select(["backend/data/visa_guides.json"], ["jobboard-frontend/src/App.tsx"]), [])

    def test_every_push_on_demand_and_unmatched_workflows_are_left_alone(self):
        self.assertEqual(self.run_select(["docs/notes.md"], ["docs/other.md"]), [])


class ReleaseWaitTests(unittest.TestCase):
    def run_wait(self, starts, since=1000.0):
        probes = iter(starts)
        ticks = iter(range(0, 10_000, 5))
        return wait("https://example.invalid", since, timeout=60, interval=5,
                    probe=lambda origin: next(probes, starts[-1]), clock=lambda: next(ticks), sleep=lambda s: None)

    def test_three_healthy_answers_from_a_new_process_are_needed(self):
        self.assertTrue(self.run_wait([500.0, None, None, 1010.0, 1010.0, 1010.0]))

    def test_an_interrupted_streak_starts_again(self):
        self.assertTrue(self.run_wait([1010.0, 1010.0, None, 1010.0, 1010.0, 1010.0]))

    def test_the_old_process_never_counts(self):
        self.assertFalse(self.run_wait([500.0]))


if __name__ == "__main__":
    unittest.main()
