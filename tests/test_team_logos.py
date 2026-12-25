import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import sources
import team_crests


class TeamLogoTests(unittest.TestCase):
    def test_only_exactly_matched_reviewed_crests_are_used(self):
        logos = team_crests.for_teams(["Borussia Dortmund", "Borussia Dortmund II", "Unknown"])
        self.assertEqual(set(logos), {"Borussia Dortmund"})
        self.assertTrue(logos["Borussia Dortmund"].startswith("https://upload.wikimedia.org/wikipedia/commons/"))

    def test_extracts_provider_logos_and_maps_to_canonical_team_names(self):
        now = datetime.now(timezone.utc)
        raw = {
            "id": "1",
            "date": (now + timedelta(hours=1)).isoformat(),
            "status": {"type": {"completed": False, "name": "STATUS_SCHEDULED", "state": "pre"}},
            "competitions": [{"competitors": [
                {"homeAway": "home", "team": {"displayName": "Home United",
                 "logo": "https://a.espncdn.com/i/teamlogos/soccer/500/1.png"}},
                {"homeAway": "away", "team": {"displayName": "Away FC",
                 "logo": "https://a.espncdn.com/i/teamlogos/soccer/500/2.png"}},
            ]}],
        }
        event = sources._event(raw)
        with patch.object(sources, "espn", return_value=([event], {})), \
             patch.object(sources, "csv_matches", return_value=[]), \
             patch.object(sources, "name_map", return_value={"Home United": "Home"}):
            _, upcoming, _, logos, _ = sources.load(("E0", "", "", "", "eng.1", "E0"))
        self.assertEqual(upcoming[0]["home"], "Home")
        self.assertEqual(logos["Home"], "https://a.espncdn.com/i/teamlogos/soccer/500/1.png")
        self.assertEqual(logos["Away FC"], "https://a.espncdn.com/i/teamlogos/soccer/500/2.png")

    def test_untrusted_or_missing_urls_are_not_used(self):
        for value in (None, "", "http://a.espncdn.com/i/teamlogos/soccer/a.png",
                      "https://a.espncdn.com.evil.example/i/teamlogos/a.png",
                      "https://a.espncdn.com/other/a.png", "javascript:alert(1)"):
            with self.subTest(value=value):
                self.assertIsNone(sources.team_logo(value))

    def test_old_cached_events_without_logos_still_load(self):
        now = datetime.now(timezone.utc)
        event = {"id": "old", "kickoff": (now + timedelta(hours=1)).isoformat(), "done": False,
                 "home": "Home", "away": "Away", "homeColor": None, "awayColor": None,
                 "off": False, "live": False, "status": "Scheduled", "state": "pre"}
        with patch.object(sources, "espn", return_value=([event], {})):
            _, upcoming, _, logos, _ = sources.load(("TEST", "", "", "", "league", None))
        self.assertEqual(len(upcoming), 1)
        self.assertEqual(logos, {})


if __name__ == "__main__":
    unittest.main()
