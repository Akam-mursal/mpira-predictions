import json
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import analysis_sources
import build
import sources


NOW = datetime(2026, 12, 25, 12, tzinfo=timezone.utc)


class AnalysisSourcesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.index = [{"id": "2026-27/en.1", "verified": True}]
        self.path = self.root / "history" / "openfootball" / "2026-27" / "en.1.json"
        self.path.parent.mkdir(parents=True)
        self.path.write_text(json.dumps({"matches": [
            {"date": "2026-12-20", "home": "Home FC", "away": "Away FC", "score": [2, 1], "status": "finished"},
            {"date": "2026-12-21", "home": "Away FC", "away": "Home FC", "score": [0, 0], "status": "finished"},
            {"date": "2026-12-22", "home": "Home FC", "away": "Away FC", "score": None, "status": "scheduled"},
            {"date": "2026-12-26", "home": "Home FC", "away": "Away FC", "score": [4, 0], "status": "finished"},
        ]}), encoding="utf-8")

    def load(self, api=(), free=(), status="ok", updated=None):
        return analysis_sources.load("E0", self.index, self.root, api, free, status, updated, NOW)

    def test_uses_verified_finished_results_and_fresh_matching_fixtures(self):
        kickoff = (NOW + timedelta(hours=1)).isoformat()
        fixture = {"id": 1, "leagueId": 7, "time": kickoff, "statusId": 2,
                   "home": {"name": "Home"}, "away": {"name": "Away"}}
        history, upcoming = self.load(free=[fixture], updated=NOW.isoformat())
        self.assertEqual(len(history), 2)
        self.assertEqual((upcoming[0]["home"], upcoming[0]["away"]), ("Home FC", "Away FC"))
        self.assertIsNone(upcoming[0]["liveScore"])
        self.assertIn("Free API", upcoming[0]["provider"])

    def test_does_not_use_failed_stale_or_ambiguous_fixtures(self):
        fixture = {"id": 1, "leagueId": 7, "time": (NOW + timedelta(hours=1)).isoformat(), "statusId": 2,
                   "home": {"name": "Home"}, "away": {"name": "Away"}}
        for status, updated in (("error", NOW.isoformat()), ("ok", (NOW - timedelta(hours=4)).isoformat())):
            with self.subTest(status=status):
                self.assertEqual(self.load(free=[fixture], status=status, updated=updated)[1], [])
        data = json.loads(self.path.read_text(encoding="utf-8"))
        data["matches"].append({"date": "2026-12-23", "home": "Home SC", "away": "Away FC",
                                "score": [1, 0], "status": "finished"})
        self.path.write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(self.load(free=[fixture], updated=NOW.isoformat())[1], [])

    def test_api_football_uses_only_scheduled_matching_league(self):
        fixture = {"fixture": {"id": 8, "date": (NOW + timedelta(hours=1)).isoformat(),
                               "status": {"short": "NS"}},
                   "league": {"id": 39}, "teams": {"home": {"name": "Home"}, "away": {"name": "Away"}}}
        self.assertEqual(len(self.load(api=[fixture])[1]), 1)
        fixture["fixture"]["status"]["short"] = "1H"
        self.assertEqual(self.load(api=[fixture])[1], [])
        fixture["fixture"]["status"]["short"] = "NS"
        fixture["league"]["id"] = 40
        self.assertEqual(self.load(api=[fixture])[1], [])

    def test_conflicting_results_are_excluded(self):
        data = json.loads(self.path.read_text(encoding="utf-8"))
        data["matches"].append({"date": "2026-12-20", "home": "Home FC", "away": "Away FC",
                                "score": [3, 1], "status": "finished"})
        self.path.write_text(json.dumps(data), encoding="utf-8")
        history, _ = self.load()
        self.assertEqual(len(history), 1)
        self.assertEqual(str(history[0]["date"]), "2026-12-21")

    def test_unverified_history_is_not_used(self):
        self.index[0]["verified"] = False
        with self.assertRaises(sources.SourceUnavailable):
            self.load()

    def test_build_shows_fixtures_without_verified_history_or_predictions(self):
        entry = ("E2", "England", "League One", "europe", "eng.3", "E2")
        kickoff = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
        rows = [{"home": "Home FC", "away": "Away FC", "kickoff": kickoff,
                 "validUntil": (datetime.now(timezone.utc) + timedelta(hours=12)).isoformat()}]
        with patch.object(build, "DATA", self.root), \
             patch.object(analysis_sources.open_matchday, "fixtures", return_value=rows):
            result = build.build_league(entry, {}, [], open_index=[])
        payload = json.loads((self.root / "E2.json").read_text(encoding="utf-8"))
        self.assertTrue(result["available"])
        self.assertEqual(result["upcoming"], 1)
        self.assertEqual(payload["dataSources"], ["open-matchday"])
        self.assertFalse(payload["analysisAvailable"])
        self.assertEqual(payload["results"], [])
        self.assertEqual(payload["upcoming"][0]["probs"], [None, None, None])
        self.assertFalse(payload["upcoming"][0]["analysisAvailable"])
        self.assertEqual(payload["codes"], {"Away FC": "AWA", "Home FC": "HOM"})

    def test_fixture_only_excludes_out_of_season_and_disputed_matches(self):
        kickoff = NOW + timedelta(days=1)
        rows = [{"home": "Home FC", "away": "Away FC", "kickoff": kickoff.isoformat()},
                {"home": "Home FC", "away": "Other FC", "kickoff": "2027-07-01T12:00:00+00:00"}]
        crosscheck = [{"league": {"id": 17},
                       "fixture": {"date": kickoff.isoformat(), "status": {"short": "PST"}},
                       "teams": {"home": {"name": "Home"}, "away": {"name": "Away"}}}]
        with patch.object(analysis_sources.open_matchday, "fixtures", return_value=rows):
            _, upcoming = analysis_sources.load("E0", [], self.root, [], [], None, None, NOW,
                                                history=[], sportdb_rows=crosscheck)
        self.assertEqual(upcoming, [])

    def test_build_refuses_to_publish_when_no_source_discovery_is_verified(self):
        with patch.object(build, "DATA", self.root / "dist"), \
             patch.object(build, "build_history", return_value=[{"verified": False}]), \
             patch.object(build.sys, "argv", ["build.py"]):
            with self.assertRaisesRegex(SystemExit, "refusing to publish"):
                build.main()

    def test_disabled_sources_cannot_fetch(self):
        with patch.object(sources, "fetch") as fetch:
            for operation, args in ((sources.espn, ("E0", "eng.1")), (sources.upcoming_odds, ())):
                with self.assertRaises(sources.SourceUnavailable):
                    operation(*args)
            fetch.assert_not_called()

    def test_stale_history_keeps_results_without_creating_analysis(self):
        entry = ("E0", "England", "Premier League", "europe", "eng.1", "E0")
        old = [{"date": date.today() - timedelta(days=151), "home": "Home", "away": "Away",
                "hg": 2, "ag": 1, "market": None}]
        upcoming = [{"provider": "API-Football via RapidAPI", "home": "Home", "away": "Away",
                     "kickoff": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()}]
        with patch.object(build, "DATA", self.root), \
             patch.object(build.openligadb, "history", side_effect=sources.SourceUnavailable("offline")), \
             patch.object(sources, "csv_matches", side_effect=sources.SourceUnavailable("offline")), \
             patch.object(build.analysis_sources, "load", return_value=(old, upcoming)):
            result = build.build_league(entry, {}, [])
        self.assertTrue(result["available"])
        payload = json.loads((self.root / "E0.json").read_text(encoding="utf-8"))
        self.assertEqual(payload["results"][0]["score"], "2-1")
        self.assertFalse(payload["upcoming"][0]["analysisAvailable"])
        self.assertEqual(payload["teams"], [])

    def test_history_and_fixtures_are_limited_to_requested_season(self):
        data = json.loads(self.path.read_text(encoding="utf-8"))
        data["matches"].append({"date": "2025-12-20", "home": "Home FC", "away": "Away FC",
                                "score": [3, 0], "status": "finished"})
        self.path.write_text(json.dumps(data), encoding="utf-8")
        previous = self.root / "history" / "openfootball" / "2025-26" / "en.1.json"
        previous.parent.mkdir(parents=True)
        previous.write_text(json.dumps(data), encoding="utf-8")
        self.index.append({"id": "2025-26/en.1", "verified": True})
        history, _ = self.load()
        self.assertEqual(len(history), 2)
        self.assertTrue(analysis_sources.season_date("E0", date(2027, 6, 30)))
        self.assertFalse(analysis_sources.season_date("E0", date(2027, 7, 1)))
        self.assertTrue(analysis_sources.season_date("BRA", date(2027, 12, 31)))
        self.assertFalse(analysis_sources.season_date("BRA", date(2028, 1, 1)))

    def test_out_of_season_upcoming_fixture_is_excluded(self):
        fixture = {"fixture": {"id": 8, "date": "2027-07-01T12:00:00+00:00",
                               "status": {"short": "NS"}},
                   "league": {"id": 39}, "teams": {"home": {"name": "Home"}, "away": {"name": "Away"}}}
        self.assertEqual(self.load(api=[fixture])[1], [])

    def test_build_keeps_all_results_when_model_has_insufficient_history(self):
        entry = ("E0", "England", "Premier League", "europe", "eng.1", "E0")
        games = [{"date": date(2026, 12, day), "home": "Home", "away": "Away",
                  "hg": 1, "ag": 0, "market": None} for day in range(1, 26)]
        with patch.object(build, "DATA", self.root), \
             patch.object(build.openligadb, "history", side_effect=sources.SourceUnavailable("offline")), \
             patch.object(build.analysis_sources, "load", return_value=(games, [])):
            build.build_league(entry, {}, [])
        payload = json.loads((self.root / "E0.json").read_text(encoding="utf-8"))
        self.assertEqual(len(payload["results"]), 25)
        self.assertEqual(payload["backtest"]["count"], 0)
        self.assertFalse(payload["analysisAvailable"])

    def test_premier_league_fixture_limit_applies_without_a_model(self):
        entry = ("E0", "England", "Premier League", "europe", "eng.1", "E0")
        games = [{"date": date.today() - timedelta(days=151), "home": "Home", "away": "Away",
                  "hg": 1, "ag": 0, "market": None}]
        upcoming = [{"provider": "OpenLigaDB", "home": "Home", "away": "Away",
                     "kickoff": (datetime.now(timezone.utc) + timedelta(days=day)).isoformat()}
                    for day in range(40, 0, -1)]
        with patch.object(build, "DATA", self.root), \
             patch.object(build.openligadb, "history", side_effect=sources.SourceUnavailable("offline")), \
             patch.object(build.analysis_sources, "load", return_value=(games, upcoming)):
            build.build_league(entry, {}, [])
        payload = json.loads((self.root / "E0.json").read_text(encoding="utf-8"))
        self.assertEqual(len(payload["upcoming"]), 30)
        kickoffs = [row["kickoff"] for row in payload["upcoming"]]
        self.assertEqual(kickoffs, sorted(kickoffs))


if __name__ == "__main__":
    unittest.main()
