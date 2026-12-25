import io
import json
import tempfile
import unittest
import urllib.error
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import analysis_sources
import football_data
from scripts import update_data

NOW = datetime(2026, 12, 25, 12, tzinfo=timezone.utc)


def match(identifier, day, status):
    return {"id": identifier, "utcDate": day, "status": status, "homeTeam": {"name": "Home FC"},
            "awayTeam": {"name": "Away FC"}, "score": {"fullTime": {"home": 2, "away": 1}}}


def snapshot():
    fixture = {"id": 5, "utcDate": (NOW + timedelta(days=1)).isoformat(),
               "homeTeam": {"name": "Home", "crest": None}, "awayTeam": {"name": "Away", "crest": None},
               "homeGoals": None, "awayGoals": None}
    return {"source": "football-data.org", "updatedAt": NOW.isoformat(),
            "leagues": {code: {"upcoming": [fixture], "recentFinished": [], "standings": None, "scorers": None}
                        for code in update_data.COMPETITIONS}}


class FootballDataUpdaterTests(unittest.TestCase):
    def test_competition_fetches_and_normalizes_all_requested_sections(self):
        now = datetime.now(timezone.utc)
        scheduled = match(1, (now + timedelta(days=1)).isoformat(), "SCHEDULED")
        previous = match(2, (now - timedelta(days=1)).isoformat(), "FINISHED")
        responses = [{"matches": [scheduled]}, {"matches": [previous]},
                     {"standings": [{"type": "TOTAL", "table": [{
                         "team": {"name": "Home FC"}, "position": 1, "points": 3,
                     }]}]},
                     {"scorers": [{"player": {"name": "Player"}, "team": {"name": "Home FC"}, "goals": 2}]}]
        class FakeClient:
            def __init__(self):
                self.calls = []

            def fetch(self, endpoint, optional=False):
                self.calls.append((endpoint, optional))
                return responses[len(self.calls) - 1]

        client = FakeClient()
        data = update_data.process_competition(client, "PL")
        self.assertEqual(len(client.calls), 4)
        self.assertTrue(client.calls[2][1])
        self.assertTrue(client.calls[3][1])
        self.assertEqual(data["upcoming"][0]["homeTeam"]["name"], "Home FC")
        self.assertEqual(data["recentFinished"][0]["homeGoals"], 2)
        self.assertEqual(data["standings"][0]["points"], 3)
        self.assertEqual(data["scorers"][0]["goals"], 2)

    def test_sorts_and_validates_matches_without_inventing_scores(self):
        rows = [match(1, "2026-12-27T12:00:00Z", "SCHEDULED"),
                match(2, "2026-12-26T12:00:00Z", "TIMED")]
        result = update_data.match_rows({"matches": rows}, {"SCHEDULED", "TIMED"})
        self.assertEqual([row["id"] for row in result], [2, 1])
        self.assertIsNone(result[0]["homeGoals"])
        with self.assertRaises(ValueError):
            update_data.match_rows({"matches": [rows[0], rows[0]]}, {"SCHEDULED", "TIMED"})
        rows[0]["status"] = "FINISHED"
        rows[0]["score"]["fullTime"]["home"] = None
        with self.assertRaises(ValueError):
            update_data.match_rows({"matches": [rows[0]]}, {"FINISHED"})

    def test_standings_and_scorers_keep_missing_values_unavailable(self):
        table = update_data.standings({"standings": [{"type": "TOTAL", "table": [{
            "team": {"name": "Home"}, "position": 1, "goalDifference": -3,
        }]}]})
        self.assertEqual(table[0]["goalDifference"], -3)
        self.assertIsNone(table[0]["playedGames"])
        self.assertIsNone(update_data.standings({"standings": []}))
        leaders = update_data.scorers({"scorers": [{"player": {"name": "Player"},
                                                     "team": {"name": "Home"}, "goals": None}]})
        self.assertIsNone(leaders[0]["goals"])
        self.assertIsNone(update_data.crest_url("https://evil.example/crest.png"))
        self.assertEqual(update_data.crest_url("https://crests.football-data.org/1.png"),
                         "https://crests.football-data.org/1.png")

    def test_retry_after_is_honoured_and_secrets_not_redirected(self):
        client = update_data.Client("private-test-token")
        limited = urllib.error.HTTPError("https://api.football-data.org/v4/a", 429, "limited",
                                         {"Retry-After": "75"}, None)
        response = io.BytesIO(b'{"matches": []}')
        with patch.object(client.opener, "open", side_effect=[limited, response]) as request, \
             patch.object(update_data.time, "monotonic", side_effect=[0, 0, 0, 0, 75]), \
             patch.object(update_data.time, "sleep") as sleep:
            self.assertEqual(client.fetch("/a"), {"matches": []})
        self.assertEqual(request.call_count, 2)
        self.assertEqual(sleep.call_args_list[-1].args[0], 75)
        self.assertEqual(update_data.retry_delay("nan"), 65)
        redirect = update_data.NoRedirect()
        with self.assertRaises(urllib.error.HTTPError):
            redirect.redirect_request(urllib.request.Request("https://api.football-data.org"),
                                      None, 302, "redirect", {}, "https://other.example/")

    def test_optional_forbidden_returns_unavailable_but_required_fails(self):
        client = update_data.Client("private-test-token")
        error = urllib.error.HTTPError("https://api.football-data.org/v4/a", 403, "forbidden", {}, None)
        with patch.object(client.opener, "open", side_effect=error), patch.object(update_data.time, "sleep"):
            self.assertIsNone(client.fetch("/a", optional=True))
            with self.assertRaisesRegex(RuntimeError, "403"):
                client.fetch("/a")

    def test_failed_or_missing_key_preserves_existing_snapshot(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "football_data.json"
            path.write_text('{"previous": true}', encoding="utf-8")
            with patch.object(update_data, "OUTPUT_PATH", path), patch.dict(update_data.os.environ, {}, clear=True):
                with self.assertRaises(SystemExit):
                    update_data.main()
            with patch.object(update_data, "OUTPUT_PATH", path), \
                 patch.dict(update_data.os.environ, {"FOOTBALL_DATA_API_KEY": "private-test-token"}), \
                 patch.object(update_data, "process_competition", side_effect=ValueError("invalid")):
                with self.assertRaises(ValueError):
                    update_data.main()
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {"previous": True})

    def test_successful_update_writes_all_competitions(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "data" / "football_data.json"
            with patch.object(update_data, "OUTPUT_PATH", path), \
                 patch.dict(update_data.os.environ, {"FOOTBALL_DATA_API_KEY": "private-test-token"}), \
                 patch.object(update_data, "process_competition", side_effect=lambda client, code: {"competition": code}):
                update_data.main()
            payload = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(set(payload["leagues"]), set(update_data.COMPETITIONS))
            self.assertNotIn("private-test-token", path.read_text(encoding="utf-8"))


class FootballDataIntegrationTests(unittest.TestCase):
    def test_fresh_matched_fixtures_are_used_but_stale_ones_are_not(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "football_data.json"
            path.write_text(json.dumps(snapshot()), encoding="utf-8")
            rows = football_data.fixtures(path, NOW)["E0"]
            history = [{"date": NOW.date() - timedelta(days=1), "home": "Home FC", "away": "Away FC",
                        "hg": 1, "ag": 0}]
            with patch.object(analysis_sources.open_matchday, "fixtures", return_value=[]):
                matches, fixtures = analysis_sources.load("E0", [], temp, [], [], None, None, NOW,
                                                           history=history, football_data_fixtures=rows)
            self.assertEqual(matches, history)
            self.assertEqual((fixtures[0]["home"], fixtures[0]["away"]), ("Home FC", "Away FC"))
            self.assertEqual(fixtures[0]["provider"], "football-data.org")
            self.assertEqual(football_data.fixtures(path, NOW + timedelta(hours=12)), {})
            self.assertEqual(football_data.fixtures(path, NOW - timedelta(seconds=1)), {})

    def test_malformed_snapshot_falls_back_to_other_sources(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "football_data.json"
            path.write_text('{"source": "football-data.org"}', encoding="utf-8")
            self.assertEqual(football_data.fixtures(path, NOW), {})

    def test_conflicting_crosscheck_does_not_restore_disputed_fixture(self):
        kickoff = (NOW + timedelta(days=1)).isoformat()
        rows = [{"id": "fd-1", "kickoff": kickoff, "home": "Home FC", "away": "Away FC",
                 "validUntil": (NOW + timedelta(hours=12)).isoformat()}]
        crosscheck = [{"league": {"id": 17},
                       "fixture": {"date": kickoff, "status": {"short": "PST"}},
                       "teams": {"home": {"name": "Home"}, "away": {"name": "Away"}}}]
        with patch.object(analysis_sources.open_matchday, "fixtures", return_value=[]):
            _, fixtures = analysis_sources.load("E0", [], ".", [], [], None, None, NOW,
                                                history=[], sportdb_rows=crosscheck, football_data_fixtures=rows)
        self.assertEqual(fixtures, [])

    def test_existing_same_day_fixture_is_not_duplicated_when_kickoffs_differ(self):
        kickoff = NOW + timedelta(days=1)
        valid = (NOW + timedelta(hours=12)).isoformat()
        football = [{"id": "fd-1", "kickoff": (kickoff + timedelta(hours=4)).isoformat(),
                     "home": "Home", "away": "Away", "validUntil": valid}]
        openliga = [{"id": "ol-1", "kickoff": kickoff.isoformat(),
                     "home": "Home FC", "away": "Away FC", "validUntil": valid}]
        history = [{"date": NOW.date() - timedelta(days=1), "home": "Home FC", "away": "Away FC",
                    "hg": 1, "ag": 0}]
        with patch.object(analysis_sources.open_matchday, "fixtures", return_value=[]):
            _, fixtures = analysis_sources.load("E0", [], ".", [], [], None, None, NOW,
                                                history=history, openliga_fixtures=openliga,
                                                football_data_fixtures=football)
        self.assertEqual([fixture["id"] for fixture in fixtures], ["ol-1"])


if __name__ == "__main__":
    unittest.main()
