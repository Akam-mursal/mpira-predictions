"""Fresh, commit-pinned open-matchday fixtures for mapped competitions."""
import csv
import io
import json
import re
import urllib.error
from datetime import datetime, timedelta, timezone

import api_football
import github_requests

BRANCH_URL = "https://api.github.com/repos/oladeeayo/open-matchday/commits/master"
RAW = "https://raw.githubusercontent.com/oladeeayo/open-matchday"
FOLDERS = {
    "E0": "ENG_1_premier-league", "E1": "ENG_2_championship",
    "E2": "ENG_3_league-one", "E3": "ENG_4_league-two",
    "SP1": "ESP_1_la-liga", "SP2": "ESP_2_segunda-division",
    "I1": "ITA_1_serie-a", "I2": "ITA_2_serie-b",
    "D1": "GER_1_bundesliga", "D2": "GER_2_2-bundesliga",
    "F1": "FRA_1_ligue-1", "F2": "FRA_2_ligue-2",
    "N1": "NED_1_eredivisie", "P1": "POR_1_primeira-liga",
    "B1": "BEL_1_pro-league", "T1": "TUR_1_super-lig",
    "G1": "GRE_1_super-league", "SC0": "SCO_1_premiership",
    "BRA": "BRA_1_serie-a", "UCL": "UEFA_1_champions-league",
}


def _read(url):
    return github_requests.request(url, BRANCH_URL)


def snapshot(now):
    try:
        commit = json.loads(_read(BRANCH_URL))["sha"]
        if not isinstance(commit, str) or not re.fullmatch(r"[a-f0-9]{40}", commit):
            raise ValueError("invalid commit")
        summary = json.loads(_read(f"{RAW}/{commit}/build_summary.json"))
        updated = api_football.parse_time(summary["generated_utc"])
        season = summary["season"]
        leagues = summary["leagues"]
        if (not updated or not timedelta(0) <= now - updated <= timedelta(hours=48)
                or not isinstance(season, str) or not re.fullmatch(r"\d{4}", season)
                or not isinstance(leagues, list)):
            raise ValueError("stale or invalid build summary")
        folders = {item["folder"].removeprefix("data/") for item in leagues
                   if isinstance(item, dict) and isinstance(item.get("folder"), str)
                   and isinstance(item.get("errors"), list) and not item["errors"]}
        return {"commit": commit, "season": season, "folders": folders,
                "expires": (updated + timedelta(hours=48)).isoformat()}
    except (urllib.error.URLError, OSError, TimeoutError, ValueError, KeyError, TypeError) as error:
        print(f"open-matchday: snapshot unavailable: {error}", flush=True)
        return None


def fixtures(league_id, info, now):
    folder = FOLDERS.get(league_id)
    if not info or not folder or folder not in info["folders"]:
        return []
    url = f"{RAW}/{info['commit']}/data/{folder}/fixtures_{info['season']}.csv"
    try:
        text = _read(url).decode("utf-8-sig")
        rows = csv.DictReader(io.StringIO(text))
        if not rows.fieldnames or not {"date", "time", "home", "away"}.issubset(rows.fieldnames):
            raise ValueError("invalid fixtures header")
        found, conflicts = {}, set()
        for row in rows:
            home, away = (row.get("home") or "").strip(), (row.get("away") or "").strip()
            try:
                local = datetime.strptime(f"{row.get('date')} {row.get('time')}", "%Y-%m-%d %H:%M")
                if local.hour == 0:
                    continue
                kickoff = local.replace(tzinfo=timezone(timedelta(hours=1))).astimezone(timezone.utc)
            except ValueError:
                continue
            if not home or not away or home == away or not now < kickoff <= now + timedelta(days=7):
                continue
            key = (home, away, row["date"])
            if key in found and found[key] != kickoff:
                conflicts.add(key)
            found[key] = kickoff
        return [{"home": home, "away": away, "kickoff": kickoff.isoformat(), "validUntil": info["expires"]}
                for (home, away, day), kickoff in found.items() if (home, away, day) not in conflicts]
    except (urllib.error.URLError, OSError, TimeoutError, UnicodeError, ValueError, csv.Error) as error:
        print(f"{league_id}: open-matchday fixtures unavailable: {error}", flush=True)
        return []
