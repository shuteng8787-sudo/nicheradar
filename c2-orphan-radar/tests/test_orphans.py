import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import scanner


class TestOrphanRadar(unittest.TestCase):
    def test_abandoned_high_install_scores_high(self):
        now = datetime(2026, 12, 23, tzinfo=timezone.utc)
        plugin = {
            "slug": "old-seo-helper",
            "name": "Old SEO Helper",
            "active_installs": 120000,
            "last_updated": "2024-06-01 12:00pm GMT",
            "rating": 62,
            "num_ratings": 80,
            "support_threads": 20,
            "support_threads_resolved": 2,
        }
        res = scanner.score_plugin(plugin, now)
        self.assertEqual(res["status"], "abandoned_gold")
        self.assertGreaterEqual(res["salvage_score"], 90)

    def test_active_plugin_low_score(self):
        now = datetime(2026, 12, 23, tzinfo=timezone.utc)
        plugin = {
            "slug": "fresh-plugin",
            "name": "Fresh Plugin",
            "active_installs": 50000,
            "last_updated": "2026-12-20 10:00am GMT",
            "rating": 96,
            "num_ratings": 50,
            "support_threads": 10,
            "support_threads_resolved": 10,
        }
        res = scanner.score_plugin(plugin, now)
        self.assertEqual(res["status"], "active")
        self.assertLess(res["salvage_score"], 40)


if __name__ == "__main__":
    unittest.main()
