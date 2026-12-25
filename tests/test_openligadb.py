import json
import tempfile
import unittest
import urllib.error
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import openligadb
import markets
import engine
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

    def test_upcoming_fixtures_require_valid_season_and_expire_with_snapshot(self):
        future = {**match("2027-01-03T15:00:00Z", finished=False), "matchID": 3}
        past = {**match("2026-12-20T15:00:00Z", finished=False), "matchID": 4}
        no_time = {**match("2027-01-04T00:00:00Z", finished=False), "matchID": 5}
        wrong_season = {**match("2027-07-02T15:00:00Z", finished=False), "matchID": 6}
        untracked = {**match("2027-01-05T15:00:00Z", finished=False), "matchID": 8, "group": None}
        rows = [future, past, no_time, wrong_season, untracked]
        fixtures = openligadb._fixtures(rows, "pl", NOW, NOW)
        self.assertEqual(len(fixtures), 1)
        self.assertEqual(fixtures[0]["id"], "openligadb-3")
        self.assertEqual(fixtures[0]["validUntil"], (NOW + timedelta(hours=48)).isoformat())
        self.assertEqual(openligadb._fixtures(rows, "pl", NOW, NOW - timedelta(hours=48)), [])
        conflict = {**future, "matchID": 7, "matchDateTimeUTC": "2027-01-04T15:00:00Z"}
        self.assertEqual(openligadb._fixtures([future, conflict], "pl", NOW, NOW), [])
        reused_id = {**future, "team1": {"teamName": "Other"}}
        self.assertEqual(openligadb._fixtures([future, reused_id], "pl", NOW, NOW), [])

    def test_fixture_snapshots_refresh_when_a_future_matchday_changes(self):
        rows = self.rows + [{**match("2027-01-03T15:00:00Z", home="Other", finished=False, group=3), "matchID": 3}]
        changed = {"3": "old"}
        def request(path):
            return rows if path.startswith("/getmatchdata/") else changed.get(path.rsplit("/", 1)[-1], "unchanged")
        with patch.object(openligadb, "_request", side_effect=request) as fetch:
            _, _, fixtures = openligadb.history("E0", NOW, include_fixtures=True)
            self.assertEqual(len(fixtures), 1)
            openligadb.history("E0", NOW + timedelta(hours=13), include_fixtures=True)
            self.assertEqual(sum(call.args[0].startswith("/getmatchdata/") for call in fetch.call_args_list), 2)
            openligadb.history("E0", NOW + timedelta(hours=26), include_fixtures=True)
            self.assertEqual(sum(call.args[0].startswith("/getmatchdata/") for call in fetch.call_args_list), 2)
            changed["3"] = "new"
            openligadb.history("E0", NOW + timedelta(hours=39), include_fixtures=True)
            self.assertEqual(sum(call.args[0].startswith("/getmatchdata/") for call in fetch.call_args_list), 3)

    def test_conflicting_results_are_rejected(self):
        conflict = match("2026-12-20T12:00:00Z")
        conflict["matchResults"][1]["pointsTeam1"] = 3
        with self.assertRaisesRegex(ValueError, "conflicting"):
            openligadb._matches(self.rows + [conflict], "pl", NOW)

    def test_scored_penalties_require_complete_consistent_goal_events(self):
        events = [
            {"goalID": 1, "scoreTeam1": 1, "scoreTeam2": 0, "isPenalty": True},
            {"goalID": 2, "scoreTeam1": 1, "scoreTeam2": 1, "isPenalty": False},
            {"goalID": 3, "scoreTeam1": 2, "scoreTeam2": 1, "isPenalty": False},
        ]
        self.assertEqual(openligadb._penalty_goals({"goals": events[::-1]}, 2, 1), (1, 0))
        self.assertEqual(openligadb._penalty_goals({"goals": []}, 0, 0), (0, 0))
        self.assertIsNone(openligadb._penalty_goals({}, 0, 0))
        self.assertIsNone(openligadb._penalty_goals({"goals": events[:-1]}, 2, 1))
        self.assertIsNone(openligadb._penalty_goals({"goals": [events[0], events[0], events[2]]}, 2, 1))
        self.assertIsNone(openligadb._penalty_goals({"goals": [{**events[0], "isPenalty": None}]}, 1, 0))
        invalid = [{**event} for event in events]
        invalid[1]["scoreTeam1"] = 2
        self.assertIsNone(openligadb._penalty_goals({"goals": invalid}, 2, 1))

    def test_penalty_model_uses_scored_events_only_and_does_not_invent_red_cards(self):
        played = [{"date": NOW.date() - timedelta(days=day + 1), "home": "Home", "away": "Away",
                   "hg": 1, "ag": 0, "hps": 1 if day % 8 == 0 else 0, "aps": 0}
                  for day in range(60)]
        models = markets.fit_extras(played, NOW.date(), NOW.date() - timedelta(days=365))
        self.assertIn("scoredPens", models)
        self.assertNotIn("pens", models)
        self.assertNotIn("reds", models)
        self.assertEqual(markets.actual_values(played[0])["scoredPens"], 1)
        legacy = markets.actual_values({"hg": 0, "ag": 0, "hp": 1, "ap": 0})
        self.assertEqual(legacy["pens"], 1)
        self.assertIsNone(legacy["scoredPens"])
        for match in played:
            match["hp"], match["ap"] = 1, 0
        self.assertIn("pens", markets.fit_extras(played, NOW.date(), NOW.date() - timedelta(days=365)))
        categories = [{"id": "scoredPens", "history": None, "pick": {"p": 0.9}},
                      {"id": "result", "history": None, "pick": {"p": 0.6}, "hit": None}]
        self.assertEqual(engine.best_of(categories)["id"], "result")

    def test_derived_results_include_license_and_use_openligadb_for_predictions(self):
        import build
        results = openligadb._matches(self.rows, "pl", NOW)
        with patch.object(openligadb, "history", return_value=(results, NOW.isoformat(), [])), \
             patch.object(build, "DATA", Path(self.temp.name)), \
             patch.object(build.analysis_sources, "load", return_value=(results, [])):
            build.build_league(("E0", "England", "Premier League", "europe", "eng.1", "E0"), {})
        data = json.loads((Path(self.temp.name) / "openligadb" / "E0.json").read_text(encoding="utf-8"))
        self.assertEqual(data["license"], "ODbL-1.0")
        self.assertEqual(data["results"][0]["homeGoals"], 2)
        payload = json.loads((Path(self.temp.name) / "E0.json").read_text(encoding="utf-8"))
        self.assertEqual(payload["dataSources"], ["OpenLigaDB"])

    def test_non_english_league_displays_fixtures_and_reviewed_crests(self):
        import build
        now = datetime.now(timezone.utc)
        history = [{"date": (now - timedelta(days=1)).date(), "home": "Borussia Dortmund",
                    "away": "Other", "hg": 2, "ag": 1, "market": None}]
        fixtures = [{"id": "openligadb-9", "home": "Borussia Dortmund", "away": "Other",
                     "kickoff": (now + timedelta(days=10)).isoformat(),
                     "validUntil": (now + timedelta(hours=48)).isoformat()}]
        with patch.object(openligadb, "history", return_value=(history, now.isoformat(), fixtures)), \
             patch.object(build, "DATA", Path(self.temp.name)), \
             patch.object(build.open_matchday, "fixtures", return_value=[]):
            build.build_league(("D1", "Germany", "Bundesliga", "europe", "ger.1", "D1"), {})
        payload = json.loads((Path(self.temp.name) / "D1.json").read_text(encoding="utf-8"))
        self.assertEqual(len(payload["upcoming"]), 1)
        self.assertFalse(payload["upcoming"][0]["analysisAvailable"])
        self.assertIn("Borussia Dortmund", payload["logos"])
        self.assertNotIn("Other", payload["logos"])
        self.assertEqual(payload["dataSources"], ["OpenLigaDB"])


if __name__ == "__main__":
    unittest.main()
