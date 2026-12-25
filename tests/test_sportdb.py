import io
import json
import unittest
import urllib.error
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import analysis_sources
import sportdb


NOW = datetime(2026, 12, 25, 12, tzinfo=timezone.utc)


def fixture(kickoff, status="NS"):
    return {"league": {"id": 17},
            "fixture": {"date": kickoff.isoformat(), "status": {"short": status}},
            "teams": {"home": {"name": "Home FC"}, "away": {"name": "Away FC"}}}


class SportDBTests(unittest.TestCase):
    def payload(self, updated=NOW, rows=None):
        rows = rows if rows is not None else [fixture(NOW + timedelta(days=1))]
        return {"errors": [], "results": len(rows), "response": rows,
                "meta": {"supported": True, "generated_at": updated.isoformat()},
                "paging": {"current": 1, "total": 1}}

    def test_request_uses_header_and_rejects_bad_snapshots(self):
        with patch.dict("os.environ", {"SPORTDB_API_KEY": "test-key"}, clear=True):
            for payload, expected in ((self.payload(), True),
                                      (self.payload(NOW - timedelta(hours=4)), False),
                                      ({**self.payload(), "paging": {"current": 1, "total": 2}}, False),
                                      ({**self.payload(), "errors": ["quota"]}, False)):
                response = io.BytesIO(json.dumps(payload).encode())
                with self.subTest(payload=payload), patch.object(sportdb.urllib.request, "urlopen", return_value=response) as urlopen:
                    self.assertEqual(bool(sportdb.fetch(NOW)), expected)
                    request = urlopen.call_args.args[0]
                    self.assertEqual(request.get_header("X-api-key"), "test-key")
                    self.assertNotIn("test-key", request.full_url)
            with patch.object(sportdb.urllib.request, "urlopen", side_effect=urllib.error.URLError("offline")):
                self.assertEqual(sportdb.fetch(NOW), [])
        with patch.dict("os.environ", {}, clear=True), patch.object(sportdb.urllib.request, "urlopen") as urlopen:
            self.assertEqual(sportdb.fetch(NOW), [])
            urlopen.assert_not_called()

    def test_disputed_fixture_is_excluded_but_unmatched_or_ambiguous_is_not(self):
        kickoff = NOW + timedelta(days=1)
        match = {"home": "Home", "away": "Away", "kickoff": kickoff.isoformat()}
        teams = {"Home FC", "Away FC"}
        check = lambda rows: sportdb.conflicts("E0", [match], rows, teams, analysis_sources._team)
        self.assertEqual(check([fixture(kickoff)]), set())
        self.assertEqual(check([fixture(kickoff + timedelta(hours=1))]), {0})
        self.assertEqual(check([fixture(kickoff, "PST")]), {0})
        self.assertEqual(check([fixture(kickoff + timedelta(hours=1)), fixture(kickoff)]), set())
        self.assertEqual(check([]), set())
        self.assertEqual(sportdb.conflicts("SP1", [match], [fixture(kickoff, "PST")],
                                          teams, analysis_sources._team), set())

    def test_disputed_fixture_does_not_reach_generated_analysis(self):
        kickoff = NOW + timedelta(days=1)
        history = [{"date": (NOW - timedelta(days=1)).date(), "home": "Home FC", "away": "Away FC",
                    "hg": 2, "ag": 1, "market": None}]
        match = {"home": "Home", "away": "Away", "kickoff": kickoff.isoformat()}
        with patch.object(analysis_sources.open_matchday, "fixtures", return_value=[match]):
            _, upcoming = analysis_sources.load("E0", [], ".", [], [], None, None, NOW, history=history,
                                                sportdb_rows=[fixture(kickoff, "PST")])
        self.assertEqual(upcoming, [])


if __name__ == "__main__":
    unittest.main()
