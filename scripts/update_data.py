"""Fetch a public football-data.org snapshot without exposing the API token."""
import json
import math
import os
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlsplit

BASE_URL = "https://api.football-data.org/v4"
OUTPUT_PATH = Path(__file__).resolve().parent.parent / "data" / "football_data.json"
COMPETITIONS = ("PL", "PD", "BL1", "SA", "FL1")
MIN_INTERVAL = 6.5
MAX_RETRY_WAIT = 300


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, "Redirect refused", headers, fp)


class Client:
    def __init__(self, token):
        self.token = token
        self.opener = urllib.request.build_opener(NoRedirect())
        self.next_request = 0.0

    def fetch(self, endpoint, optional=False):
        for attempt in range(3):
            time.sleep(max(0, self.next_request - time.monotonic()))
            self.next_request = time.monotonic() + MIN_INTERVAL
            request = urllib.request.Request(
                BASE_URL + endpoint,
                headers={"X-Auth-Token": self.token, "User-Agent": "AkamStatsPro-Updater/1.0"},
            )
            try:
                with self.opener.open(request, timeout=20) as response:
                    payload = json.load(response)
                if not isinstance(payload, dict):
                    raise ValueError(f"{endpoint}: invalid response")
                return payload
            except urllib.error.HTTPError as error:
                if error.code == 403 and optional:
                    print(f"{endpoint}: access denied; data unavailable.", flush=True)
                    return None
                if error.code == 429:
                    wait = retry_delay(error.headers.get("Retry-After"))
                    if wait > MAX_RETRY_WAIT or attempt == 2:
                        raise RuntimeError(f"{endpoint}: rate limit; update aborted") from error
                    print(f"{endpoint}: rate limited; retrying in {wait:.0f} seconds.", flush=True)
                    self.next_request = max(self.next_request, time.monotonic() + wait)
                elif error.code >= 500 and attempt < 2:
                    self.next_request = max(self.next_request, time.monotonic() + 5 * (attempt + 1))
                else:
                    raise RuntimeError(f"{endpoint}: HTTP {error.code}; update aborted") from error
            except (urllib.error.URLError, TimeoutError, OSError) as error:
                if attempt == 2:
                    raise RuntimeError(f"{endpoint}: network failure; update aborted") from error
                self.next_request = max(self.next_request, time.monotonic() + 5 * (attempt + 1))
        raise RuntimeError(f"{endpoint}: retries exhausted")


def retry_delay(value):
    if not value:
        return 65.0
    try:
        seconds = float(value)
        return max(0.0, seconds) if math.isfinite(seconds) else 65.0
    except ValueError:
        try:
            target = parsedate_to_datetime(value)
            if target.tzinfo:
                return max(0.0, (target - datetime.now(timezone.utc)).total_seconds())
        except (TypeError, ValueError, OverflowError):
            pass
        return 65.0


def timestamp(value):
    if not isinstance(value, str):
        raise ValueError("Invalid match date")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            raise ValueError("Missing timezone")
        return parsed.astimezone(timezone.utc)
    except (ValueError, OverflowError) as error:
        raise ValueError("Invalid match date") from error


def number(value, *, signed=False):
    return value if type(value) is int and (signed or value >= 0) else None


def crest_url(value):
    if not isinstance(value, str):
        return None
    try:
        url = urlsplit(value)
        if url.scheme == "https" and url.netloc == "crests.football-data.org":
            return value
    except ValueError:
        pass
    return None


def team(value):
    if not isinstance(value, dict) or not isinstance(value.get("name"), str) or not value["name"].strip():
        raise ValueError("Invalid team")
    return {"name": value["name"].strip(), "crest": crest_url(value.get("crest"))}


def match_rows(payload, allowed_status):
    if not isinstance(payload, dict) or not isinstance(payload.get("matches"), list):
        raise ValueError("Invalid matches response")
    matches, seen = [], set()
    for row in payload["matches"]:
        if not isinstance(row, dict) or row.get("status") not in allowed_status:
            raise ValueError("Invalid match status")
        identifier = number(row.get("id"))
        if not identifier or identifier in seen:
            raise ValueError("Invalid or duplicate match ID")
        seen.add(identifier)
        kickoff = timestamp(row.get("utcDate"))
        home, away = team(row.get("homeTeam")), team(row.get("awayTeam"))
        if home["name"] == away["name"]:
            raise ValueError("Match has identical teams")
        score = row.get("score") or {}
        full_time = score.get("fullTime") or {}
        if not isinstance(full_time, dict):
            raise ValueError("Invalid match score")
        hg, ag = number(full_time.get("home")), number(full_time.get("away"))
        if row["status"] == "FINISHED" and (hg is None or ag is None):
            raise ValueError("Finished match has no valid score")
        matches.append({"id": identifier, "utcDate": kickoff.isoformat(), "homeTeam": home, "awayTeam": away,
                        "homeGoals": hg if row["status"] == "FINISHED" else None,
                        "awayGoals": ag if row["status"] == "FINISHED" else None})
    return sorted(matches, key=lambda match: match["utcDate"])


def standings(payload):
    if payload is None:
        return None
    groups = payload.get("standings")
    if not isinstance(groups, list):
        raise ValueError("Invalid standings response")
    tables = [group for group in groups if isinstance(group, dict) and group.get("type") == "TOTAL"]
    if not tables:
        return None
    if len(tables) != 1 or not isinstance(tables[0].get("table"), list):
        raise ValueError("Missing or ambiguous total standings")
    result = []
    for row in tables[0]["table"]:
        if not isinstance(row, dict):
            raise ValueError("Invalid standings row")
        result.append({"team": team(row.get("team")), **{
            key: number(row.get(key), signed=key == "goalDifference")
            for key in ("position", "playedGames", "won", "draw", "lost", "goalsFor", "goalsAgainst",
                        "goalDifference", "points")
        }})
    return result


def scorers(payload):
    if payload is None:
        return None
    rows = payload.get("scorers")
    if not isinstance(rows, list):
        raise ValueError("Invalid scorers response")
    result = []
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("player"), dict):
            raise ValueError("Invalid scorer")
        name = row["player"].get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Invalid scorer name")
        result.append({"player": name.strip(), "team": team(row.get("team")), "goals": number(row.get("goals"))})
    return result


def process_competition(client, code):
    prefix = f"/competitions/{code}"
    now = datetime.now(timezone.utc)
    upcoming = [row for row in match_rows(client.fetch(prefix + "/matches?status=SCHEDULED,TIMED"),
                                          {"SCHEDULED", "TIMED"}) if timestamp(row["utcDate"]) > now]
    finished = [row for row in match_rows(client.fetch(prefix + "/matches?status=FINISHED"), {"FINISHED"})
                if timestamp(row["utcDate"]) <= now]
    table = standings(client.fetch(prefix + "/standings", optional=True))
    leaders = scorers(client.fetch(prefix + "/scorers?limit=50", optional=True))
    return {"competition": code, "upcoming": upcoming[:30], "recentFinished": finished[-20:][::-1],
            "standings": table, "scorers": leaders}


def main():
    token = os.environ.get("FOOTBALL_DATA_API_KEY", "").strip()
    if not token:
        raise SystemExit("FOOTBALL_DATA_API_KEY is not configured; previous data was not changed.")
    client = Client(token)
    payload = {"source": "football-data.org", "updatedAt": datetime.now(timezone.utc).isoformat(), "leagues": {}}
    for code in COMPETITIONS:
        print(f"Updating {code}", flush=True)
        payload["leagues"][code] = process_competition(client, code)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=OUTPUT_PATH.parent, delete=False) as file:
        temporary = Path(file.name)
        try:
            json.dump(payload, file, ensure_ascii=False, indent=2)
            file.write("\n")
        except BaseException:
            temporary.unlink(missing_ok=True)
            raise
    temporary.replace(OUTPUT_PATH)
    print(f"Updated {OUTPUT_PATH}", flush=True)


if __name__ == "__main__":
    main()
