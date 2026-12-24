"""Data na model za uchambuzi wa mechi (inatumiwa na build.py)."""
import csv
import io
import json
import math
import threading
import time
import urllib.request
from datetime import date, datetime, timedelta, timezone
from urllib.error import HTTPError

import markets

TTL = 600  # data ya msimu huu husomwa upya kila dakika 10
MAX_GOALS = 10

# code: (jina, slug ya fixturedownload.com)
LEAGUES = {
    "E0": ("England - Premier League", "epl"),
    "E1": ("England - Championship", "championship"),
    "SP1": ("Spain - La Liga", "la-liga"),
    "I1": ("Italy - Serie A", "serie-a"),
    "D1": ("Germany - Bundesliga", "bundesliga"),
    "F1": ("France - Ligue 1", "ligue-1"),
    "N1": ("Netherlands - Eredivisie", "eredivisie"),
    "P1": ("Portugal - Primeira Liga", "primeira-liga"),
}

# Majina ya fixturedownload.com -> majina ya football-data.co.uk
ALIASES = {
    "Man Utd": "Man United", "Spurs": "Tottenham",
    "Athletic Club": "Ath Bilbao", "Atlético de Madrid": "Ath Madrid", "CA Osasuna": "Osasuna",
    "Deportivo Alavés": "Alaves", "Elche CF": "Elche", "FC Barcelona": "Barcelona", "Getafe CF": "Getafe",
    "Levante UD": "Levante", "Málaga CF": "Malaga", "R. Racing Club": "Santander", "Rayo Vallecano": "Vallecano",
    "RC Deportivo": "La Coruna", "RCD Espanyol de Barcelona": "Espanol", "Real Betis": "Betis",
    "Real Sociedad": "Sociedad", "Sevilla FC": "Sevilla", "Valencia CF": "Valencia", "Villarreal CF": "Villarreal",
    "Internazionale": "Inter",
    "1. FC Köln": "FC Koln", "1. FC Union Berlin": "Union Berlin", "1. FSV Mainz 05": "Mainz",
    "Bayer 04 Leverkusen": "Leverkusen", "Borussia Dortmund": "Dortmund", "Borussia Mönchengladbach": "M'gladbach",
    "Eintracht Frankfurt": "Ein Frankfurt", "FC Augsburg": "Augsburg", "FC Bayern München": "Bayern Munich",
    "FC Schalke 04": "Schalke 04", "Hamburger SV": "Hamburg", "SC Paderborn 07": "Paderborn",
    "Sport-Club Freiburg": "Freiburg", "SV Elversberg": "Elversberg", "SV Werder Bremen": "Werder Bremen",
    "TSG Hoffenheim": "Hoffenheim", "VfB Stuttgart": "Stuttgart",
    "AJ Auxerre": "Auxerre", "Angers SCO": "Angers", "AS Monaco": "Monaco", "ESTAC Troyes": "Troyes",
    "FC Lorient": "Lorient", "Havre Athletic Club": "Le Havre", "Le Mans FC": "Le Mans", "LOSC Lille": "Lille",
    "OGC Nice": "Nice", "Olympique de Marseille": "Marseille", "Olympique Lyonnais": "Lyon",
    "Paris Saint-Germain": "Paris SG", "RC Lens": "Lens", "RC Strasbourg Alsace": "Strasbourg",
    "Stade Brestois 29": "Brest", "Stade Rennais FC": "Rennes", "Toulouse FC": "Toulouse",
    "Birmingham City": "Birmingham", "Blackburn Rovers": "Blackburn", "Bolton Wanderers": "Bolton",
    "Cardiff City": "Cardiff", "Charlton Athletic": "Charlton", "Derby County": "Derby", "Lincoln City": "Lincoln",
    "Norwich City": "Norwich", "Preston North End": "Preston", "Queens Park Rangers": "QPR",
    "Stoke City": "Stoke", "Swansea City": "Swansea", "West Bromwich Albion": "West Brom",
    "West Ham United": "West Ham", "Wolverhampton Wanderers": "Wolves",
    "ADO Den Haag": "Den Haag", "AZ": "AZ Alkmaar", "Excelsior Rotterdam": "Excelsior", "FC Groningen": "Groningen",
    "FC Twente": "Twente", "FC Utrecht": "Utrecht", "Fortuna Sittard": "For Sittard", "N.E.C. Nijmegen": "Nijmegen",
    "PEC Zwolle": "Zwolle", "PSV": "PSV Eindhoven", "SC Cambuur": "Cambuur", "sc Heerenveen": "Heerenveen",
    "Willem II": "Willem II",
    "Académico": "Academico Viseu", "Casa Pia AC": "Casa Pia", "CD Nacional": "Nacional",
    "Estoril Praia": "Estoril", "Estrela Amadora": "Estrela", "FC Alverca": "Alverca", "FC Arouca": "Arouca",
    "FC Famalicão": "Famalicao", "FC Porto": "Porto", "Gil Vicente FC": "Gil Vicente", "Marítimo M.": "Maritimo",
    "Moreirense FC": "Moreirense", "Rio Ave FC": "Rio Ave", "SC Braga": "Sp Braga", "SL Benfica": "Benfica",
    "Sporting CP": "Sp Lisbon", "Vitória SC": "Guimaraes",
}

_cache = {}
_locks = {}
_guard = threading.Lock()


def cached(key, ttl, loader):
    """Rudisha data ya cache; chanzo kikishindwa, tumia nakala ya zamani."""
    with _guard:
        lock = _locks.setdefault(key, threading.Lock())
    with lock:
        hit = _cache.get(key)
        if hit and (ttl is None or time.time() - hit[0] < ttl):
            return hit[1]
        try:
            value = loader()
        except Exception as error:
            if hit:
                print("Imeshindwa kusasisha", key, error)
                return hit[1]
            raise
        _cache[key] = (time.time(), value)
        return value


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8-sig", errors="replace")


def number(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def parse_date(text):
    for fmt in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            pass
    return None


def market_probs(row):
    odds = [number(row.get(k)) for k in ("AvgH", "AvgD", "AvgA")]
    if not all(odds):
        return None
    inverse = [1 / o for o in odds]
    return [v / sum(inverse) for v in inverse]


def current_start():
    today = date.today()
    return today.year if today.month >= 7 else today.year - 1


def season_matches(league, start):
    code = f"{start % 100:02d}{(start + 1) % 100:02d}"

    def load():
        try:
            text = fetch(f"https://www.football-data.co.uk/mmz4281/{code}/{league}.csv")
        except HTTPError as error:
            if error.code == 404 and start == current_start():  # msimu mpya bado haujaanza
                return []
            raise
        matches = []
        for row in csv.DictReader(io.StringIO(text)):
            day = parse_date(row.get("Date", ""))
            hg, ag = number(row.get("FTHG")), number(row.get("FTAG"))
            if day is None or hg is None or ag is None:
                continue
            matches.append({
                "date": day, "home": row["HomeTeam"], "away": row["AwayTeam"],
                "hg": int(hg), "ag": int(ag), "season": start, "market": market_probs(row),
                "hst": number(row.get("HST")), "ast": number(row.get("AST")),
                **{k.lower(): None if number(row.get(k)) is None else int(number(row.get(k)))
                   for k in ("HC", "AC", "HY", "AY", "HR", "AR")},
            })
        return matches

    return cached(("season", league, start), TTL if start == current_start() else None, load)


def schedule(league):
    def load():
        try:
            url = f"https://fixturedownload.com/feed/json/{LEAGUES[league][1]}-{current_start()}"
            rows = json.loads(fetch(url))
        except Exception as error:  # huzuia baadhi ya seva (mf. GitHub Actions)
            print(f"fixturedownload haipatikani ({error}); natumia ESPN", flush=True)
            return markets.fixtures(league)
        games = []
        for row in rows:
            kickoff = datetime.strptime(row["DateUtc"], "%Y-%m-%d %H:%M:%SZ").replace(tzinfo=timezone.utc)
            games.append({
                "kickoff": kickoff,
                "home": ALIASES.get(row["HomeTeam"], row["HomeTeam"]),
                "away": ALIASES.get(row["AwayTeam"], row["AwayTeam"]),
                "hg": row["HomeTeamScore"], "ag": row["AwayTeamScore"],
            })
        return games

    return cached(("schedule", league), TTL, load)


def upcoming_odds():
    def load():
        rows = csv.DictReader(io.StringIO(fetch("https://www.football-data.co.uk/fixtures.csv")))
        return {(r["Div"], r["HomeTeam"], r["AwayTeam"]): market_probs(r) for r in rows}

    try:
        return cached("fixtures", TTL, load)
    except Exception:
        return {}


def all_matches(league):
    """Misimu 6: ya zamani kwa head to head, 3 ya mwisho kwa model."""
    matches = []
    for start in range(current_start() - 5, current_start() + 1):
        matches += [dict(m) for m in season_matches(league, start)]
    # Matokeo mapya ambayo football-data bado haijayaweka
    seen = {(m["home"], m["away"]) for m in matches if m["season"] == current_start()}
    try:
        for g in schedule(league):
            if g["hg"] is not None and (g["home"], g["away"]) not in seen:
                matches.append({
                    "date": g["kickoff"].date(), "home": g["home"], "away": g["away"],
                    "hg": g["hg"], "ag": g["ag"], "season": current_start(), "market": None,
                    "hst": None, "ast": None, "hc": None, "ac": None,
                })
    except Exception as error:
        print("Ratiba haipatikani:", error)
    markets.attach_espn(matches, league, current_start())
    return sorted(matches, key=lambda m: m["date"])


def fit(matches, as_of):
    """Model ya Poisson: nguvu ya ushambuliaji/ulinzi, mechi za karibu zina uzito zaidi."""
    start = current_start() - 2
    data = []
    for m in matches:
        if m["date"] < as_of and m["season"] >= start:
            weight = 0.5 ** ((as_of - m["date"]).days / 240)
            data.append((m["home"], m["away"], m["hg"], m["ag"], weight))
    if len(data) < 50:
        raise ValueError("Data haitoshi kutengeneza model")
    last_season = {t for m in matches if m["season"] == current_start() - 1 for t in (m["home"], m["away"])}
    teams = {t for m in matches for t in (m["home"], m["away"])}
    # Timu mpya kwenye ligi huanzia chini kidogo ya wastani
    priors = ({t: 1.0 if t in last_season else 0.8 for t in teams},
              {t: 1.0 if t in last_season else 1.2 for t in teams})
    return markets.fit_rates(data, 4, priors, 30)


def models_for(league, matches, as_of):
    signature = (len(matches), sum(1 for m in matches if "hp" in m), sum(1 for m in matches if "hsub" in m))

    def load():
        return {"goals": fit(matches, as_of),
                "extras": markets.fit_extras(matches, as_of, current_start() - 2)}

    return cached(("models", league, as_of, signature), None, load)


def predict(model, home, away):
    lam = model["home"] * model["attack"][home] * model["defence"][away]
    mu = model["away"] * model["attack"][away] * model["defence"][home]
    rho = -0.08  # marekebisho ya Dixon-Coles kwa matokeo ya magoli machache
    pois = lambda k, rate: math.exp(-rate) * rate ** k / math.factorial(k)
    tau = {(0, 0): 1 - lam * mu * rho, (0, 1): 1 + lam * rho, (1, 0): 1 + mu * rho, (1, 1): 1 - rho}
    grid = {
        (i, j): pois(i, lam) * pois(j, mu) * tau.get((i, j), 1)
        for i in range(MAX_GOALS + 1) for j in range(MAX_GOALS + 1)
    }
    total = sum(grid.values())
    prob = lambda test: sum(p for (i, j), p in grid.items() if test(i, j)) / total
    outcome = [prob(lambda i, j: i > j), prob(lambda i, j: i == j), prob(lambda i, j: i < j)]
    top = sorted(grid.items(), key=lambda item: -item[1])[:5]
    return {
        "xg": [lam, mu],
        "probs": outcome,
        "pick": "HDA"[outcome.index(max(outcome))],
        "over25": prob(lambda i, j: i + j > 2),
        "btts": prob(lambda i, j: i > 0 and j > 0),
        "goals": [prob(lambda i, j: i + j == k) for k in range(2 * MAX_GOALS + 1)],
        "scores": [{"score": f"{i}-{j}", "p": p / total} for (i, j), p in top],
    }


def evaluate(models, home, away, match=None, calibration=None):
    """Prediction ya vipengele vyote, pamoja na option bora ya kila kimoja."""
    prediction = predict(models["goals"], home, away)
    actual = markets.actual_values(match) if match else None
    result = []
    for key, expected, options, capped in markets.categories(prediction, models["extras"], home, away):
        label, p, test = markets.best_option(options, capped)
        history = (calibration or {}).get(key)
        value = None
        if actual:
            value = actual["result" if key == "double" else key]
            if isinstance(value, bool):
                value = "yes" if value else "no"
            value = {"H": "1", "D": "X", "A": "2"}.get(value, value)
        result.append({
            "id": key, "expected": expected,
            "options": [{"label": o[0], "p": o[1]} for o in options],
            "pick": {"label": label, "p": p}, "history": history,
            "hit": test(actual) if actual else None, "actual": value,
        })
    return prediction, result


def best_of_match(categories):
    """Option bora ya mechi: uwezekano, ukitoa kiasi ambacho kipengele kilijisifu kupita kiasi huko nyuma."""
    def score(c):
        history = c["history"]
        penalty = max(0, history["said"] - history["actual"]) if history else 0
        return c["pick"]["p"] - penalty

    # red card na penalti karibu kila mara ni "Hapana", kwa hiyo hazina thamani kama chaguo kuu
    eligible = [c for c in categories
                if c["id"] not in ("reds", "pens") and c["pick"]["p"] <= markets.MAX_PICK]
    if not eligible:
        return None
    best = max(eligible, key=score)
    return {"id": best["id"], **best["pick"]}


def result_of(hg, ag):
    return "H" if hg > ag else "A" if ag > hg else "D"


def backtest(league):
    """Prediction za mechi zilizopita za msimu huu, kwa kutumia data ya kabla ya siku husika tu."""
    matches = all_matches(league)
    played = [m for m in matches if m["season"] == current_start()]
    key = ("backtest", league, len(played), sum(m["hg"] * 31 + m["ag"] for m in played),
           sum(1 for m in played if "hp" in m), sum(1 for m in played if "hsub" in m))

    def load():
        rows, tally = [], {}
        for m in played:
            p, categories = evaluate(models_for(league, matches, m["date"]), m["home"], m["away"], m)
            for c in categories:
                if c["hit"] is not None:
                    total = tally.setdefault(c["id"], {"n": 0, "said": 0, "actual": 0})
                    total["n"] += 1
                    total["said"] += c["pick"]["p"]
                    total["actual"] += c["hit"]
            actual = result_of(m["hg"], m["ag"])
            market = None
            if m["market"]:
                market = "HDA"[m["market"].index(max(m["market"]))] == actual
            rows.append({
                "date": m["date"].isoformat(), "home": m["home"], "away": m["away"],
                "score": f"{m['hg']}-{m['ag']}", "probs": p["probs"], "pick": p["pick"],
                "actual": actual, "hit": p["pick"] == actual, "marketHit": market,
                "exact": p["scores"][0]["score"] == f"{m['hg']}-{m['ag']}",
            })
        rate = lambda values: sum(values) / len(values) if values else None
        return {
            "rows": rows[::-1],
            "count": len(rows),
            "accuracy": rate([r["hit"] for r in rows]),
            "marketAccuracy": rate([r["marketHit"] for r in rows if r["marketHit"] is not None]),
            "homeBaseline": rate([r["actual"] == "H" for r in rows]),
            "exact": rate([r["exact"] for r in rows]),
            "categories": {
                k: {**v, "said": v["said"] / v["n"], "actual": v["actual"] / v["n"]} for k, v in tally.items()
            },
        }

    return cached(key, None, load)


def team_report(matches, team):
    games = [m for m in matches if team in (m["home"], m["away"])]
    rows = []
    for m in games[::-1][:6]:
        at_home = m["home"] == team
        gf, ga = (m["hg"], m["ag"]) if at_home else (m["ag"], m["hg"])
        rows.append({
            "date": m["date"].isoformat(), "opponent": m["away"] if at_home else m["home"],
            "venue": "H" if at_home else "A", "score": f"{gf}-{ga}",
            "result": "W" if gf > ga else "L" if gf < ga else "D",
        })
    season = [m for m in games if m["season"] == current_start()]
    sums = {"points": 0, "gf": 0, "ga": 0}
    for m in season:
        gf, ga = (m["hg"], m["ag"]) if m["home"] == team else (m["ag"], m["hg"])
        sums["gf"] += gf
        sums["ga"] += ga
        sums["points"] += 3 if gf > ga else 1 if gf == ga else 0

    def average(home_key, away_key):
        values = [m[home_key] if m["home"] == team else m[away_key] for m in season]
        values = [v for v in values if v is not None]
        return sum(values) / len(values) if values else None

    return {
        "form": rows, "played": len(season), **sums,
        "shotsOnTarget": average("hst", "ast"), "corners": average("hc", "ac"),
    }


def head_to_head(matches, home, away):
    games = [m for m in matches if {m["home"], m["away"]} == {home, away}]
    summary = {"home": 0, "draw": 0, "away": 0}
    for m in games:
        winner = result_of(m["hg"], m["ag"])
        if winner == "D":
            summary["draw"] += 1
        else:
            team = m["home"] if winner == "H" else m["away"]
            summary["home" if team == home else "away"] += 1
    return {
        **summary,
        "games": [
            {"date": m["date"].isoformat(), "home": m["home"], "away": m["away"], "score": f"{m['hg']}-{m['ag']}"}
            for m in games[::-1][:10]
        ],
    }


def match_report(league, home, away, day):
    matches = all_matches(league)
    as_of = date.fromisoformat(day) if day else date.today() + timedelta(days=1)
    before = [m for m in matches if m["date"] < as_of]
    models = models_for(league, matches, as_of)
    teams = models["goals"]["attack"]
    if home == away or home not in teams or away not in teams:
        raise ValueError(f"Timu haijulikani: {home} / {away}")
    match = next((m for m in matches
                  if day and m["date"] == as_of and m["home"] == home and m["away"] == away), None)
    prediction, categories = evaluate(models, home, away, match, backtest(league)["categories"])
    return {
        "home": home, "away": away, "actual": f"{match['hg']}-{match['ag']}" if match else None,
        "prediction": prediction, "categories": categories, "best": best_of_match(categories),
        "market": None if day else upcoming_odds().get((league, home, away)),
        "homeTeam": team_report(before, home),
        "awayTeam": team_report(before, away),
        "h2h": head_to_head(before, home, away),
    }


def overview(league):
    matches = all_matches(league)
    models = models_for(league, matches, date.today() + timedelta(days=1))
    model = models["goals"]
    calibration = backtest(league)["categories"]
    now = datetime.now(timezone.utc)
    upcoming = []
    for g in sorted(schedule(league), key=lambda g: g["kickoff"]):
        live_window = g["kickoff"] > now - timedelta(hours=3)
        if g["hg"] is None and live_window and g["home"] in model["attack"] and g["away"] in model["attack"]:
            p, categories = evaluate(models, g["home"], g["away"], calibration=calibration)
            upcoming.append({
                "best": best_of_match(categories),
                "kickoff": g["kickoff"].isoformat(), "home": g["home"], "away": g["away"],
                "probs": p["probs"], "pick": p["pick"], "score": p["scores"][0]["score"],
            })
        if len(upcoming) == 20:
            break
    teams = sorted({t for m in matches if m["season"] == current_start() for t in (m["home"], m["away"])})
    return {
        "upcoming": upcoming, "teams": teams, "lastResult": matches[-1]["date"].isoformat(),
        "updated": now.isoformat(),
        "espn": {k: v for k, v in markets.espn(league, current_start()).items() if k in ("done", "total", "busy")},
    }


