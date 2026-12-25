"""Tengeneza data ya website kwenye dist/data/. Endesha baada ya `npm run build`: python build.py [ID ...]"""
import itertools
import json
import shutil
import sys
import traceback
import unicodedata
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import engine
import api_football
import free_football
import international_results
import openfootball
import sources

DATA = Path(__file__).parent / "dist" / "data"
STALE_DAYS = 150
GENERIC_WORDS = {"FC", "CF", "SC", "AC", "AS", "CD", "SK", "FK", "IF", "BK", "AFC", "CA", "SV", "CLUB", "DE", "1"}


def write(path, data):
    def rounded(value):
        if isinstance(value, float):
            return round(value, 4)
        if isinstance(value, dict):
            return {k: rounded(v) for k, v in value.items()}
        if isinstance(value, (list, tuple)):
            return [rounded(v) for v in value]
        return value

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rounded(data), separators=(",", ":"), ensure_ascii=False), encoding="utf-8")


def team_codes(names):
    """Vifupisho vya herufi 3 visivyojirudia ndani ya ligi (mf. MCI, MUN)."""
    codes, used = {}, set()
    for name in names:
        plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().upper()
        words = ["".join(c for c in w if c.isalnum()) for w in plain.replace("-", " ").split()]
        words = [w for w in words if w and w not in GENERIC_WORDS] or ["".join(filter(str.isalnum, plain)) or "X"]
        first, rest = words[0], "".join(words[1:])
        preferred = [first[0] + rest[:2] if len(words) > 1 else first[:3], first[:3]]
        fallback = (first[0] + a + b for a, b in itertools.combinations((first + rest)[1:], 2))
        numbered = (f"{first[:2]}{n}" for n in itertools.count(2))
        code = next(c for c in itertools.chain(preferred, fallback, numbered) if len(c) >= 3 and c not in used)
        codes[name] = code
        used.add(code)
    return codes


def empty_league_payload(reason, data_sources=()):
    return {
        "upcoming": [],
        "teams": [],
        "topScorers": [],
        "latest": None,
        "updated": datetime.now(timezone.utc).isoformat(),
        "dataSources": list(data_sources),
        "codes": {},
        "colors": {},
        "logos": {},
        "backtest": {
            "rows": [],
            "count": 0,
            "accuracy": None,
            "marketAccuracy": None,
            "homeBaseline": None,
            "exact": None,
            "categories": {},
        },
        "unavailableReason": reason,
    }


def build_league(entry, odds, api_fixtures=None):
    league_id, country, name, region, _, code = entry
    data_sources = (["ESPN"] if entry[4] else []) + (["football-data.co.uk"] if code else [])
    matches, upcoming, colors, logos, today_events = sources.load(entry)
    today_events = [{**event, "competition": name, "country": country, "leagueId": league_id, "source": "ESPN"}
                    for event in today_events]
    upcoming, api_used = api_football.apply_snapshot(league_id, upcoming, api_fixtures or [])
    if api_used:
        data_sources.append("API-Football via RapidAPI (scheduled snapshot)")
    # ligi ambayo chanzo hakina matokeo mapya wala ratiba haionyeshwi
    if not upcoming and (not matches or (date.today() - matches[-1]["date"]).days > STALE_DAYS):
        reason = "No recent free-source data for this league yet."
        write(DATA / f"{league_id}.json", empty_league_payload(reason, data_sources))
        print(f"{league_id}: imewekwa tupu, hakuna data mpya", flush=True)
        return {"id": league_id, "country": country, "name": name, "region": region, "upcoming": 0, "stats": [],
                "available": False, "_today": today_events}
    league = engine.League(league_id, matches, upcoming)
    backtest = league.backtest()
    try:
        overview = league.overview()
    except ValueError as error:
        if str(error) != "Data haitoshi kutengeneza model":
            raise
        write(DATA / f"{league_id}.json", empty_league_payload("Insufficient historical data for predictions.", data_sources))
        return {"id": league_id, "country": country, "name": name, "region": region, "upcoming": 0, "stats": [],
                "available": False, "_today": today_events}
    teams = overview["teams"]
    codes = team_codes(sorted(set(teams) | {t for r in backtest["rows"] for t in (r["home"], r["away"])}))
    write(DATA / f"{league_id}.json", {
        **overview, "codes": codes, "colors": colors, "logos": logos, "backtest": backtest, "dataSources": data_sources,
    })

    # faili moja kwa kila timu ya nyumbani: mechi zote inazoweza kucheza + zilizochezwa
    past = {}
    for row in backtest["rows"]:
        past.setdefault(row["home"], []).append(row)
    for index, home in enumerate(teams):
        reports = {f"{away}|": league.report(home, away, "", odds.get((code, home, away)))
                   for away in teams if away != home}
        for row in past.get(home, []):
            reports[f"{row['away']}|{row['date']}"] = league.report(home, row["away"], row["date"])
        write(DATA / league_id / f"{index}.json", reports)

    upcoming_keys = {(str(item["id"]), item["home"], item["away"]) for item in upcoming}
    past_keys = {(row["home"], row["away"], row["date"]) for row in backtest["rows"]}
    for event in today_events:
        day = api_football.parse_time(event["kickoff"]).date().isoformat()
        pair = (event["home"], event["away"])
        if event["home"] not in teams or event["away"] not in teams or event["home"] == event["away"]:
            continue
        if event["finished"] and (*pair, day) in past_keys:
            event["analysisDate"] = day
        elif not event["finished"] and (event["id"], *pair) in upcoming_keys:
            event["analysisDate"] = ""

    print(f"{league_id}: zijazo {len(overview['upcoming'])}, zilizopita {backtest['count']}", flush=True)
    return {"id": league_id, "country": country, "name": name, "region": region,
            "upcoming": len(overview["upcoming"]), "stats": sorted(backtest["categories"]), "available": True,
            "_today": today_events}


def build_history():
    history = DATA / "history"
    history_datasets, history_providers = [], []
    providers = (
        ("OpenFootball", openfootball.sync_archive,
         history / "openfootball", sources.CACHE.parent / "openfootball"),
        ("International Football Results", international_results.sync_archive,
         history / "international_results", sources.CACHE.parent / "international_results"),
    )
    for name, sync, output, cache in providers:
        try:
            archive = sync(output, cache)
            history_datasets.extend(archive["datasets"])
            history_providers.append({
                "name": archive["provider"],
                "license": archive["license"],
                "source": archive["source"],
                "updated": archive["updated"],
            })
        except Exception as error:
            print(f"{name} archive update failed: {error}", flush=True)
    write(history / "index.json", {
        "updated": datetime.now(timezone.utc).isoformat(),
        "coverage": "Partial provider-published historical results and fixtures; availability varies by competition and year.",
        "providers": history_providers,
        "datasets": sorted(history_datasets, key=lambda item: (item["season"], item["competition"]), reverse=True),
    })


def today_snapshot(built, api_fixtures, now, provider_status, free_matches=(), free_leagues=(),
                   free_status="not_configured", free_updated=None):
    dar = timezone(timedelta(hours=3))
    today = now.astimezone(dar).date()
    events = [event for item in built.values() for event in item.get("_today", [])
              if (parsed := api_football.parse_time(event["kickoff"])) and parsed.astimezone(dar).date() == today]
    covered = {api_football.LEAGUES[event["leagueId"]] for event in events
               if event["leagueId"] in api_football.LEAGUES}
    events.extend(event for event in api_football.today_events(api_fixtures, today)
                  if event["competitionId"] not in covered)
    for event in free_football.today_events(free_matches, free_leagues, today):
        kickoff = api_football.parse_time(event["kickoff"])
        duplicate = any(
            api_football._name(other.get("home")) == api_football._name(event["home"])
            and api_football._name(other.get("away")) == api_football._name(event["away"])
            and api_football._name(other.get("competition")) == api_football._name(event["competition"])
            and (other_time := api_football.parse_time(other.get("kickoff")))
            and abs((other_time - kickoff).total_seconds()) <= 7200
            for other in events
        )
        if not duplicate:
            events.append(event)
    return {"date": today.isoformat(), "updated": now.isoformat(), "apiFootballStatus": provider_status,
            "freeFootballStatus": free_status, "freeFootballUpdated": free_updated,
            "fixtures": sorted(events, key=lambda event: event["kickoff"])}


def main():
    wanted = sys.argv[1:]
    entries = [e for e in sources.LEAGUES if not wanted or e[0] in wanted]
    shutil.rmtree(DATA, ignore_errors=True)
    build_history()
    odds = sources.upcoming_odds()
    api_fixtures, provider_status = api_football.fetch_today()
    free_matches, free_leagues, free_status, free_updated = free_football.fetch_today(datetime.now(timezone.utc))
    built = {}
    with ProcessPoolExecutor(4) as pool:
        jobs = {pool.submit(build_league, e, odds, api_fixtures): e[0] for e in entries}
        for job in as_completed(jobs):
            try:
                built[jobs[job]] = job.result()
            except Exception:  # ligi moja ikishindwa, nyingine ziendelee
                print(f"{jobs[job]} imeshindwa:", flush=True)
                traceback.print_exc()
    # ligi nyingi zikikosa, ni bora kuacha website ya zamani ilivyo
    if len(built) < len(entries) * 0.7:
        sys.exit(f"Ligi {len(built)} tu kati ya {len(entries)} zimejengwa")
    write(DATA / "today.json", today_snapshot(built, api_fixtures, datetime.now(timezone.utc), provider_status,
                                               free_matches, free_leagues, free_status, free_updated))
    for item in built.values():
        item.pop("_today", None)
    write(DATA / "index.json", {
        "updated": datetime.now(timezone.utc).isoformat(),
        "leagues": [built[e[0]] for e in entries if built.get(e[0])],
    })


if __name__ == "__main__":
    main()
