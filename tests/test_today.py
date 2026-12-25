import unittest
from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch

import api_football
import build
import sources


def fixture(identifier, league, kickoff, status, home_goals=0, away_goals=0):
    return {
        "fixture": {"id": identifier, "date": kickoff, "status": {"short": status, "long": status}},
        "league": {"id": league, "name": "League", "country": "Country"},
        "teams": {"home": {"name": "Home"}, "away": {"name": "Away"}},
        "goals": {"home": home_goals, "away": away_goals},
    }


class TodayTests(unittest.TestCase):
    def test_api_normalizes_only_requested_dar_day_and_actual_scores(self):
        rows = [
            fixture(1, 39, "2026-12-24T21:30:00Z", "FT", 2, 1),
            fixture(2, 40, "2026-12-25T10:00:00Z", "1H", 1, 0),
            fixture(3, 41, "2026-12-25T11:00:00Z", "NS"),
            fixture(4, 42, "2026-12-25T21:30:00Z", "FT"),
            fixture(1, 39, "2026-12-24T21:30:00Z", "FT", 2, 1),
            {},
        ]
        rows[0]["teams"]["home"]["logo"] = "https://media.api-sports.io/football/teams/1.png"
        rows[0]["teams"]["away"]["logo"] = "https://untrusted.example/logo.png"
        result = api_football.today_events(rows, date(2026, 12, 25))
        self.assertEqual([item["id"] for item in result], ["1", "2", "3"])
        self.assertEqual([item["score"] for item in result], ["2-1", "1-0", None])
        self.assertEqual(result[0]["homeLogo"], "https://media.api-sports.io/football/teams/1.png")
        self.assertIsNone(result[0]["awayLogo"])
        self.assertTrue(result[0]["finished"])
        self.assertTrue(result[1]["live"])

    def test_snapshot_uses_existing_source_for_covered_league_without_duplicates(self):
        now = datetime(2026, 12, 25, 12, tzinfo=timezone.utc)
        event = {"id": "espn-1", "kickoff": "2026-12-25T10:00:00+00:00",
                 "leagueId": "E0", "competition": "Premier League", "source": "ESPN"}
        old = {**event, "kickoff": "2026-12-24T10:00:00+00:00"}
        api = [fixture(1, 39, "2026-12-25T10:00:00Z", "FT"),
               fixture(2, 999, "2026-12-25T11:00:00Z", "1H")]
        snapshot = build.today_snapshot({"E0": {"_today": [event, old]}}, api, now, "ok")
        self.assertEqual(snapshot["date"], "2026-12-25")
        self.assertEqual([item["id"] for item in snapshot["fixtures"]], ["espn-1", "2"])
        self.assertEqual(snapshot["fixtures"][1]["competitionId"], 999)

    def test_source_keeps_finished_fixtures_outside_prediction_history(self):
        now = datetime.now(timezone.utc)
        kickoff = (now - timedelta(minutes=45)).isoformat()
        event = {"id": "done", "kickoff": kickoff, "done": True, "home": "Home", "away": "Away",
                 "homeColor": None, "awayColor": None, "off": False, "live": False,
                 "status": "Full time", "state": "post", "hg": 2, "ag": 1}
        with patch.object(sources, "espn", return_value=([event], {})):
            _, upcoming, _, _, today = sources.load(("TEST", "", "", "", "league", None))
        self.assertEqual(upcoming, [])
        if (now - timedelta(minutes=45) + timedelta(hours=3)).date() == (now + timedelta(hours=3)).date():
            self.assertEqual(today[0]["score"], "2-1")
            self.assertTrue(today[0]["finished"])


if __name__ == "__main__":
    unittest.main()
