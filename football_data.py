"""Use fresh football-data.org fixtures without changing the historical model data."""
import json
from datetime import timedelta

import api_football

LEAGUES = {"E0": "PL", "SP1": "PD", "D1": "BL1", "I1": "SA", "F1": "FL1"}
MAX_AGE = timedelta(hours=12)


def fixtures(path, now):
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        updated = api_football.parse_time(payload["updatedAt"])
        if payload["source"] != "football-data.org" or not isinstance(payload["leagues"], dict) or not updated:
            raise ValueError("invalid snapshot")
        if not timedelta(0) <= now - updated < MAX_AGE:
            print("football-data.org: snapshot is stale; predictions use existing sources.", flush=True)
            return {}
        result = {}
        for league_id, code in LEAGUES.items():
            rows = payload["leagues"][code]["upcoming"]
            if not isinstance(rows, list):
                raise ValueError("invalid fixtures")
            result[league_id] = []
            for row in rows:
                identifier, kickoff = row["id"], api_football.parse_time(row["utcDate"])
                home, away = row["homeTeam"]["name"], row["awayTeam"]["name"]
                if (type(identifier) is not int or identifier <= 0 or not kickoff
                        or not isinstance(home, str) or not home.strip()
                        or not isinstance(away, str) or not away.strip() or home == away):
                    raise ValueError("invalid fixture")
                result[league_id].append({"id": f"football-data-{identifier}", "kickoff": kickoff.isoformat(),
                                          "home": home, "away": away,
                                          "validUntil": (updated + MAX_AGE).isoformat()})
        return result
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(f"football-data.org: invalid snapshot ({error}); predictions use existing sources.", flush=True)
        return {}
