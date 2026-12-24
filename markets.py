"""Vipengele vya mechi (kona, kadi, penalti, substitutions) na uchaguzi wa option bora."""
import json
import math
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime
from pathlib import Path

CACHE_DIR = Path(__file__).parent / "cache"
MAX_PICK = 0.80  # option yenye uwezekano mkubwa kuliko huu ina thamani ndogo sana

ESPN_LEAGUES = {
    "E0": "eng.1", "E1": "eng.2", "SP1": "esp.1", "I1": "ita.1",
    "D1": "ger.1", "F1": "fra.1", "N1": "ned.1", "P1": "por.1",
}

# Majina ya ESPN -> majina ya football-data.co.uk
ESPN_ALIASES = {
    "AFC Bournemouth": "Bournemouth", "Brighton & Hove Albion": "Brighton", "Coventry City": "Coventry",
    "Hull City": "Hull", "Ipswich Town": "Ipswich", "Leeds United": "Leeds", "Manchester City": "Man City",
    "Manchester United": "Man United", "Newcastle United": "Newcastle", "Nottingham Forest": "Nott'm Forest",
    "Tottenham Hotspur": "Tottenham",
    "Alavés": "Alaves", "Athletic Club": "Ath Bilbao", "Atlético Madrid": "Ath Madrid", "Celta Vigo": "Celta",
    "Deportivo": "La Coruna", "Espanyol": "Espanol", "Málaga": "Malaga", "Racing Santander": "Santander",
    "Rayo Vallecano": "Vallecano", "Real Betis": "Betis", "Real Sociedad": "Sociedad",
    "AC Milan": "Milan", "AS Roma": "Roma", "Internazionale": "Inter",
    "1. FC Union Berlin": "Union Berlin", "Bayer Leverkusen": "Leverkusen", "Borussia Dortmund": "Dortmund",
    "Borussia Mönchengladbach": "M'gladbach", "Eintracht Frankfurt": "Ein Frankfurt", "FC Augsburg": "Augsburg",
    "FC Cologne": "FC Koln", "Hamburg SV": "Hamburg", "SC Freiburg": "Freiburg", "SC Paderborn 07": "Paderborn",
    "SV Elversberg": "Elversberg", "TSG Hoffenheim": "Hoffenheim", "VfB Stuttgart": "Stuttgart",
    "AJ Auxerre": "Auxerre", "AS Monaco": "Monaco", "Le Havre AC": "Le Havre", "Paris Saint-Germain": "Paris SG",
    "Stade Rennais": "Rennes",
    "ADO Den Haag": "Den Haag", "Ajax Amsterdam": "Ajax", "FC Groningen": "Groningen", "FC Twente": "Twente",
    "FC Utrecht": "Utrecht", "Feyenoord Rotterdam": "Feyenoord", "Fortuna Sittard": "For Sittard",
    "NEC Nijmegen": "Nijmegen", "PEC Zwolle": "Zwolle", "SC Cambuur": "Cambuur",
    "Académico de Viseu": "Academico Viseu", "Braga": "Sp Braga", "C.D. Nacional": "Nacional",
    "FC Famalicao": "Famalicao", "FC Porto": "Porto", "Sporting CP": "Sp Lisbon",
    "Vitória de Guimaraes": "Guimaraes",
    "Blackburn Rovers": "Blackburn", "Birmingham City": "Birmingham", "Bolton Wanderers": "Bolton",
    "Cardiff City": "Cardiff", "Charlton Athletic": "Charlton", "Derby County": "Derby",
    "Lincoln City": "Lincoln", "Norwich City": "Norwich", "Preston North End": "Preston",
    "Queens Park Rangers": "QPR", "Stoke City": "Stoke", "Swansea City": "Swansea",
    "West Bromwich Albion": "West Brom", "West Ham United": "West Ham", "Wolverhampton Wanderers": "Wolves",
}

_espn = {}  # league -> {"data": {...}, "done": int, "total": int, "checked": float, "busy": bool}
_espn_lock = threading.Lock()


def _get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def _summary(base, event):
    info = _get(f"{base}/summary?event={event['id']}")
    sides = {c["homeAway"]: c["team"]["displayName"] for c in event["competitions"][0]["competitors"]}
    pens, subs = {}, {}
    for team in info.get("boxscore", {}).get("teams", []):
        stats = {s["name"]: s["displayValue"] for s in team.get("statistics", [])}
        if "penaltyKickShots" in stats:
            pens[team["team"]["displayName"]] = int(float(stats["penaltyKickShots"]))
    for roster in info.get("rosters", []):
        players = roster.get("roster", [])
        if players:
            subs[roster["team"]["displayName"]] = sum(1 for p in players if p.get("subbedIn"))
    home, away = sides["home"], sides["away"]
    return {
        "date": event["date"][:10],
        "home": ESPN_ALIASES.get(home, home), "away": ESPN_ALIASES.get(away, away),
        "pen": [pens[home], pens[away]] if home in pens and away in pens else None,
        "sub": [subs[home], subs[away]] if subs.get(home) and subs.get(away) else None,
    }


def _sync(league, season_start):
    state = _espn[league]
    path = CACHE_DIR / f"espn_{league}.json"
    base = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{ESPN_LEAGUES[league]}"
    try:
        today = date.today()
        events = []
        # msimu uliopita na huu; ESPN inakubali mwezi mmoja mmoja
        year, month = season_start - 1, 8
        while (year, month) <= (today.year, today.month):
            listing = _get(f"{base}/scoreboard?dates={year}{month:02d}&limit=500")
            events += [e for e in listing.get("events", []) if e["status"]["type"].get("completed")]
            year, month = (year + 1, 1) if month == 12 else (year, month + 1)
        missing = [e for e in events if e["id"] not in state["data"]]
        missing.sort(key=lambda e: e["date"], reverse=True)
        state["total"] = len(events)
        state["done"] = len(events) - len(missing)
        CACHE_DIR.mkdir(exist_ok=True)
        with ThreadPoolExecutor(max_workers=10) as pool:
            jobs = {pool.submit(_summary, base, e): e["id"] for e in missing}
            for job in as_completed(jobs):
                try:
                    state["data"][jobs[job]] = job.result()
                    state["done"] += 1
                except Exception as error:
                    print("ESPN:", error)
                if state["done"] % 50 == 0:
                    path.write_text(json.dumps(dict(state["data"])))
        path.write_text(json.dumps(state["data"]))
        state["ready"] = dict(state["data"])
    except Exception as error:
        print("ESPN haipatikani:", league, error)
    finally:
        state["checked"] = time.time()
        state["busy"] = False


def espn(league, season_start):
    """Rudisha kilichopakuliwa hadi sasa; upakuaji unaendelea nyuma."""
    with _espn_lock:
        state = _espn.get(league)
        if state is None:
            path = CACHE_DIR / f"espn_{league}.json"
            data = json.loads(path.read_text()) if path.exists() else {}
            state = _espn[league] = {"data": data, "ready": dict(data), "done": 0, "total": 0,
                                     "checked": 0, "busy": False}
        if not state["busy"] and time.time() - state["checked"] > 600:
            state["busy"] = True
            threading.Thread(target=_sync, args=(league, season_start), daemon=True).start()
    return state


def attach_espn(matches, league, season_start):
    """Ongeza penalti na substitutions kwenye mechi husika."""
    state = espn(league, season_start)
    found = {}
    for info in state["ready"].values():
        found.setdefault((info["home"], info["away"]), []).append(info)
    for m in matches:
        for info in found.get((m["home"], m["away"]), []):
            if abs((date.fromisoformat(info["date"]) - m["date"]).days) <= 2:
                for key, names in (("pen", ("hp", "ap")), ("sub", ("hsub", "asub"))):
                    if info[key]:
                        m[names[0]], m[names[1]] = info[key]
    return {"done": state["done"], "total": state["total"], "loading": state["busy"]}


def fixtures(league):
    """Ratiba ya mwezi uliopita hadi miwili ijayo (mbadala wa fixturedownload.com)."""
    base = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{ESPN_LEAGUES[league]}"
    today = date.today()
    games = []
    for offset in (-1, 0, 1, 2):
        year, month = divmod(today.year * 12 + today.month - 1 + offset, 12)
        for event in _get(f"{base}/scoreboard?dates={year}{month + 1:02d}&limit=500").get("events", []):
            sides = {c["homeAway"]: c for c in event["competitions"][0]["competitors"]}
            names = {side: c["team"]["displayName"] for side, c in sides.items()}
            status = event["status"]["type"]
            if status.get("name") in ("STATUS_POSTPONED", "STATUS_CANCELED"):
                continue
            done = status.get("completed")
            games.append({
                "kickoff": datetime.fromisoformat(event["date"].replace("Z", "+00:00")),
                "home": ESPN_ALIASES.get(names["home"], names["home"]),
                "away": ESPN_ALIASES.get(names["away"], names["away"]),
                "hg": int(sides["home"]["score"]) if done else None,
                "ag": int(sides["away"]["score"]) if done else None,
            })
    return games


def fit_rates(data, shrink, priors=None, iterations=25):
    """Model ya kuzidisha: wastani(nyumbani/ugenini) x uwezo wa timu x udhaifu wa mpinzani.

    data: orodha ya (home, away, home_value, away_value, weight)
    """
    teams = {t for d in data for t in d[:2]}
    prior_att, prior_def = priors or ({}, {})
    teams |= set(prior_att)
    attack = {t: prior_att.get(t, 1.0) for t in teams}
    defence = {t: prior_def.get(t, 1.0) for t in teams}
    total_weight = sum(d[4] for d in data)
    base_home = sum(d[2] * d[4] for d in data) / total_weight
    base_away = sum(d[3] * d[4] for d in data) / total_weight
    k = shrink * (base_home + base_away) / 2  # sawa na mechi `shrink` za wastani
    for _ in range(iterations):
        value = {t: k * prior_att.get(t, 1.0) for t in teams}
        expected = {t: k for t in teams}
        for h, a, hv, av, w in data:
            value[h] += w * hv
            value[a] += w * av
            expected[h] += w * base_home * defence[a]
            expected[a] += w * base_away * defence[h]
        attack = {t: value[t] / expected[t] for t in teams}
        value = {t: k * prior_def.get(t, 1.0) for t in teams}
        expected = {t: k for t in teams}
        for h, a, hv, av, w in data:
            value[h] += w * av
            value[a] += w * hv
            expected[h] += w * base_away * attack[a]
            expected[a] += w * base_home * attack[h]
        defence = {t: value[t] / expected[t] for t in teams}
    return {"attack": attack, "defence": defence, "home": base_home, "away": base_away}


def rates(model, home, away):
    att, dfn = model["attack"], model["defence"]
    return (model["home"] * att.get(home, 1.0) * dfn.get(away, 1.0),
            model["away"] * att.get(away, 1.0) * dfn.get(home, 1.0))


def rows_for(matches, as_of, start, home_key, away_key):
    return [
        (m["home"], m["away"], m[home_key], m[away_key], 0.5 ** ((as_of - m["date"]).days / 365))
        for m in matches
        if m["date"] < as_of and m["season"] >= start
        and m.get(home_key) is not None and m.get(away_key) is not None
    ]


def fit_extras(matches, as_of, start):
    models = {}
    for name, keys, shrink in (("corners", ("hc", "ac"), 8), ("yellows", ("hy", "ay"), 8),
                               ("reds", ("hr", "ar"), 30), ("pens", ("hp", "ap"), 30)):
        data = rows_for(matches, as_of, start, *keys)
        if len(data) < 50 or not sum(d[2] + d[3] for d in data):
            continue
        model = fit_rates(data, shrink)
        # tofauti halisi ya jumla ikilinganishwa na Poisson (kona/kadi hutawanyika zaidi)
        spread = weight = 0
        for h, a, hv, av, w in data:
            expected = sum(rates(model, h, a))
            spread += w * (hv + av - expected) ** 2 / expected
            weight += w
        model["spread"] = spread / weight
        models[name] = model

    data = rows_for(matches, as_of, start, "hsub", "asub")
    if len(data) >= 50:
        league, teams = [0.0] * 13, {}
        for h, a, hv, av, w in data:
            for team, used in ((h, hv), (a, av)):
                league[min(used, 12)] += w
                teams.setdefault(team, [0.0] * 13)[min(used, 12)] += w
        total = sum(league)
        models["subs"] = {"league": [v / total for v in league], "teams": teams}
    return models


def count_distribution(mean, spread, size=40):
    if spread <= 1.02:
        probs = [math.exp(-mean)]
        for k in range(1, size):
            probs.append(probs[-1] * mean / k)
    else:  # negative binomial
        r = mean / (spread - 1)
        p = r / (r + mean)
        probs = [p ** r]
        for k in range(1, size):
            probs.append(probs[-1] * (k - 1 + r) / k * (1 - p))
    total = sum(probs)
    return [v / total for v in probs]


def subs_distribution(model, home, away):
    def team(name):
        counts = model["teams"].get(name, [0.0] * 13)
        mixed = [c + 6 * base for c, base in zip(counts, model["league"])]
        total = sum(mixed)
        return [v / total for v in mixed]

    first, second = team(home), team(away)
    combined = [0.0] * 25
    for i, p in enumerate(first):
        for j, q in enumerate(second):
            combined[i + j] += p * q
    return combined


def over_under(dist, lines, key):
    options = []
    for line in lines:
        over = sum(p for k, p in enumerate(dist) if k > line)
        options.append((f"o{line}", over, lambda a, line=line: None if a[key] is None else a[key] > line))
        options.append((f"u{line}", 1 - over, lambda a, line=line: None if a[key] is None else a[key] < line))
    return options


def yes_no(p, key):
    test = lambda a, wanted: None if a[key] is None else bool(a[key]) == wanted
    return [("yes", p, lambda a: test(a, True)), ("no", 1 - p, lambda a: test(a, False))]


def categories(prediction, models, home, away):
    """Kwa kila kipengele: (id, wastani unaotarajiwa, options, capped). Maneno yanatafsiriwa na website."""
    one, draw, two = prediction["probs"]
    result = lambda wanted: lambda a: a["result"] in wanted
    out = [
        ("result", [], [("1", one, result("H")), ("X", draw, result("D")), ("2", two, result("A"))], False),
        ("double", [], [
            ("1X", one + draw, result("HD")), ("X2", draw + two, result("DA")), ("12", one + two, result("HA")),
        ], True),
        ("goals", [sum(prediction["xg"])], over_under(prediction["goals"], (1.5, 2.5, 3.5), "goals"), True),
        ("btts", [], yes_no(prediction["btts"], "btts"), False),
    ]
    for key, lines in (("corners", (7.5, 8.5, 9.5, 10.5, 11.5)), ("yellows", (2.5, 3.5, 4.5, 5.5))):
        if key in models:
            h, a = rates(models[key], home, away)
            dist = count_distribution(h + a, models[key]["spread"])
            out.append((key, [h + a, h, a], over_under(dist, lines, key), True))
    for key in ("reds", "pens"):
        if key in models:
            p = 1 - math.exp(-sum(rates(models[key], home, away)))
            out.append((key, [], yes_no(p, key), False))
    if "subs" in models:
        dist = subs_distribution(models["subs"], home, away)
        mean = sum(k * p for k, p in enumerate(dist))
        out.append(("subs", [mean], over_under(dist, (7.5, 8.5, 9.5), "subs"), True))
    return out


def best_option(options, capped):
    allowed = [o for o in options if o[1] <= MAX_PICK] if capped else options
    return max(allowed or options, key=lambda o: o[1])


def actual_values(m):
    both = lambda x, y: None if m.get(x) is None or m.get(y) is None else m[x] + m[y]
    return {
        "result": "H" if m["hg"] > m["ag"] else "A" if m["ag"] > m["hg"] else "D",
        "goals": m["hg"] + m["ag"], "btts": m["hg"] > 0 and m["ag"] > 0,
        "corners": both("hc", "ac"), "yellows": both("hy", "ay"), "reds": both("hr", "ar"),
        "pens": both("hp", "ap"), "subs": both("hsub", "asub"),
    }
