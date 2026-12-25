"""Centrally cached 2026/27 OpenLigaDB results (ODbL 1.0)."""
import json
import random
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone

import sources

LEAGUES = {"E0": "pl", "D1": "bl1", "D2": "bl2", "N1": "ere", "GDP": "dfb",
           "UCL": "ucl", "UEL": "uel2026", "UEC": "uecl2026"}
BASE = "https://api.openligadb.de"
USER_AGENT = "AkamStats/1.0 (+https://github.com/Akam-mursal/mpira-predictions/issues)"
CHECK_INTERVAL = timedelta(hours=12)
MAX_CACHE_AGE = timedelta(hours=48)


def _request(path):
    time.sleep(random.uniform(0.1, 1.0))
    for attempt in range(3):
        try:
            request = urllib.request.Request(BASE + path, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code != 429 and error.code < 500:
                raise
            if attempt == 2:
                raise
        except (urllib.error.URLError, TimeoutError):
            if attempt == 2:
                raise
        time.sleep(2 ** (attempt + 1) + random.random())


def _time(value):
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed if parsed.tzinfo else None
    except (AttributeError, ValueError):
        return None


def _groups(rows, now, include_fixtures=False, slug=None):
    dates = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        group = row.get("group")
        group_id = group.get("groupOrderID") if isinstance(group, dict) else None
        kickoff = _time(row.get("matchDateTimeUTC"))
        if type(group_id) is int and group_id > 0 and kickoff:
            dates.setdefault(group_id, []).append(kickoff)
    if not dates:
        raise ValueError("no valid matchday groups")
    past = [(max(value for value in values if value <= now), group)
            for group, values in dates.items() if any(value <= now for value in values)]
    future = [(min(value for value in values if value > now), group)
              for group, values in dates.items() if any(value > now for value in values)]
    groups = {group for _, group in ([max(past)] if past else []) + ([min(future)] if future else [])}
    if include_fixtures:
        selected = {row["id"] for row in _fixtures(rows, slug, now, now)}
        groups.update(row["group"]["groupOrderID"] for row in rows
                      if isinstance(row, dict) and f"openligadb-{row.get('matchID')}" in selected
                      and isinstance(row.get("group"), dict)
                      and type(row["group"].get("groupOrderID")) is int
                      and row["group"]["groupOrderID"] > 0)
    return sorted(groups)


def _penalty_goals(row, home_goals, away_goals):
    goals = row.get("goals")
    if not isinstance(goals, list) or len(goals) != home_goals + away_goals:
        return None
    if any(not isinstance(goal, dict) or type(goal.get("goalID")) is not int
           or type(goal.get("scoreTeam1")) is not int or type(goal.get("scoreTeam2")) is not int
           or type(goal.get("isPenalty")) is not bool for goal in goals):
        return None
    if len({goal["goalID"] for goal in goals}) != len(goals):
        return None
    previous = (0, 0)
    home_penalties, away_penalties = 0, 0
    for goal in sorted(goals, key=lambda item: item["scoreTeam1"] + item["scoreTeam2"]):
        score = (goal["scoreTeam1"], goal["scoreTeam2"])
        change = (score[0] - previous[0], score[1] - previous[1])
        if change not in ((1, 0), (0, 1)):
            return None
        if goal["isPenalty"]:
            home_penalties += change[0]
            away_penalties += change[1]
        previous = score
    return (home_penalties, away_penalties) if previous == (home_goals, away_goals) else None


def _matches(rows, slug, now):
    if not isinstance(rows, list) or not rows:
        raise ValueError("invalid or empty match list")
    matches = {}
    for row in rows:
        if not isinstance(row, dict) or row.get("leagueShortcut") != slug or row.get("leagueSeason") != 2026:
            continue
        kickoff = _time(row.get("matchDateTimeUTC"))
        team1, team2 = row.get("team1"), row.get("team2")
        home = team1.get("teamName") if isinstance(team1, dict) else None
        away = team2.get("teamName") if isinstance(team2, dict) else None
        scores = row.get("matchResults")
        finals = [score for score in scores if isinstance(score, dict) and score.get("resultTypeID") == 2] \
            if isinstance(scores, list) else []
        if (row.get("matchIsFinished") is not True or not kickoff or kickoff > now
                or not date(2026, 7, 1) <= kickoff.date() < date(2027, 7, 1)
                or not isinstance(home, str) or not home.strip()
                or not isinstance(away, str) or not away.strip() or home.strip() == away.strip()
                or len(finals) != 1):
            continue
        hg, ag = finals[0].get("pointsTeam1"), finals[0].get("pointsTeam2")
        if type(hg) is not int or type(ag) is not int or min(hg, ag) < 0:
            continue
        match = {"date": kickoff.date(), "home": home.strip(), "away": away.strip(), "hg": hg, "ag": ag, "market": None}
        penalties = _penalty_goals(row, hg, ag)
        if penalties is not None:
            match["hps"], match["aps"] = penalties
        key = (match["date"], match["home"], match["away"])
        if key in matches and matches[key] != match:
            raise ValueError("conflicting match results")
        matches[key] = match
    if not matches:
        raise ValueError("no valid finished results for the requested season")
    return sorted(matches.values(), key=lambda row: row["date"])


def _fixtures(rows, slug, now, checked):
    expires = checked + MAX_CACHE_AGE
    if expires <= now:
        return []
    found, conflicts, ids = {}, set(), {}
    for row in rows:
        if (not isinstance(row, dict) or row.get("leagueShortcut") != slug
                or row.get("leagueSeason") != 2026 or row.get("matchIsFinished") is not False):
            continue
        kickoff = _time(row.get("matchDateTimeUTC"))
        team1, team2 = row.get("team1"), row.get("team2")
        group = row.get("group")
        group_id = group.get("groupOrderID") if isinstance(group, dict) else None
        home = team1.get("teamName") if isinstance(team1, dict) else None
        away = team2.get("teamName") if isinstance(team2, dict) else None
        match_id = row.get("matchID")
        if (not kickoff or not now < kickoff or not date(2026, 7, 1) <= kickoff.date() < date(2027, 7, 1)
                or (kickoff.hour == 0 and kickoff.minute == 0)
                or type(group_id) is not int or group_id <= 0
                or type(match_id) is not int or match_id <= 0
                or not isinstance(home, str) or not home.strip()
                or not isinstance(away, str) or not away.strip() or home.strip() == away.strip()):
            continue
        match = {"home": home.strip(), "away": away.strip(), "kickoff": kickoff.isoformat(),
                 "id": f"openligadb-{match_id}", "validUntil": expires.isoformat()}
        key = (match["home"], match["away"])
        if key in found and found[key] != match:
            conflicts.add(key)
        if match_id in ids and ids[match_id] != key:
            conflicts.update((key, ids[match_id]))
        ids[match_id] = key
        found[key] = match
    return sorted((match for key, match in found.items() if key not in conflicts),
                  key=lambda match: match["kickoff"])[:30]


def history(league_id, now, include_fixtures=False):
    slug = LEAGUES.get(league_id)
    if not slug:
        raise sources.SourceUnavailable("No OpenLigaDB mapping for this league")
    cache_file = sources.CACHE / "openligadb" / f"{slug}-2026.json"
    cached = None
    try:
        saved = json.loads(cache_file.read_text(encoding="utf-8"))
        fetched, checked = _time(saved["fetched"]), _time(saved["checked"])
        if (fetched and checked and timedelta(0) <= now - fetched
                and timedelta(0) <= now - checked <= MAX_CACHE_AGE and isinstance(saved["changes"], dict)):
            _matches(saved["rows"], slug, now)
            cached = saved
    except (OSError, ValueError, KeyError, TypeError):
        pass

    def result(saved):
        history_rows = _matches(saved["rows"], slug, now)
        if include_fixtures:
            return history_rows, saved["checked"], _fixtures(saved["rows"], slug, now, _time(saved["checked"]))
        return history_rows, saved["checked"]

    if cached and now - _time(cached["checked"]) < CHECK_INTERVAL:
        return result(cached)

    try:
        changes = {}
        if cached:
            for group in _groups(cached["rows"], now, include_fixtures, slug):
                changed = _request(f"/getlastchangedate/{slug}/2026/{group}")
                if not isinstance(changed, str) or not changed:
                    raise ValueError("invalid change timestamp")
                changes[str(group)] = changed
        if cached and changes and all(cached["changes"].get(group) == value for group, value in changes.items()):
            cached["checked"] = now.isoformat()
            saved = cached
        else:
            rows = _request(f"/getmatchdata/{slug}/2026")
            _matches(rows, slug, now)
            _groups(rows, now)
            saved = {"rows": rows, "fetched": now.isoformat(), "checked": now.isoformat(), "changes": changes}
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps(saved, ensure_ascii=False), encoding="utf-8")
        return result(saved)
    except (urllib.error.URLError, OSError, TimeoutError, ValueError, TypeError) as error:
        if cached:
            print(f"{league_id}: OpenLigaDB unavailable; using snapshot last checked {cached['checked']}: {error}", flush=True)
            return result(cached)
        raise sources.SourceUnavailable(f"OpenLigaDB unavailable: {error}") from error
