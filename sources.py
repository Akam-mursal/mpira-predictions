"""Vyanzo vya data: football-data.co.uk (CSV) na ESPN (ratiba, matokeo na takwimu)."""
import csv
import io
import json
import re
import time
import urllib.request
from urllib.parse import urlsplit
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

CACHE = Path(__file__).parent / "cache" / "v2"
HISTORY_MONTHS = 36
STATS_DAYS = 400  # takwimu za kona/kadi/penalti/subs zinapakuliwa kwa kipindi hiki tu

# (id, nchi, jina, eneo, slug ya ESPN, code ya football-data au None)
LEAGUES = [
    ("E0", "England", "Premier League", "europe", "eng.1", "E0"),
    ("E1", "England", "Championship", "europe", "eng.2", "E1"),
    ("E2", "England", "League One", "europe", "eng.3", "E2"),
    ("E3", "England", "League Two", "europe", "eng.4", "E3"),
    ("E5", "England", "National League", "europe", "eng.5", None),
    ("EFA", "England", "FA Cup", "europe", "eng.fa", None),
    ("ELC", "England", "League Cup", "europe", "eng.league_cup", None),
    ("EFT", "England", "EFL Trophy", "europe", "eng.trophy", None),
    ("SP1", "Spain", "La Liga", "europe", "esp.1", "SP1"),
    ("SP2", "Spain", "La Liga 2", "europe", "esp.2", "SP2"),
    ("SCR", "Spain", "Copa del Rey", "europe", "esp.copa_del_rey", None),
    ("SSC", "Spain", "Supercopa", "europe", "esp.super_cup", None),
    ("I1", "Italy", "Serie A", "europe", "ita.1", "I1"),
    ("I2", "Italy", "Serie B", "europe", "ita.2", "I2"),
    ("ICI", "Italy", "Coppa Italia", "europe", "ita.coppa_italia", None),
    ("D1", "Germany", "Bundesliga", "europe", "ger.1", "D1"),
    ("D2", "Germany", "2. Bundesliga", "europe", "ger.2", "D2"),
    ("GDP", "Germany", "DFB-Pokal", "europe", "ger.dfb_pokal", None),
    ("F1", "France", "Ligue 1", "europe", "fra.1", "F1"),
    ("F2", "France", "Ligue 2", "europe", "fra.2", "F2"),
    ("FCD", "France", "Coupe de France", "europe", "fra.coupe_de_france", None),
    ("N1", "Netherlands", "Eredivisie", "europe", "ned.1", "N1"),
    ("P1", "Portugal", "Primeira Liga", "europe", "por.1", "P1"),
    ("B1", "Belgium", "Pro League", "europe", "bel.1", "B1"),
    ("T1", "Turkey", "Super Lig", "europe", "tur.1", "T1"),
    ("G1", "Greece", "Super League", "europe", "gre.1", "G1"),
    ("SC0", "Scotland", "Premiership", "europe", "sco.1", "SC0"),
    ("AUT", "Austria", "Bundesliga", "europe", "aut.1", None),
    ("DEN", "Denmark", "Superliga", "europe", "den.1", None),
    ("NOR", "Norway", "Eliteserien", "europe", "nor.1", None),
    ("SWE", "Sweden", "Allsvenskan", "europe", "swe.1", None),
    ("RUS", "Russia", "Premier League", "europe", "rus.1", None),
    ("BRA", "Brazil", "Serie A", "americas", "bra.1", None),
    ("BRA2", "Brazil", "Serie B", "americas", "bra.2", None),
    ("ARG", "Argentina", "Liga Profesional", "americas", "arg.1", None),
    ("USA", "USA", "MLS", "americas", "usa.1", None),
    ("USC", "USA", "US Open Cup", "americas", "usa.open", None),
    ("MEX", "Mexico", "Liga MX", "americas", "mex.1", None),
    ("COL", "Colombia", "Primera A", "americas", "col.1", None),
    ("CHI", "Chile", "Primera Division", "americas", "chi.1", None),
    ("PER", "Peru", "Liga 1", "americas", "per.1", None),
    ("ECU", "Ecuador", "LigaPro", "americas", "ecu.1", None),
    ("KSA", "Saudi Arabia", "Pro League", "asia", "ksa.1", None),
    ("JPN", "Japan", "J1 League", "asia", "jpn.1", None),
    ("CHN", "China", "Super League", "asia", "chn.1", None),
    ("IND", "India", "Super League", "asia", "ind.1", None),
    ("AUS", "Australia", "A-League", "asia", "aus.1", None),
    ("RSA", "South Africa", "Premiership", "africa", "rsa.1", None),
    ("TRK", "Türkiye", "Turkiye Kupasi", "europe", None, None),
    ("TUN", "Tunisia", "Ligue 1", "africa", None, None),
    ("EG2", "Egypt", "2. Division A", "africa", None, None),
    ("OM1", "Oman", "1st Division League", "asia", None, None),
    ("ZNL", "Zambia", "National League", "africa", None, None),
    ("CAF", "Africa", "CAF Champions League", "africa", "caf.champions", None),
    ("CFC", "Africa", "CAF Confederation Cup", "africa", "caf.confederation", None),
    ("KEN", "Kenya", "Premier League", "africa", "ken.1", None),
    ("UGA", "Uganda", "Premier League", "africa", "uga.1", None),
    ("NGA", "Nigeria", "Professional League", "africa", "nga.1", None),
    ("GHA", "Ghana", "Premier League", "africa", "gha.1", None),
    ("TZA", "Tanzania", "Premier League", "africa", None, None),
    ("UCL", "Europe", "UEFA Champions League", "europe", "uefa.champions", None),
    ("UEL", "Europe", "UEFA Europa League", "europe", "uefa.europa", None),
    ("UEC", "Europe", "UEFA Conference League", "europe", "uefa.europa.conf", None),
]


def fetch(url, attempts=4):
    for attempt in range(attempts):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.read().decode("utf-8-sig", errors="replace")
        except urllib.error.HTTPError as error:
            if error.code in (400, 404) or attempt == attempts - 1:
                raise
        except Exception:
            if attempt == attempts - 1:
                raise
        time.sleep(2 ** attempt)


def number(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def market_probs(row):
    odds = [number(row.get(k)) for k in ("AvgH", "AvgD", "AvgA")]
    if not all(odds):
        return None
    inverse = [1 / o for o in odds]
    return [v / sum(inverse) for v in inverse]


# ---------- ESPN ----------

def _event(raw):
    sides = {c["homeAway"]: c for c in raw["competitions"][0]["competitors"]}
    status = raw["status"]["type"]
    done = bool(status.get("completed"))

    def score(value):
        try:
            return int(float(value))
        except (TypeError, ValueError):
            return None

    event = {
        "id": raw["id"], "kickoff": raw["date"].replace("Z", "+00:00"), "done": done,
        "off": status.get("name") in ("STATUS_POSTPONED", "STATUS_CANCELED", "STATUS_ABANDONED"),
        "state": status.get("state"),
        "status": status.get("shortDetail") or status.get("detail") or status.get("description"),
        "live": status.get("state") == "in",
    }
    for side, key in (("home", "h"), ("away", "a")):
        team = sides[side]["team"]
        event[side] = team["displayName"]
        event[f"{side}Color"] = team.get("color")
        event[f"{side}Logo"] = team.get("logo")
        event[f"{key}g"] = score(sides[side].get("score"))
    return event


def _stats(slug, event):
    info = json.loads(fetch(f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/summary?event={event['id']}"))
    values = {}
    for team in info.get("boxscore", {}).get("teams", []):
        stats = {s["name"]: number(s.get("displayValue")) for s in team.get("statistics", [])}
        values.setdefault(team["team"]["displayName"], {}).update(stats)
    for roster in info.get("rosters", []):
        players = roster.get("roster", [])
        if players:
            values.setdefault(roster["team"]["displayName"], {})["subs"] = sum(1 for p in players if p.get("subbedIn"))
    home, away = values.get(event["home"], {}), values.get(event["away"], {})
    result = {}
    for name, keys in (("wonCorners", ("hc", "ac")), ("yellowCards", ("hy", "ay")), ("redCards", ("hr", "ar")),
                       ("penaltyKickShots", ("hp", "ap")), ("subs", ("hsub", "asub"))):
        if home.get(name) is not None and away.get(name) is not None:
            result[keys[0]], result[keys[1]] = int(home[name]), int(away[name])
    # ESPN huweka sifuri pale data inapokosekana
    if not result.get("hc") and not result.get("ac"):
        for key in ("hc", "ac", "hy", "ay", "hr", "ar", "hp", "ap"):
            result.pop(key, None)
    if not result.get("hsub") or not result.get("asub"):
        result.pop("hsub", None)
        result.pop("asub", None)

    scorer_pattern = re.compile(r"Goal!\s+.*?\.\s+([^(]+?)\s+\(")
    home_scorers, away_scorers = [], []
    for key_event in info.get("keyEvents", []):
        if key_event.get("type", {}).get("text") != "Goal":
            continue
        text = key_event.get("text") or ""
        team = (key_event.get("team") or {}).get("displayName")
        found = scorer_pattern.search(text)
        if not found or not team:
            continue
        player = found.group(1).strip()
        if team == event["home"]:
            home_scorers.append(player)
        elif team == event["away"]:
            away_scorers.append(player)
    if home_scorers:
        result["hscorers"] = home_scorers
    if away_scorers:
        result["ascorers"] = away_scorers
    return result


def _months():
    today = date.today()
    now = today.year * 12 + today.month - 1
    for index in range(now - HISTORY_MONTHS, now + 3):
        year, month = divmod(index, 12)
        yield f"{year}{month + 1:02d}", index < now - 1


def espn(league_id, slug):
    """Mechi zote za ESPN (zilizopita na zijazo) pamoja na takwimu; zilizokwisha pakuliwa hubaki kwenye cache."""
    if not slug:
        return [], {}

    path = CACHE / f"{league_id}.json"
    saved = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"months": {}, "stats": {}}
    base = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}"

    def month_events(item):
        month, settled = item
        if settled and month in saved["months"]:
            return month, saved["months"][month]
        try:
            raw = json.loads(fetch(f"{base}/scoreboard?dates={month}&limit=1000"))
            return month, [_event(e) for e in raw.get("events", [])]
        except Exception as error:
            print(f"{league_id} {month}: {error}", flush=True)
            return month, saved["months"].get(month)

    with ThreadPoolExecutor(6) as pool:
        months = dict(pool.map(month_events, list(_months())))
        saved["months"] = {k: v for k, v in months.items() if v is not None}
        events = list({e["id"]: e for items in saved["months"].values() for e in items}.values())

        oldest = (datetime.now(timezone.utc) - timedelta(days=STATS_DAYS)).isoformat()
        def needs_refresh(event):
            cached = saved["stats"].get(event["id"])
            if cached is None:
                return True
            goals = (event.get("hg") or 0) + (event.get("ag") or 0)
            if goals > 0 and "hscorers" not in cached and "ascorers" not in cached:
                return True
            return False

        missing = [e for e in events if e["done"] and e["kickoff"] >= oldest and needs_refresh(e)]

        def one(event):
            try:
                return event["id"], _stats(slug, event)
            except Exception as error:
                print(f"{league_id} {event['id']}: {error}", flush=True)
                return event["id"], None

        for key, value in pool.map(one, missing):
            if value is not None:
                saved["stats"][key] = value

    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(saved), encoding="utf-8")
    return sorted(events, key=lambda e: e["kickoff"]), saved["stats"]


# ---------- football-data.co.uk ----------

def _parse_date(text):
    for fmt in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            pass


def csv_matches(code):
    """Misimu 6 ya ligi kuu za Ulaya: matokeo, kona, kadi, shuti na odds."""
    today = date.today()
    current = today.year if today.month >= 7 else today.year - 1
    matches = []
    for start in range(current - 5, current + 1):
        season = f"{start % 100:02d}{(start + 1) % 100:02d}"
        try:
            text = fetch(f"https://www.football-data.co.uk/mmz4281/{season}/{code}.csv")
        except urllib.error.HTTPError as error:
            if error.code == 404 and start == current:  # msimu mpya bado haujaanza
                continue
            raise
        for row in csv.DictReader(io.StringIO(text)):
            day = _parse_date(row.get("Date", ""))
            hg, ag = number(row.get("FTHG")), number(row.get("FTAG"))
            if day is None or hg is None or ag is None:
                continue
            match = {"date": day, "home": row["HomeTeam"], "away": row["AwayTeam"],
                     "hg": int(hg), "ag": int(ag), "market": market_probs(row)}
            for column in ("HST", "AST", "HC", "AC", "HY", "AY", "HR", "AR"):
                value = number(row.get(column))
                if value is not None:
                    match[column.lower()] = int(value)
            matches.append(match)
    return matches


def upcoming_odds():
    try:
        rows = csv.DictReader(io.StringIO(fetch("https://www.football-data.co.uk/fixtures.csv")))
        return {(r["Div"], r["HomeTeam"], r["AwayTeam"]): market_probs(r) for r in rows}
    except Exception as error:
        print("Odds za mechi zijazo hazipatikani:", error)
        return {}


# ---------- kuunganisha ----------

def _day(event):
    return datetime.fromisoformat(event["kickoff"]).date()


def name_map(events, matches):
    """Linganisha majina ya ESPN na ya CSV kwa kutumia tarehe na matokeo ya mechi zilezile."""
    by_result = {}
    for m in matches:
        by_result.setdefault((m["date"], m["hg"], m["ag"]), []).append(m)
    votes = {}
    for e in events:
        if not e["done"]:
            continue
        found = by_result.get((_day(e), e["hg"], e["ag"]), [])
        for m in found:
            for side in ("home", "away"):
                votes.setdefault(e[side], Counter())[m[side]] += 1 / len(found)
    mapping, used = {}, set()
    # majina yenye ushahidi mkubwa kwanza, ili jina moja la CSV lisitumike mara mbili
    for name, counter in sorted(votes.items(), key=lambda item: -item[1].most_common(1)[0][1]):
        for target, score in counter.most_common():
            if target not in used and score >= 1:
                mapping[name] = target
                used.add(target)
                break
    return mapping


def team_logo(value):
    if not isinstance(value, str):
        return None
    try:
        url = urlsplit(value)
        if url.scheme == "https" and url.netloc == "a.espncdn.com" and url.path.startswith("/i/teamlogos/"):
            return value
    except ValueError:
        pass
    return None


def load(league):
    """Rudisha mechi, ratiba, rangi, nembo na matukio ya leo."""
    league_id, _, _, _, slug, code = league
    events, stats = espn(league_id, slug)
    matches = csv_matches(code) if code else []
    mapping = name_map(events, matches)

    colors, logos, upcoming, played, today_events = {}, {}, [], [], []
    index = {}
    for m in matches:
        index.setdefault((m["home"], m["away"]), []).append(m)
    now = datetime.now(timezone.utc)
    dar = timezone(timedelta(hours=3))
    for e in events:
        home, away = mapping.get(e["home"], e["home"]), mapping.get(e["away"], e["away"])
        for name, color in ((home, e["homeColor"]), (away, e["awayColor"])):
            if color:
                colors[name] = f"#{color}"
        for name, logo in ((home, e.get("homeLogo")), (away, e.get("awayLogo"))):
            logo = team_logo(logo)
            if logo:
                logos[name] = logo
        kickoff = datetime.fromisoformat(e["kickoff"])
        if kickoff.tzinfo and kickoff.astimezone(dar).date() == now.astimezone(dar).date():
            finished = bool(e["done"] and not e["off"])
            score = f"{e['hg']}-{e['ag']}" if e.get("hg") is not None and e.get("ag") is not None and (finished or e["live"]) else None
            today_events.append({
                "id": str(e["id"]), "kickoff": e["kickoff"], "home": home, "away": away,
                "status": e.get("status"), "live": bool(e.get("live")), "finished": finished,
                "score": score, "homeLogo": team_logo(e.get("homeLogo")),
                "awayLogo": team_logo(e.get("awayLogo")),
            })
        if e["off"]:
            continue
        if not e["done"]:
            if datetime.fromisoformat(e["kickoff"]) > now - timedelta(hours=3):
                live_score = f"{e['hg']}-{e['ag']}" if e["live"] and e["hg"] is not None and e["ag"] is not None else None
                upcoming.append({
                    "id": e["id"], "kickoff": e["kickoff"], "home": home, "away": away,
                    "live": e["live"], "status": e["status"], "state": e["state"], "liveScore": live_score,
                })
            continue
        day = _day(e)
        match = next((m for m in index.get((home, away), []) if abs((m["date"] - day).days) <= 2), None)
        if match is None:
            match = {"date": day, "home": home, "away": away, "hg": e["hg"], "ag": e["ag"], "market": None}
            played.append(match)
        for key, value in stats.get(e["id"], {}).items():
            match.setdefault(key, value)
    return sorted(matches + played, key=lambda m: m["date"]), upcoming, colors, logos, today_events
