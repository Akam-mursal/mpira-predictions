import tempfile
import unittest
import urllib.error
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import analysis_sources
import build
import sources


class FootballDataTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.cache = patch.object(sources, "CACHE", Path(self.temp.name))
        self.cache.start()
        self.addCleanup(self.cache.stop)

    def test_valid_results_are_cached_and_invalid_rows_are_excluded(self):
        day = (date.today() - timedelta(days=1)).strftime("%d/%m/%Y")
        future = (date.today() + timedelta(days=1)).strftime("%d/%m/%Y")
        text = ("Div,Date,HomeTeam,AwayTeam,FTHG,FTAG,HST,AvgH,AvgD,AvgA\n"
                f"E0,{day},Home,Away,2,1,4,2,3,4\n"
                f"E0,{future},Home,Away,3,0,4,2,3,4\n"
                f"E0,{day},Other,Home,1.5,0,1,2,3,4\n"
                f"E1,{day},Other,Away,1,0,1,2,3,4\n")
        with patch.object(sources, "fetch", return_value=text) as fetch:
            results = sources.csv_matches("E0")
            self.assertEqual(fetch.call_count, 3)
            self.assertEqual(sources.csv_matches("E0"), results)
            self.assertEqual(fetch.call_count, 3)
        self.assertEqual(len(results), 1)
        self.assertEqual((results[0]["hg"], results[0]["ag"], results[0]["hst"]), (2, 1, 4))
        self.assertAlmostEqual(sum(results[0]["market"]), 1)

    def test_bad_or_unavailable_data_is_not_used(self):
        for value in ("not,a,match\n", urllib.error.URLError("offline")):
            with self.subTest(value=value), patch.object(sources, "fetch") as fetch:
                if isinstance(value, Exception):
                    fetch.side_effect = value
                else:
                    fetch.return_value = value
                with self.assertRaises(sources.SourceUnavailable):
                    sources.csv_matches("E0")

    def test_supplied_history_can_match_api_fixtures_without_openfootball(self):
        now = datetime.now(timezone.utc)
        history = [{"date": date.today() - timedelta(days=1), "home": "Home FC", "away": "Away FC",
                    "hg": 2, "ag": 1, "market": None}]
        fixture = {"fixture": {"id": 8, "date": (now + timedelta(hours=1)).isoformat(),
                               "status": {"short": "NS"}},
                   "league": {"id": 39}, "teams": {"home": {"name": "Home"}, "away": {"name": "Away"}}}
        used, upcoming = analysis_sources.load("E0", [], self.temp.name, [fixture], [], None, None, now,
                                                history=history)
        self.assertEqual(used, history)
        self.assertEqual((upcoming[0]["home"], upcoming[0]["away"]), ("Home FC", "Away FC"))

    def test_build_does_not_download_football_data_for_model_training(self):
        entry = ("E0", "England", "Premier League", "europe", "eng.1", "E0")
        with patch.object(sources, "csv_matches") as csv_matches, \
             patch.object(build.openligadb, "history", side_effect=sources.SourceUnavailable("offline")), \
             patch.object(build, "DATA", Path(self.temp.name)), \
             patch.object(analysis_sources, "load",
                          side_effect=[sources.SourceUnavailable("no history"), ([], [])]) as load:
            result = build.build_league(entry, {})
        self.assertFalse(result["available"])
        csv_matches.assert_not_called()
        self.assertIsNone(load.call_args_list[0].kwargs["history"])
        self.assertEqual(load.call_args_list[1].kwargs["history"], [])


if __name__ == "__main__":
    unittest.main()
