import unittest

from scripts.check_market_coverage import compare, summarize


def directory(positive, un, other=1, total=250):
    rows = [{"code": f"P{i}", "count": 10} for i in range(positive)]
    rows += [{"code": f"U{i}", "count": 0, "available_collection": "unvacancies.org"} for i in range(un)]
    rows += [{"code": f"O{i}", "count": 0, "available_collection": "jobee.pro"} for i in range(other)]
    return rows + [{"code": f"H{i}", "count": 0} for i in range(total - len(rows))]


class MarketCoverageTests(unittest.TestCase):
    def test_collection_collapse_is_flagged_once_per_cause(self):
        flags = compare(summarize(directory(79, 47)), summarize(directory(79, 0)))
        self.assertEqual(len(flags), 2)
        self.assertTrue(flags[0].startswith("Visible markets fell 127 -> 80"))
        self.assertEqual(flags[1], "Collection unvacancies.org fell 47 -> 0 markets")

    def test_small_changes_gains_and_baseline_are_quiet(self):
        before = summarize(directory(79, 47))
        self.assertEqual(compare(before, summarize(directory(80, 46))), [])
        self.assertEqual(compare(before, summarize(directory(90, 47))), [])
        self.assertEqual(compare(None, before), [])

    def test_vacancy_loss_without_market_loss_is_flagged(self):
        before = summarize(directory(79, 47))
        halved = summarize([dict(row, count=5 if row["count"] else 0) for row in directory(79, 47)])
        self.assertEqual(compare(before, halved), ["Listed vacancies fell 790 -> 395"])


if __name__ == "__main__":
    unittest.main()
