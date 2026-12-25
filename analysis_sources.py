"""Use verified OpenFootball results and safely matched authorized fixtures."""
import json
import re
import unicodedata
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import api_football
import open_matchday
import sources
import sportdb

DATASETS = {
    "E0": "en.1", "E1": "en.2", "E2": "en.3", "E3": "en.4",
    "SP1": "es.1", "SP2": "es.2", "I1": "it.1", "I2": "it.2",
    "D1": "de.1", "D2": "de.2", "F1": "fr.1", "F2": "fr.2",
    "N1": "nl.1", "P1": "pt.1", "B1": "be.1", "T1": "tr.1",
    "G1": "gr.1", "SC0": "sco.1", "AUT": "at.1", "BRA": "br.1", "UCL": "uefa.cl",
}
FREE_LEAGUES = {"E0": 7, "SP1": 11, "I1": 17, "D1": 25}
CALENDAR_LEAGUES = {"BRA", "BRA2", "ARG", "USA", "COL", "CHI", "PER", "ECU", "CHN", "NOR", "SWE", "FIN", "IRL"}


def season_date(league_id, day):
    start = date(2026, 1, 1) if league_id in CALENDAR_LEAGUES else date(2026, 7, 1)
    end = date(2028, 1, 1) if league_id in CALENDAR_LEAGUES else date(2027, 7, 1)
    return start <= day < end


def season_names(league_id):
    return {"2026", "2027"} if league_id in CALENDAR_LEAGUES else {"2026-27"}


def _team_key(name):
    text = unicodedata.normalize("NFKD", name).casefold()
    words = re.findall(r"[a-z0-9]+", "".join(c for c in text if not unicodedata.combining(c)))
    return " ".join(word for word in words if word not in {"fc", "cf", "sc", "afc"})


def _team(name, teams):
    if not isinstance(name, str) or not name.strip():
        return None
    key = _team_key(name)
    found = [candidate for candidate in teams if key and _team_key(candidate) == key]
    return found[0] if len(found) == 1 else None


def openfootball_history(league_id, archive, data_root, now):
    dataset = DATASETS.get(league_id)
    if dataset is None:
        raise sources.SourceUnavailable("No verified OpenFootball mapping for this league")
    current = now.date()
    matches, conflicts, verified = {}, set(), False
    for item in archive:
        dataset_id = item.get("id", "")
        found = re.fullmatch(r"(\d{4})(?:-\d{2})?/([A-Za-z0-9._-]+)", dataset_id)
        if not found or found[2] != dataset or dataset_id.split("/")[0] not in season_names(league_id) or not item.get("verified"):
            continue
        season, filename = dataset_id.split("/")
        path = Path(data_root) / "history" / "openfootball" / season / (filename + ".json")
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            rows = payload["matches"]
            if not isinstance(rows, list):
                raise ValueError("invalid match list")
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise sources.SourceUnavailable(f"OpenFootball dataset unavailable: {dataset_id}") from error
        verified = True
        for row in rows:
            if not isinstance(row, dict) or row.get("status") != "finished":
                continue
            try:
                day = date.fromisoformat(row["date"])
                home, away, score = row["home"], row["away"], row["score"]
                if (day > current or not season_date(league_id, day) or not isinstance(home, str) or not home.strip()
                        or not isinstance(away, str) or not away.strip() or home == away
                        or not isinstance(score, list) or len(score) != 2
                        or any(type(value) is not int or value < 0 for value in score)):
                    continue
            except (KeyError, TypeError, ValueError):
                continue
            key = (day, home, away)
            candidate = {"date": day, "home": home, "away": away, "hg": score[0], "ag": score[1], "market": None}
            if key in matches and (matches[key]["hg"], matches[key]["ag"]) != tuple(score):
                conflicts.add(key)
            matches[key] = candidate
    if not verified:
        raise sources.SourceUnavailable("No verified OpenFootball results for this league")
    for key in conflicts:
        del matches[key]
        print(f"{league_id}: conflicting OpenFootball result excluded", flush=True)
    return sorted(matches.values(), key=lambda row: row["date"])


def load(league_id, archive, data_root, api_fixtures, free_matches, free_status, free_updated, now,
         history=None, matchday_snapshot=None, sportdb_rows=(), openliga_fixtures=(), football_data_fixtures=()):
    if history is None:
        history = openfootball_history(league_id, archive, data_root, now)
    teams = {team for row in history for team in (row["home"], row["away"])}
    upcoming = []

    def add(identifier, kickoff_value, home_name, away_name, provider, valid_until=None, fixture_only=False):
        kickoff = api_football.parse_time(kickoff_value)
        home, away = _team(home_name, teams), _team(away_name, teams)
        if fixture_only and not teams:
            home, away = home_name.strip(), away_name.strip()
        if not kickoff or kickoff <= now or not season_date(league_id, kickoff.date()) or not home or not away or home == away:
            return
        if any(row["home"] == home and row["away"] == away
               and abs((api_football.parse_time(row["kickoff"]) - kickoff).total_seconds()) <= 7200 for row in upcoming):
            return
        upcoming.append({"id": identifier, "kickoff": kickoff.isoformat(), "home": home, "away": away,
                         "live": False, "status": "Scheduled", "state": "pre", "liveScore": None,
                         "provider": provider, **({"validUntil": valid_until} if valid_until else {})})

    conflicts = sportdb.conflicts(league_id, openliga_fixtures, sportdb_rows, teams, _team)
    for index, row in enumerate(openliga_fixtures):
        if index not in conflicts:
            add(row["id"], row["kickoff"], row["home"], row["away"], "OpenLigaDB", row["validUntil"])

    football_teams = teams or {name for row in football_data_fixtures for name in (row["home"], row["away"])}
    football_conflicts = sportdb.conflicts(league_id, football_data_fixtures, sportdb_rows, football_teams, _team)
    for index, row in enumerate(football_data_fixtures):
        if index in football_conflicts:
            continue
        home, away = _team(row["home"], teams), _team(row["away"], teams)
        kickoff = api_football.parse_time(row["kickoff"])
        if home and away and kickoff and any(
                item["home"] == home and item["away"] == away
                and api_football.parse_time(item["kickoff"]).date() == kickoff.date() for item in upcoming):
            continue
        add(row["id"], row["kickoff"], row["home"], row["away"], "football-data.org",
            row["validUntil"], fixture_only=True)

    api_league = api_football.LEAGUES.get(league_id)
    if api_league is not None:
        for row in api_fixtures:
            try:
                fixture, league, sides = row["fixture"], row["league"], row["teams"]
                if (league["id"] == api_league and fixture["status"]["short"] == "NS"
                        and type(fixture.get("id")) is int and fixture["id"] > 0):
                    add(f"api-{fixture['id']}", fixture["date"], sides["home"]["name"], sides["away"]["name"],
                        "API-Football via RapidAPI")
            except (KeyError, TypeError):
                continue

    free_league = FREE_LEAGUES.get(league_id)
    updated = api_football.parse_time(free_updated)
    if free_league is not None and free_status == "ok" and updated and timedelta(0) <= now - updated <= timedelta(hours=3):
        for row in free_matches:
            try:
                if (row["leagueId"] == free_league and row["statusId"] == 2
                        and type(row.get("id")) is int and row["id"] > 0):
                    add(f"free-{row['id']}", row["time"], row["home"]["name"], row["away"]["name"],
                        "Free API Live Football Data via RapidAPI")
            except (KeyError, TypeError):
                continue
    matchday_rows = open_matchday.fixtures(league_id, matchday_snapshot, now)
    fixture_teams = teams or {name for row in matchday_rows for name in (row["home"], row["away"])}
    conflicts = sportdb.conflicts(league_id, matchday_rows, sportdb_rows, fixture_teams, _team)
    if conflicts:
        print(f"{league_id}: excluded {len(conflicts)} fixtures conflicting with SportDB", flush=True)
    for index, row in enumerate(matchday_rows):
        if index in conflicts:
            continue
        home, away = _team(row["home"], teams), _team(row["away"], teams)
        kickoff = api_football.parse_time(row["kickoff"])
        if home and away and kickoff and any(
                item["home"] == home and item["away"] == away
                and api_football.parse_time(item["kickoff"]).date() == kickoff.date() for item in upcoming):
            continue
        add(f"matchday-{league_id}-{row['kickoff']}-{row['home']}-{row['away']}",
            row["kickoff"], row["home"], row["away"], "open-matchday", row.get("validUntil"), fixture_only=True)
    return history, upcoming
