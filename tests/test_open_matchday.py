import json
import unittest
import urllib.error
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import analysis_sources
import open_matchday


NOW = datetime(2026, 12, 25, 12, tzinfo=timezone.utc)
SHA = "a" * 40
FOLDER = "ENG_1_premier-league"


class OpenMatchdayTests(unittest.TestCase):
    def summary(self, updated):
        return json.dumps({"season": "2627", "generated_utc": updated.isoformat(),
                           "leagues": [{"folder": f"data/{FOLDER}", "errors": []},
                                       {"folder": "data/bad", "errors": ["failed"]}]}).encode()

    def test_snapshot_is_commit_pinned_and_rejects_stale_or_failed_builds(self):
        for updated, valid in ((NOW - timedelta(hours=24), True), (NOW - timedelta(hours=49), False),
                               (NOW + timedelta(hours=1), False)):
            with self.subTest(updated=updated), patch.object(open_matchday, "_read", side_effect=[
                    json.dumps({"sha": SHA}).encode(), self.summary(updated)]) as read:
                info = open_matchday.snapshot(NOW)
                self.assertEqual(bool(info), valid)
                self.assertIn(SHA, read.call_args_list[1].args[0])
                if valid:
                    self.assertEqual(info["folders"], {FOLDER})
                    self.assertEqual(info["expires"], (updated + timedelta(hours=48)).isoformat())
        with patch.object(open_matchday, "_read", side_effect=urllib.error.URLError("offline")):
            self.assertIsNone(open_matchday.snapshot(NOW))

    def test_fixtures_use_fixed_utc_plus_one_and_filter_unreliable_rows(self):
        data = (b"date,time,home,away\n"
                b"2026-12-26,13:30,Home FC,Away FC\n"
                b"2026-12-26,,Home FC,Away FC\n"
                b"2026-12-26,15:00,Other,Away FC\n"
                b"2026-12-26,16:00,Other,Away FC\n"
                b"2026-12-26,00:30,Home FC,Other\n"
                b"2027-01-03,15:00,Home FC,Other\n")
        info = {"commit": SHA, "season": "2627", "folders": {FOLDER}, "expires": "2026-12-27T12:00:00+00:00"}
        with patch.object(open_matchday, "_read", return_value=data) as read:
            rows = open_matchday.fixtures("E0", info, NOW)
            self.assertIn(SHA, read.call_args.args[0])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["kickoff"], "2026-12-26T12:30:00+00:00")
        self.assertEqual(rows[0]["validUntil"], info["expires"])
        with patch.object(open_matchday, "_read", return_value=b"not,csv\n"):
            self.assertEqual(open_matchday.fixtures("E0", info, NOW), [])

    def test_only_unique_matching_teams_become_predictions_and_api_takes_priority(self):
        history = [{"date": (NOW - timedelta(days=1)).date(), "home": "Home FC", "away": "Away FC",
                    "hg": 2, "ag": 1, "market": None}]
        kickoff = (NOW + timedelta(days=1)).isoformat()
        rows = [{"home": "Home", "away": "Away", "kickoff": kickoff},
                {"home": "Unknown", "away": "Away", "kickoff": kickoff}]
        with patch.object(open_matchday, "fixtures", return_value=rows):
            _, upcoming = analysis_sources.load("E0", [], ".", [], [], None, None, NOW,
                                                history=history, matchday_snapshot={})
            self.assertEqual(len(upcoming), 1)
            self.assertEqual(upcoming[0]["provider"], "open-matchday")
            api = [{"fixture": {"id": 8, "date": kickoff, "status": {"short": "NS"}},
                    "league": {"id": 39}, "teams": {"home": {"name": "Home"}, "away": {"name": "Away"}}}]
            _, upcoming = analysis_sources.load("E0", [], ".", api, [], None, None, NOW,
                                                history=history, matchday_snapshot={})
            self.assertEqual(len(upcoming), 1)
            self.assertEqual(upcoming[0]["provider"], "API-Football via RapidAPI")

    def test_openligadb_fixtures_are_included_and_deduplicated(self):
        history = [{"date": (NOW - timedelta(days=1)).date(), "home": "Home FC", "away": "Away FC",
                    "hg": 2, "ag": 1, "market": None}]
        kickoff = (NOW + timedelta(days=9)).isoformat()
        fixture = {"id": "openligadb-1", "home": "Home FC", "away": "Away FC",
                   "kickoff": kickoff, "validUntil": (NOW + timedelta(hours=48)).isoformat()}
        duplicate = {"home": "Home", "away": "Away", "kickoff": kickoff}
        with patch.object(open_matchday, "fixtures", return_value=[duplicate]):
            _, upcoming = analysis_sources.load("E0", [], ".", [], [], None, None, NOW,
                                                history=history, openliga_fixtures=[fixture])
        self.assertEqual(len(upcoming), 1)
        self.assertEqual(upcoming[0]["provider"], "OpenLigaDB")
        self.assertEqual(upcoming[0]["validUntil"], fixture["validUntil"])


if __name__ == "__main__":
    unittest.main()
