import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import openfootball


class ParseMatchesTests(unittest.TestCase):
    def test_keeps_published_scores_and_does_not_invent_missing_results(self):
        payload = {
            "matches": [
                {"date": "2025-08-01", "time": "17:30", "round": "Matchday 1",
                 "team1": "Home FC", "team2": "Away FC", "score": {"ft": [2, 1]}},
                {"date": "2025-08-02", "team1": "Home FC", "team2": "Away FC", "score": {}},
            ],
        }

        self.assertEqual(openfootball.parse_matches(payload), [
            {"date": "2025-08-01", "time": "17:30", "round": "Matchday 1",
             "home": "Home FC", "away": "Away FC", "score": [2, 1], "status": "finished"},
            {"date": "2025-08-02", "time": None, "round": None,
             "home": "Home FC", "away": "Away FC", "score": None, "status": "scheduled"},
        ])

    def test_skips_rows_without_valid_date_or_teams(self):
        self.assertEqual(openfootball.parse_matches({"matches": [
            {"date": "not-a-date", "team1": "Home", "team2": "Away"},
            {"date": "2025-08-01", "team1": "", "team2": "Away"},
        ]}), [])

    def test_rejects_payload_without_match_array(self):
        with self.assertRaises(ValueError):
            openfootball.parse_matches({"games": []})

    def test_invalid_scores_are_not_rounded_into_results(self):
        self.assertIsNone(openfootball._score(1.5))
        self.assertIsNone(openfootball._score(True))
        self.assertEqual(openfootball._score("2"), 2)


class SyncArchiveTests(unittest.TestCase):
    def test_selected_seasons_exclude_other_files_and_out_of_season_rows(self):
        tree = {"truncated": False, "tree": [
            {"type": "blob", "path": "2025-26/en.1.json", "sha": "old"},
            {"type": "blob", "path": "2026-27/en.1.json", "sha": "new"},
        ]}
        dataset = {"matches": [
            {"date": "2026-06-30", "team1": "Home", "team2": "Away", "score": {"ft": [1, 0]}},
            {"date": "2026-07-01", "team1": "Home", "team2": "Away", "score": {"ft": [2, 0]}},
            {"date": "2027-07-01", "team1": "Home", "team2": "Away", "score": {"ft": [3, 0]}},
        ]}
        with tempfile.TemporaryDirectory() as temp:
            output, cache = Path(temp) / "public", Path(temp) / "cache"
            def request(url):
                if url == openfootball.TREE_URL:
                    return json.dumps(tree).encode()
                self.assertTrue(url.endswith("2026-27/en.1.json"))
                return json.dumps(dataset).encode()
            with patch.object(openfootball, "_request", side_effect=request):
                index = openfootball.sync_archive(output, cache, seasons={"2026-27"})
            self.assertEqual(len(index["datasets"]), 1)
            self.assertFalse((output / "2025-26").exists())
            saved = json.loads((output / "2026-27" / "en.1.json").read_text(encoding="utf-8"))
            self.assertEqual([row["date"] for row in saved["matches"]], ["2026-07-01"])

    def test_discovers_seasons_and_writes_attributed_static_files(self):
        path = "2025-26/en.1.json"
        tree = {"truncated": False, "tree": [{"type": "blob", "path": path, "sha": "abc123"}]}
        raw_dataset = {
            "name": "English Premier League 2025/26",
            "matches": [{"date": "2025-08-01", "team1": "Home", "team2": "Away", "score": {"ft": [1, 0]}}],
        }
        with tempfile.TemporaryDirectory() as temp:
            cache = Path(temp) / "cache"
            output = Path(temp) / "public"

            def request(url):
                if url == openfootball.TREE_URL:
                    return json.dumps(tree).encode()
                if url == f"{openfootball.RAW_URL}/{path}":
                    return json.dumps(raw_dataset).encode()
                raise AssertionError(f"Unexpected URL: {url}")

            with patch.object(openfootball, "_request", side_effect=request):
                index = openfootball.sync_archive(output, cache)

            self.assertEqual(index["license"], "CC0-1.0")
            self.assertEqual(len(index["datasets"]), 1)
            self.assertEqual(index["datasets"][0]["id"], "2025-26/en.1")
            self.assertTrue(index["datasets"][0]["verified"])
            self.assertEqual(index["datasets"][0]["file"], "history/openfootball/2025-26/en.1.json")
            saved = json.loads((output / path).read_text(encoding="utf-8"))
            self.assertEqual(saved["matches"][0]["score"], [1, 0])
            self.assertEqual(saved["provider"], "OpenFootball")
            self.assertIn("github.com/openfootball/football.json/blob/", saved["source"])

    def test_cached_tree_is_not_verified_when_discovery_fails(self):
        path = "2025-26/en.1.json"
        tree = {"truncated": False, "tree": [{"type": "blob", "path": path, "sha": "abc123"}]}
        dataset = {"name": "League", "matches": []}
        with tempfile.TemporaryDirectory() as temp:
            cache, output = Path(temp) / "cache", Path(temp) / "public"
            (cache / "2025-26").mkdir(parents=True)
            (cache / "tree.json").write_text(json.dumps(tree), encoding="utf-8")
            (cache / path).write_text(json.dumps(dataset), encoding="utf-8")
            (cache / "2025-26" / "en.1.json.sha").write_text("abc123", encoding="ascii")
            with patch.object(openfootball, "_request", side_effect=OSError("offline")):
                archive = openfootball.sync_archive(output, cache)
            self.assertFalse(archive["datasets"][0]["verified"])


if __name__ == "__main__":
    unittest.main()
