import io
import json
import tempfile
import unittest
import urllib.error
from datetime import date
from pathlib import Path
from unittest.mock import patch

import api_football
import build


def fixture(status="1H", league=39):
    return {
        "league": {"id": league},
        "fixture": {"date": "2026-12-25T13:00:00+00:00",
                    "status": {"short": status, "long": "First Half"}},
        "teams": {"home": {"name": "Arsenal"}, "away": {"name": "Chelsea"}},
        "goals": {"home": 1, "away": 0},
    }


def match():
    return {"id": "test", "home": "Arsenal", "away": "Chelsea", "kickoff": "2026-12-25T13:00:00+00:00",
            "live": False, "status": "Scheduled", "liveScore": None}


class SnapshotTests(unittest.TestCase):
    def test_only_unique_matching_live_fixture_updates_existing_match(self):
        source = [match()]
        result, used = api_football.apply_snapshot("E0", source, [fixture()])
        self.assertTrue(used)
        self.assertEqual(result[0]["liveScore"], "1-0")
        self.assertTrue(result[0]["live"])
        self.assertFalse(source[0]["live"])

    def test_ambiguous_mismatched_and_incomplete_rows_are_ignored(self):
        incomplete = fixture()
        incomplete["goals"]["home"] = None
        different_time = fixture()
        different_time["fixture"]["date"] = "2026-12-25T16:00:01+00:00"
        for fixtures in ([fixture(), fixture()], [fixture(league=40)], [fixture(status="FT")],
                         [incomplete], [different_time], [{}]):
            with self.subTest(fixtures=fixtures):
                result, used = api_football.apply_snapshot("E0", [match()], fixtures)
                self.assertFalse(used)
                self.assertEqual(result, [match()])

    def test_unmapped_league_does_not_consume_fixture(self):
        self.assertEqual(api_football.apply_snapshot("TZA", [match()], [fixture()]), ([match()], False))


class FetchTests(unittest.TestCase):
    @patch.dict("os.environ", {}, clear=True)
    @patch("api_football.urllib.request.urlopen")
    def test_missing_key_makes_no_request(self, urlopen):
        self.assertEqual(api_football.fetch_today(), ([], "not_configured"))
        urlopen.assert_not_called()

    @patch.dict("os.environ", {"RAPIDAPI_KEY": "test-key"}, clear=True)
    @patch("api_football.urllib.request.urlopen")
    def test_request_uses_headers_and_rejects_errors_or_partial_pages(self, urlopen):
        for body, expected in [
            ({"errors": [], "paging": {"total": 1}, "response": [fixture()]}, 1),
            ({"errors": {"requests": "exceeded"}, "response": []}, 0),
            ({"errors": [], "paging": {"total": 2}, "response": [fixture()]}, 0),
        ]:
            with self.subTest(body=body):
                urlopen.return_value.__enter__.return_value = io.BytesIO(json.dumps(body).encode())
                self.assertEqual(len(api_football.fetch_today()[0]), expected)
        request = urlopen.call_args.args[0]
        self.assertEqual(request.get_header("X-rapidapi-key"), "test-key")
        self.assertEqual(request.get_header("X-rapidapi-host"), api_football.HOST)
        self.assertNotIn("test-key", request.full_url)

    @patch.dict("os.environ", {"RAPIDAPI_KEY": "test-key"}, clear=True)
    @patch("api_football.urllib.request.urlopen", side_effect=urllib.error.HTTPError(
        "https://example.invalid", 429, "Too Many Requests", {}, None))
    def test_quota_error_leaves_existing_source_active(self, _urlopen):
        self.assertEqual(api_football.fetch_today(), ([], "limited"))

    @patch.dict("os.environ", {"RAPIDAPI_KEY": "test-key"}, clear=True)
    @patch("api_football.urllib.request.urlopen", side_effect=urllib.error.HTTPError(
        "https://example.invalid", 403, "Forbidden", {}, None))
    def test_denied_access_reports_status_without_exposing_credentials(self, _urlopen):
        self.assertEqual(api_football.fetch_today(), ([], "denied"))


class BuildIntegrationTests(unittest.TestCase):
    def test_build_publishes_matched_snapshot_and_attribution(self):
        class FakeLeague:
            def __init__(self, _league_id, _matches, upcoming):
                self.upcoming = upcoming

            def backtest(self):
                return {"rows": [], "count": 0, "categories": {}}

            def overview(self):
                return {"teams": [], "upcoming": self.upcoming}

        entry = ("E0", "England", "Premier League", "europe", "eng.1", "E0")
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(build, "DATA", Path(directory)), \
                 patch.object(build.sources, "load", return_value=(
                     [{"date": date.today()}], [match()], {},
                     {"Arsenal": "https://a.espncdn.com/i/teamlogos/soccer/500/1.png"}, [])), \
                 patch.object(build.engine, "League", FakeLeague):
                build.build_league(entry, {}, [fixture()])
            payload = json.loads((Path(directory) / "E0.json").read_text(encoding="utf-8"))
        self.assertEqual(payload["upcoming"][0]["liveScore"], "1-0")
        self.assertEqual(payload["logos"]["Arsenal"], "https://a.espncdn.com/i/teamlogos/soccer/500/1.png")
        self.assertIn("API-Football via RapidAPI (scheduled snapshot)", payload["dataSources"])


if __name__ == "__main__":
    unittest.main()
