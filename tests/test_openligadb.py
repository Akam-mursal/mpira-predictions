import json
import tempfile
import unittest
import urllib.error
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import openligadb
import sources

NOW = datetime(2026, 12, 25, 12, tzinfo=timezone.utc)


def match(day, home="Home", away="Away", finished=True, group=1):
    return {"leagueShortcut": "pl", "leagueSeason": 2026, "matchDateTimeUTC": day,
            "matchIsFinished": finished, "group": {"groupOrderID": group},
            "team1": {"teamName": home}, "team2": {"teamName": away},
            "matchResults": [{"resultTypeID": 1, "pointsTeam1": 0, "pointsTeam2": 0},
                             {"resultTypeID": 2, "pointsTeam1": 2, "pointsTeam2": 1}]}


class OpenLigaTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.cache = patch.object(sources, "CACHE", Path(self.temp.name))
        self.cache.start()
        self.addCleanup(self.cache.stop)
        self.rows = [match("2026-12-20T12:00:00Z"),
                     match("2026-12-26T12:00:00Z", finished=False, group=2)]

    def test_only_finished_in_season_scores_are_used(self):
        rows = self.rows + [
            match("2025-12-20T12:00:00Z", home="Old"),
            match("2027-01-01T12:00:00Z", home="Future"),
            {**match("2026-12-19T12:00:00Z", home="Wrong"), "leagueShortcut": "bl1"},
            {**match("2026-12-19T12:00:00Z", home="Missing"), "matchResults": []},
        ]
        results = openligadb._matches(rows, "pl", NOW)
        self.assertEqual(len(results), 1)
        self.assertEqual((results[0]["home"], results[0]["hg"], results[0]["ag"]), ("Home", 2, 1))

    def test_cache_uses_change_poll_and_refreshes_when_changed(self):
        changed = ["2026-12-25T10:00:00"]
        def request(path):
            return self.rows if path.startswith("/getmatchdata/") else changed[0]
        with patch.object(openligadb, "_request", side_effect=request) as fetch:
            first, _ = openligadb.history("E0", NOW)
            self.assertEqual(fetch.call_count, 1)
            openligadb.history("E0", NOW + timedelta(hours=1))
            self.assertEqual(fetch.call_count, 1)
            openligadb.history("E0", NOW + timedelta(hours=13))
            self.assertEqual(fetch.call_count, 4)
            openligadb.history("E0", NOW + timedelta(hours=26))
            self.assertEqual(fetch.call_count, 5)
            changed[0] = "2026-12-26T14:00:00"
            openligadb.history("E0", NOW + timedelta(hours=39))
            self.assertEqual(fetch.call_count, 7)
            self.assertEqual(first[0]["hg"], 2)

    def test_network_failure_uses_recent_cache_but_rejects_expired_cache(self):
        with patch.object(openligadb, "_request", return_value=self.rows):
            openligadb.history("E0", NOW)
        with patch.object(openligadb, "_request", side_effect=urllib.error.URLError("offline")):
            results, checked = openligadb.history("E0", NOW + timedelta(hours=13))
            self.assertEqual(len(results), 1)
            self.assertEqual(checked, NOW.isoformat())
            with self.assertRaises(sources.SourceUnavailable):
                openligadb.history("E0", NOW + timedelta(hours=49))

    def test_conflicting_results_are_rejected(self):
        conflict = match("2026-12-20T12:00:00Z")
        conflict["matchResults"][1]["pointsTeam1"] = 3
        with self.assertRaisesRegex(ValueError, "conflicting"):
            openligadb._matches(self.rows + [conflict], "pl", NOW)

    def test_derived_results_include_license_and_use_openligadb_for_predictions(self):
        import build
        results = openligadb._matches(self.rows, "pl", NOW)
        with patch.object(openligadb, "history", return_value=(results, NOW.isoformat())), \
             patch.object(build, "DATA", Path(self.temp.name)), \
             patch.object(build.analysis_sources, "load", return_value=(results, [])):
            build.build_league(("E0", "England", "Premier League", "europe", "eng.1", "E0"), {})
        data = json.loads((Path(self.temp.name) / "openligadb" / "E0.json").read_text(encoding="utf-8"))
        self.assertEqual(data["license"], "ODbL-1.0")
        self.assertEqual(data["results"][0]["homeGoals"], 2)
        payload = json.loads((Path(self.temp.name) / "E0.json").read_text(encoding="utf-8"))
        self.assertEqual(payload["dataSources"], ["OpenLigaDB"])


if __name__ == "__main__":
    unittest.main()
