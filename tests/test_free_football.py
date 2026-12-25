import io
import json
import tempfile
import unittest
import urllib.error
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import build
import free_football


def match(identifier, kickoff, status_id, home_score=0, away_score=1):
    return {"id": identifier, "leagueId": 99, "time": kickoff, "statusId": status_id,
            "status": "Example", "home": {"name": "Home", "score": home_score},
            "away": {"name": "Away", "score": away_score}}


class FreeFootballTests(unittest.TestCase):
    def test_normalizes_provider_data_without_fabricating_scores(self):
        rows = [match(1, "2026-12-25T01:00:00+05:00", 4, 2, 1),
                match(2, "2026-12-25T16:30:00+05:00", 3, 1, 0),
                match(3, "2026-12-25T18:00:00+05:00", 2, -1, -1),
                match(4, "2026-12-25T19:00:00+05:00", 4, -1, -1),
                match(2, "2026-12-25T16:30:00+05:00", 3), {}]
        result = free_football.today_events(rows, [{"id": 99, "name": "Test league"}], date(2026, 12, 25))
        self.assertEqual([x["id"] for x in result], ["2", "3", "4"])
        self.assertEqual([x["score"] for x in result], ["1-0", None, None])
        self.assertEqual(result[0]["competition"], "Test league")
        self.assertTrue(result[0]["live"])
        self.assertTrue(result[2]["finished"])

    def test_snapshot_retains_original_analysis_when_same_match_is_present(self):
        existing = {"id": "espn", "kickoff": "2026-12-25T10:00:00+00:00", "leagueId": "E0",
                    "home": "Home", "away": "Away", "competition": "Test league", "analysisDate": "",
                    "source": "ESPN"}
        new = [match(1, "2026-12-25T10:00:00+00:00", 3),
               {**match(2, "2026-12-25T11:00:00+00:00", 3), "home": {"name": "Other", "score": 1}}]
        snapshot = build.today_snapshot({"E0": {"_today": [existing]}}, [],
                                        datetime(2026, 12, 25, 12, tzinfo=timezone.utc), "error",
                                        new, [{"id": 99, "name": "Test league"}], "ok")
        self.assertEqual([row["id"] for row in snapshot["fixtures"]], ["espn", "2"])
        self.assertEqual(snapshot["fixtures"][0]["analysisDate"], "")

    def test_snapshot_keeps_same_teams_in_different_competitions(self):
        existing = {"id": "espn", "kickoff": "2026-12-25T10:00:00+00:00", "leagueId": "E0",
                    "home": "Home", "away": "Away", "competition": "Other competition", "source": "ESPN"}
        snapshot = build.today_snapshot({"E0": {"_today": [existing]}}, [],
                                        datetime(2026, 12, 25, 12, tzinfo=timezone.utc), "error",
                                        [match(1, "2026-12-25T10:00:00+00:00", 3)],
                                        [{"id": 99, "name": "Test league"}], "ok")
        self.assertEqual(len(snapshot["fixtures"]), 2)

    @patch.dict("os.environ", {}, clear=True)
    @patch("free_football.urllib.request.urlopen")
    def test_unconfigured_provider_never_makes_a_request(self, urlopen):
        result = free_football.fetch_today(datetime(2026, 12, 25, 12, tzinfo=timezone.utc))
        self.assertEqual(result, ([], [], "not_configured", None))
        urlopen.assert_not_called()

    def test_cache_prevents_repeat_requests_and_keeps_credentials_out_of_url(self):
        now = datetime(2026, 12, 25, 12, tzinfo=timezone.utc)
        body = {"status": "success", "response": {"matches": [match(1, now.isoformat(), 3)]}}
        with tempfile.TemporaryDirectory() as directory, \
             patch.object(free_football, "CACHE", Path(directory)), \
             patch.dict("os.environ", {"FREE_FOOTBALL_RAPIDAPI_KEY": "test-key"}, clear=True), \
             patch("free_football.urllib.request.urlopen") as urlopen:
            urlopen.return_value.__enter__.return_value = io.BytesIO(json.dumps(body).encode())
            first = free_football.fetch_resource("matches", "football-get-matches-by-date",
                                                 {"date": "20261225"}, timedelta(hours=12), now)
            second = free_football.fetch_resource("matches", "football-get-matches-by-date",
                                                  {"date": "20261225"}, timedelta(hours=12),
                                                  now + timedelta(hours=3))
            self.assertEqual(first, second)
            self.assertEqual(urlopen.call_count, 1)
            request = urlopen.call_args.args[0]
            self.assertNotIn("test-key", request.full_url)
            self.assertEqual(request.get_header("X-rapidapi-key"), "test-key")
            self.assertNotIn("test-key", (Path(directory) / "matches.json").read_text())

    def test_rate_limit_preserves_previous_data_and_delays_retries(self):
        now = datetime(2026, 12, 25, 12, tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as directory, \
             patch.object(free_football, "CACHE", Path(directory)), \
             patch.dict("os.environ", {"FREE_FOOTBALL_RAPIDAPI_KEY": "test-key"}, clear=True), \
             patch("free_football.urllib.request.urlopen") as urlopen:
            urlopen.return_value.__enter__.return_value = io.BytesIO(json.dumps({
                "status": "success", "response": {"matches": [match(1, now.isoformat(), 3)]}
            }).encode())
            args = ("matches", "football-get-matches-by-date", {}, timedelta(hours=12))
            free_football.fetch_resource(*args, now)
            urlopen.side_effect = urllib.error.HTTPError("https://example.invalid", 429, "", {}, None)
            data, status, updated = free_football.fetch_resource(*args, now + timedelta(hours=13))
            self.assertEqual(status, "limited")
            self.assertEqual(len(data), 1)
            self.assertEqual(updated, now.isoformat())
            free_football.fetch_resource(*args, now + timedelta(hours=14))
            self.assertEqual(urlopen.call_count, 2)


if __name__ == "__main__":
    unittest.main()
