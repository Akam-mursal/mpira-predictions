"""Rate-limited build-time snapshots from Free API Live Football Data."""
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from api_football import parse_time

HOST = "free-api-live-football-data.p.rapidapi.com"
CACHE = Path(__file__).parent / "cache" / "free_football"


def fetch_resource(name, path, parameter, interval, now, allow_request=True):
    """Cache both successes and failures so repeated builds do not exhaust the free plan."""
    key = os.environ.get("FREE_FOOTBALL_RAPIDAPI_KEY", "").strip()
    if not key:
        return [], "not_configured", None
    cache_file = CACHE / f"{name}.json"
    cached = {}
    if cache_file.exists():
        try:
            cached = json.loads(cache_file.read_text(encoding="utf-8"))
            if not isinstance(cached, dict):
                raise ValueError("invalid cache")
        except (OSError, ValueError):
            print(f"Free football: invalid {name} cache; request paused.", flush=True)
            return [], "error", None
    attempted = parse_time(cached.get("attempted"))
    if not allow_request or (attempted and now - attempted < interval):
        return cached.get("data", []), cached.get("status", "error"), cached.get("updated")

    # Record the attempt before making the request. The workflow persists this cache on failure.
    cached["attempted"] = now.isoformat()
    cached["status"] = "error"
    CACHE.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(json.dumps(cached), encoding="utf-8")
    query = "?" + urllib.parse.urlencode(parameter) if parameter else ""
    request = urllib.request.Request(f"https://{HOST}/{path}{query}",
                                     headers={"X-RapidAPI-Key": key, "X-RapidAPI-Host": HOST})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = json.load(response)
        data = body.get("response") if isinstance(body, dict) else None
        rows = data.get(name) if isinstance(data, dict) else None
        if not isinstance(body, dict) or body.get("status") != "success" or not isinstance(rows, list):
            raise ValueError("unexpected provider response")
        cached.update(data=rows, status="ok", updated=now.isoformat())
    except urllib.error.HTTPError as error:
        cached["status"] = "denied" if error.code in (401, 403) else "limited" if error.code == 429 else "error"
        print(f"Free football: {name} HTTP {error.code}; using cached data.", flush=True)
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        print(f"Free football: {name} unavailable; using cached data.", flush=True)
    cache_file.write_text(json.dumps(cached), encoding="utf-8")
    return cached.get("data", []), cached["status"], cached.get("updated")


def fetch_today(now):
    dar = timezone(timedelta(hours=3))
    today = now.astimezone(dar).strftime("%Y%m%d")
    matches, status, updated = fetch_resource(
        "matches", "football-get-matches-by-date", {"date": today}, timedelta(hours=12), now)
    if status == "not_configured":
        leagues = []
    else:
        leagues, _, _ = fetch_resource("leagues", "football-get-all-leagues", {}, timedelta(days=1), now,
                                       allow_request=status not in {"denied", "limited"})
    return matches, leagues, status, updated


def today_events(matches, leagues, today):
    competitions = {row["id"]: row["name"] for row in leagues
                    if isinstance(row, dict) and type(row.get("id")) is int
                    and isinstance(row.get("name"), str) and row["name"].strip()}
    dar = timezone(timedelta(hours=3))
    result, seen = [], set()
    for row in matches:
        if not isinstance(row, dict):
            continue
        identifier, league_id = row.get("id"), row.get("leagueId")
        home, away = row.get("home"), row.get("away")
        kickoff = parse_time(row.get("time"))
        if (type(identifier) is not int or identifier in seen or type(league_id) is not int
                or not kickoff or kickoff.astimezone(dar).date() != today
                or not isinstance(home, dict) or not isinstance(away, dict)
                or not all(isinstance(team.get("name"), str) and team["name"].strip() for team in (home, away))):
            continue
        status_id = row.get("statusId")
        live, finished = status_id == 3, status_id == 4
        hg, ag = home.get("score"), away.get("score")
        score = f"{hg}-{ag}" if (live or finished) and type(hg) is int and type(ag) is int and min(hg, ag) >= 0 else None
        status = row.get("status")
        result.append({
            "id": str(identifier), "competitionId": league_id,
            "competition": competitions.get(league_id, f"League {league_id}"), "country": "",
            "kickoff": kickoff.isoformat(), "home": home["name"], "away": away["name"],
            "status": status if isinstance(status, str) else "", "live": live, "finished": finished,
            "score": score, "source": "Free API Live Football Data via RapidAPI",
            "homeLogo": None, "awayLogo": None,
        })
        seen.add(identifier)
    return result
