"""Private SportDB fixture checks; API responses are never published."""
import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

import api_football

URL = "https://sportdb.io/v1/football/fixtures?league=17&next=100"
LEAGUES = {"E0": 17}


def fetch(now):
    key = os.environ.get("SPORTDB_API_KEY", "").strip()
    if not key:
        print("SportDB: SPORTDB_API_KEY is not configured; fixture cross-check disabled.", flush=True)
        return []
    request = urllib.request.Request(URL, headers={"X-API-Key": key, "User-Agent": "Akam-Stats/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.load(response)
        updated = api_football.parse_time(data["meta"]["generated_at"])
        rows = data["response"]
        if (data.get("errors") or data["meta"].get("supported") is not True
                or not isinstance(rows, list) or type(data.get("results")) is not int
                or data["results"] != len(rows) or data["paging"]["current"] != 1
                or data["paging"]["total"] != 1 or not updated
                or not timedelta(0) <= now - updated <= timedelta(hours=3)):
            raise ValueError("invalid, incomplete or stale response")
        return rows
    except urllib.error.HTTPError as error:
        print(f"SportDB: HTTP {error.code}; fixture cross-check disabled.", flush=True)
    except (urllib.error.URLError, OSError, TimeoutError, ValueError, KeyError, TypeError):
        print("SportDB: request failed or response invalid; fixture cross-check disabled.", flush=True)
    return []


def conflicts(league_id, matches, rows, teams, resolve):
    """Return indexes of existing fixtures contradicted by a unique SportDB match."""
    league = LEAGUES.get(league_id)
    if league is None:
        return set()
    candidates = []
    for row in rows:
        try:
            if row["league"]["id"] != league:
                continue
            fixture, sides = row["fixture"], row["teams"]
            kickoff = api_football.parse_time(fixture["date"])
            home = resolve(sides["home"]["name"], teams)
            away = resolve(sides["away"]["name"], teams)
            status = fixture["status"]["short"]
            if home and away and kickoff and isinstance(status, str):
                candidates.append((home, away, kickoff, status))
        except (KeyError, TypeError):
            continue
    excluded = set()
    for index, match in enumerate(matches):
        home, away = resolve(match["home"], teams), resolve(match["away"], teams)
        kickoff = api_football.parse_time(match["kickoff"])
        hits = [candidate for candidate in candidates if home and away and kickoff
                and candidate[0] == home and candidate[1] == away
                and abs((candidate[2] - kickoff).total_seconds()) <= 12 * 3600]
        if len(hits) == 1 and (hits[0][3] != "NS" or abs((hits[0][2] - kickoff).total_seconds()) > 300):
            excluded.add(index)
    return excluded
