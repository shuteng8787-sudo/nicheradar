import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import collector


class TestTenderRadar(unittest.TestCase):
    def test_tech_tender_matched_and_scored(self):
        rel = {
            "ocid": "ocds-demo-1",
            "date": "2026-12-20T00:00:00Z",
            "buyer": {"name": "NHS Digital Unit"},
            "tender": {
                "title": "Cloud Data Platform & AI Analytics Support",
                "description": "Provide software engineering, cloud API integration, and cybersecurity monitoring.",
                "value": {"amount": 180000, "currency": "GBP"},
                "tenderPeriod": {"endDate": "2027-01-31T00:00:00Z"},
            },
        }
        out = collector.parse_ocds_release(rel)
        self.assertTrue(out["is_tech_match"])
        self.assertGreaterEqual(out["smb_tech_score"], 80)

    def test_physical_noise_filtered_out(self):
        rel = {
            "ocid": "ocds-demo-2",
            "date": "2026-12-20T00:00:00Z",
            "buyer": {"name": "Town Council"},
            "tender": {
                "title": "Office Cleaning Services and Roofing Repair",
                "description": "Includes software portal for submitting invoices.",
                "value": {"amount": 90000, "currency": "GBP"},
            },
        }
        out = collector.parse_ocds_release(rel, today_str="2026-12-23")
        self.assertFalse(out["is_tech_match"])
        self.assertEqual(out["smb_tech_score"], 0)

    def test_expired_vs_open_tender_status(self):
        expired = {
            "ocid": "ocds-exp",
            "tender": {"title": "Cloud API Tool", "tenderPeriod": {"endDate": "2026-12-01T00:00:00Z"}},
        }
        open_t = {
            "ocid": "ocds-open",
            "tender": {"title": "Cloud API Tool", "tenderPeriod": {"endDate": "2027-01-15T00:00:00Z"}},
        }
        self.assertEqual(collector.parse_ocds_release(expired, today_str="2026-12-23")["tender_status"], "expired")
        self.assertEqual(collector.parse_ocds_release(open_t, today_str="2026-12-23")["tender_status"], "open")

    def test_find_a_tender_url_and_play_area_noise(self):
        fts_rel = {
            "ocid": "ocds-h6vhtk-077b05",
            "date": "2026-12-30T00:00:00Z",
            "tender": {"title": "Cloud Hosted Data Platform", "description": "Software and analytics"},
        }
        out = collector.parse_ocds_release(fts_rel, today_str="2027-01-01")
        self.assertTrue(out["is_tech_match"])
        self.assertEqual(out["url"], "https://www.find-tender.service.gov.uk/Notice/ocds-h6vhtk-077b05")

        play_rel = {
            "ocid": "ocds-b5fd17-play",
            "tender": {"title": "Castle Dene Play Area Refurbishment Project", "description": "Includes API standard equipment"},
        }
        self.assertFalse(collector.parse_ocds_release(play_rel, today_str="2027-01-01")["is_tech_match"])


if __name__ == "__main__":
    unittest.main()
