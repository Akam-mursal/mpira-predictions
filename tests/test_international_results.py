import csv
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import international_results


class ParseResultsTests(unittest.TestCase):
    def test_partitions_real_results_by_year_and_preserves_venue_metadata(self):
        content = """date,home_team,away_team,home_score,away_score,tournament,city,country,neutral
1872-11-30,Scotland,England,0,0,Friendly,Glasgow,Scotland,FALSE
2024-06-01,Home,Visitors,2,1,Final,City,Country,TRUE
2024-06-02,Home,Visitors,,,Friendly,,,
"""
        grouped = international_results.parse_results(content)
        self.assertEqual(list(grouped), ["1872", "2024"])
        self.assertEqual(grouped["1872"][0]["score"], [0, 0])
        self.assertFalse(grouped["1872"][0]["neutral"])
        self.assertEqual(grouped["1872"][0]["venue"], "Glasgow, Scotland")
        self.assertTrue(grouped["2024"][0]["neutral"])
        self.assertEqual(grouped["2024"][0]["round"], "Final")
        self.assertEqual(len(grouped["2024"]), 1)

    def test_invalid_dates_and_scores_are_not_imported(self):
        content = """date,home_team,away_team,home_score,away_score,tournament,city,country,neutral
unknown,Home,Away,1,0,Friendly,City,Country,FALSE
2024-06-01,Home,Away,not-a-score,0,Friendly,City,Country,FALSE
"""
        self.assertEqual(international_results.parse_results(content), {})

    def test_published_archive_paths_resolve_from_data_root(self):
        content = (
            "date,home_team,away_team,home_score,away_score,tournament,city,country,neutral\n"
            "2024-06-01,Home,Away,2,1,Final,City,Country,FALSE\n"
        )
        tree = {"truncated": False, "tree": [{"type": "blob", "path": "results.csv", "sha": "abc123"}]}
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)

            def request(url):
                if url == international_results.TREE_URL:
                    return json.dumps(tree).encode()
                if url == international_results.RAW_URL:
                    return content.encode()
                raise AssertionError(f"Unexpected URL: {url}")

            with patch.object(international_results, "_request", side_effect=request):
                index = international_results.sync_archive(
                    root / "history" / "international_results",
                    root / "cache",
                )

            entry = index["datasets"][0]
            self.assertEqual(entry["file"], "history/international_results/2024.json")
            self.assertTrue((root / entry["file"]).is_file())


if __name__ == "__main__":
    unittest.main()
