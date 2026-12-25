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
        return [], "not_configured"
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
        return [], "denied" if error.code in (401, 403) else "limited" if error.code == 429 else "error"
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        print("API-Football: request failed; using existing sources.", flush=True)
        return [], "error"
    if not isinstance(data, dict) or data.get("errors") or not isinstance(data.get("response"), list):
        print("API-Football: unavailable or quota/plan error; using existing sources.", flush=True)
        return [], "error"
    paging = data.get("paging") or {}
    if not isinstance(paging, dict) or paging.get("total", 1) != 1:
        print("API-Football: incomplete paginated response; using existing sources.", flush=True)
        return [], "error"
    print(f"API-Football: received {len(data['response'])} fixtures for {today}.", flush=True)
    return data["response"], "ok"


def _name(value):
    if not isinstance(value, str):
        return ""
    text = unicodedata.normalize("NFKD", value).casefold()
    return "".join(char for char in text if char.isalnum() and not unicodedata.combining(char))


def parse_time(value):
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.astimezone(timezone.utc) if parsed.tzinfo else None
    except (AttributeError, TypeError, ValueError, OverflowError):
        return None


def team_logo(value):
    if not isinstance(value, str):
        return None
    try:
        url = urllib.parse.urlsplit(value)
        if url.scheme == "https" and url.netloc == "media.api-sports.io" and url.path.startswith("/football/teams/"):
            return value
    except ValueError:
        pass
    return None


def today_events(fixtures, today):
    """Normalize today's published fixtures without inventing results or predictions."""
    events, seen = [], set()
    dar = timezone(timedelta(hours=3))
    for row in fixtures:
        if not isinstance(row, dict):
            continue
        try:
            fixture, teams, league = row["fixture"], row["teams"], row["league"]
            kickoff = parse_time(fixture["date"])
            identifier, league_id = fixture["id"], league["id"]
            home, away = teams["home"]["name"], teams["away"]["name"]
            competition, country = league["name"], league.get("country") or ""
            status = fixture["status"]["short"]
            status_long = fixture["status"].get("long")
            if (not kickoff or kickoff.astimezone(dar).date() != today or type(identifier) is not int
                    or type(league_id) is not int or identifier in seen
                    or not all(isinstance(s, str) and s.strip() for s in (home, away, competition, status))
                    or not isinstance(country, str)):
                continue
            live, finished = status in LIVE_STATUSES, status in {"FT", "AET", "PEN"}
            goals = row.get("goals") or {}
            hg, ag = goals.get("home"), goals.get("away")
            score = f"{hg}-{ag}" if (live or finished) and type(hg) is int and type(ag) is int and min(hg, ag) >= 0 else None
            events.append({
                "id": str(identifier), "competitionId": league_id, "competition": competition,
                "country": country, "kickoff": kickoff.isoformat(), "home": home, "away": away,
                "status": status_long if isinstance(status_long, str) and status_long else status, "live": live,
                "finished": finished, "score": score, "source": "API-Football via RapidAPI",
                "homeLogo": team_logo(teams["home"].get("logo")), "awayLogo": team_logo(teams["away"].get("logo")),
            })
            seen.add(identifier)
        except (KeyError, TypeError, AttributeError):
            continue
    return events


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
            kickoff = parse_time(fixture["date"])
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
        kickoff = parse_time(match.get("kickoff"))
        home, away = _name(match.get("home")), _name(match.get("away"))
        hits = [c for c in candidates if kickoff and home and away and c[0] == home and c[1] == away
                and abs((c[2] - kickoff).total_seconds()) <= 7200]
        if len(hits) == 1:
            match = {**match, "live": True, "state": "in", "status": hits[0][3], "liveScore": hits[0][4]}
            used = True
        updated.append(match)
    return updated, used
