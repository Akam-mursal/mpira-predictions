"""Optional API-Football RapidAPI snapshot for safely matched existing fixtures."""
import json
import os
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

HOST = "api-football-v1.p.rapidapi.com"
LEAGUES = {
    "E0": 39, "E1": 40, "E2": 41, "E3": 42,
    "SP1": 140, "SP2": 141, "I1": 135, "I2": 136,
    "D1": 78, "D2": 79, "F1": 61, "F2": 62,
    "UCL": 2, "UEL": 3,
}
LIVE_STATUSES = {"1H", "HT", "2H", "ET", "BT", "P", "LIVE"}


def fetch_today():
    key = os.environ.get("RAPIDAPI_KEY", "").strip()
    if not key:
        print("API-Football: RAPIDAPI_KEY is not configured; using existing sources.", flush=True)
        return []
    today = (datetime.now(timezone.utc) + timedelta(hours=3)).date().isoformat()
    query = urllib.parse.urlencode({"date": today, "timezone": "Africa/Dar_es_Salaam"})
    request = urllib.request.Request(
        f"https://{HOST}/v3/fixtures?{query}",
        headers={"X-RapidAPI-Key": key, "X-RapidAPI-Host": HOST},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.load(response)
    except urllib.error.HTTPError as error:
        print(f"API-Football: HTTP {error.code}; using existing sources.", flush=True)
        return []
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        print("API-Football: request failed; using existing sources.", flush=True)
        return []
    if not isinstance(data, dict) or data.get("errors") or not isinstance(data.get("response"), list):
        print("API-Football: unavailable or quota/plan error; using existing sources.", flush=True)
        return []
    paging = data.get("paging") or {}
    if not isinstance(paging, dict) or paging.get("total", 1) != 1:
        print("API-Football: incomplete paginated response; using existing sources.", flush=True)
        return []
    print(f"API-Football: received {len(data['response'])} fixtures for {today}.", flush=True)
    return data["response"]


def _name(value):
    if not isinstance(value, str):
        return ""
    text = unicodedata.normalize("NFKD", value).casefold()
    return "".join(char for char in text if char.isalnum() and not unicodedata.combining(char))


def _time(value):
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.astimezone(timezone.utc) if parsed.tzinfo else None
    except (AttributeError, TypeError, ValueError, OverflowError):
        return None


def apply_snapshot(league_id, upcoming, fixtures):
    """Update live state only when competition, team names and kickoff match uniquely."""
    league = LEAGUES.get(league_id)
    if league is None:
        return upcoming, False
    candidates = []
    for row in fixtures:
        if not isinstance(row, dict):
            continue
        try:
            fixture, teams = row["fixture"], row["teams"]
            if row["league"]["id"] != league or fixture["status"]["short"] not in LIVE_STATUSES:
                continue
            home, away = _name(teams["home"]["name"]), _name(teams["away"]["name"])
            kickoff = _time(fixture["date"])
            goals = row.get("goals") or {}
            hg, ag = goals.get("home"), goals.get("away")
            if not home or not away or not kickoff or type(hg) is not int or type(ag) is not int or min(hg, ag) < 0:
                continue
            candidates.append((home, away, kickoff, fixture["status"].get("long") or "Live", f"{hg}-{ag}"))
        except (KeyError, TypeError, AttributeError):
            continue
    updated = []
    used = False
    for match in upcoming:
        kickoff = _time(match.get("kickoff"))
        home, away = _name(match.get("home")), _name(match.get("away"))
        hits = [c for c in candidates if kickoff and home and away and c[0] == home and c[1] == away
                and abs((c[2] - kickoff).total_seconds()) <= 7200]
        if len(hits) == 1:
            match = {**match, "live": True, "state": "in", "status": hits[0][3], "liveScore": hits[0][4]}
            used = True
        updated.append(match)
    return updated, used
