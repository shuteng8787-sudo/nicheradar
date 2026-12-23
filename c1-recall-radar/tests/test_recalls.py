import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import collector


class TestRecallRadar(unittest.TestCase):
    def test_fda_normalization_and_severity(self):
        raw = [
            {
                "recall_number": "F-001",
                "classification": "Class I",
                "product_description": "Organic Nut Mix",
                "recalling_firm": "Acme Foods",
                "reason_for_recall": "Undeclared peanut allergen",
                "report_date": "20261215",
            },
            {
                "recall_number": "F-002",
                "classification": "Class II",
                "product_description": "Canned Soup",
                "recalling_firm": "Beta Corp",
                "reason_for_recall": "Label typo",
                "report_date": "20261214",
            },
        ]
        out = collector.normalize_fda_results(raw, "FDA_FOOD")
        self.assertEqual(out[0]["severity"], "high")
        self.assertEqual(out[0]["recall_date"], "2026-12-15")
        self.assertEqual(out[1]["severity"], "medium")

    def test_cpsc_normalization_and_hazard_severity(self):
        raw = [
            {
                "RecallNumber": "27137",
                "RecallDate": "2026-12-17T00:00:00",
                "Title": "Kids Heater",
                "Products": [{"Name": "Mini Space Heater"}],
                "Manufacturers": [{"Name": "HeatCo"}],
                "Hazards": [{"Name": "Fire and burn hazard"}],
                "URL": "https://www.cpsc.gov/Recalls/2027/demo",
            }
        ]
        out = collector.normalize_cpsc_results(raw)
        self.assertEqual(out[0]["severity"], "high")
        self.assertEqual(out[0]["agency"], "US_CPSC")
        self.assertEqual(out[0]["company"], "HeatCo")

    def test_cpsc_drowning_lead_unclassified_and_company_fallback(self):
        raw = [
            {
                "RecallNumber": "27123",
                "RecallDate": "2026-12-18T00:00:00",
                "Title": "Pool Float",
                "Importers": [{"Name": "AquaImport LLC"}],
                "Hazards": [{"Name": "Drowning hazard to young children"}],
            },
            {
                "RecallNumber": "27102",
                "RecallDate": "2026-12-18T00:00:00",
                "Title": "Kids Helmet",
                "Distributors": [{"Name": "RideDist Inc."}],
                "Hazards": [{"Name": "Violation of federal lead content ban"}],
            },
            {
                "RecallNumber": "27999",
                "RecallDate": "2026-12-18T00:00:00",
                "Title": "Label Notice",
                "Hazards": [{"Name": "Administrative packaging discrepancy"}],
            },
        ]
        out = collector.normalize_cpsc_results(raw)
        self.assertEqual(out[0]["severity"], "high")
        self.assertEqual(out[0]["company"], "AquaImport LLC")
        self.assertEqual(out[1]["severity"], "high")
        self.assertEqual(out[1]["company"], "RideDist Inc.")
        self.assertEqual(out[2]["severity"], "unclassified")

    def test_render_html(self):
        snap = {"generated_at": "2026-12-23T00:00:00Z", "total_recalls": 1, "high_severity_count": 1, "recalls": [{"agency": "US_CPSC", "severity": "high", "title": "Toy", "company": "ToyCo", "hazard": "Choking", "recall_date": "2026-12-17", "url": "https://example.com"}]}
        doc = collector.render_html(snap)
        self.assertIn("RecallRadar", doc)
        self.assertIn("ToyCo", doc)


if __name__ == "__main__":
    unittest.main()
