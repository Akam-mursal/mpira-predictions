"""Model na uchambuzi wa mechi za ligi moja (inatumiwa na build.py)."""
import math
from collections import Counter
from datetime import date, datetime, timedelta, timezone

import markets

MAX_GOALS = 10
CALENDAR_YEAR = {"BRA", "BRA2", "ARG", "USA", "COL", "CHI", "PER", "ECU", "CHN", "NOR", "SWE"}
BACKTEST_LIMIT = 250
UPCOMING_LIMIT = 30


def years_before(day, years):
    return day.replace(year=day.year - years)


def season_start(league_id, today):
    month = 1 if league_id in CALENDAR_YEAR else 7
    return date(today.year if today.month >= month else today.year - 1, month, 1)


def result_of(hg, ag):
    return "H" if hg > ag else "A" if ag > hg else "D"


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


def _score(category):
    """Uwezekano, ukitoa kiasi ambacho kipengele kilijisifu kupita kiasi huko nyuma."""
    history = category["history"]
    penalty = max(0, history["said"] - history["actual"]) if history else 0
    return category["pick"]["p"] - penalty


def best_of(categories, ids=None):
    """Option bora kati ya vipengele `ids`; bila ids, vipengele vyote vyenye thamani."""
    if ids is None:
        # red card na penalti karibu kila mara ni "Hapana", kwa hiyo hazina thamani kama chaguo kuu
        ids = [c["id"] for c in categories if c["id"] not in ("reds", "pens")]
    found = [c for c in categories if c["id"] in ids]
    eligible = [c for c in found if c["pick"]["p"] <= markets.MAX_PICK] or found
    if not eligible:
        return None
    best = max(eligible, key=_score)
    return {"id": best["id"], **best["pick"], "hit": best["hit"]}


class League:
    def __init__(self, league_id, matches, upcoming, today=None):
        self.id = league_id
        self.matches = matches
        self.today = today or date.today()
        self.start = season_start(league_id, self.today)
        self.upcoming = upcoming
        self._models = {}
        self._calibration = {}

    def fit(self, as_of):
        """Model ya Poisson: nguvu ya ushambuliaji/ulinzi, mechi za karibu zina uzito zaidi."""
        first = years_before(self.start, 2)
        data = [(m["home"], m["away"], m["hg"], m["ag"], 0.5 ** ((as_of - m["date"]).days / 240))
                for m in self.matches if first <= m["date"] < as_of]
        if len(data) < 50:
            raise ValueError("Data haitoshi kutengeneza model")
        previous = years_before(self.start, 1)
        established = {t for m in self.matches if previous <= m["date"] < self.start for t in (m["home"], m["away"])}
        teams = {t for m in self.matches + self.upcoming for t in (m["home"], m["away"])}
        # Timu mpya kwenye ligi huanzia chini kidogo ya wastani
        priors = ({t: 1.0 if t in established else 0.8 for t in teams},
                  {t: 1.0 if t in established else 1.2 for t in teams})
        return markets.fit_rates(data, 4, priors, 30)

    def models(self, as_of):
        if as_of not in self._models:
            self._models[as_of] = {"goals": self.fit(as_of),
                                   "extras": markets.fit_extras(self.matches, as_of, years_before(self.start, 2))}
        return self._models[as_of]

    def teams(self):
        """Timu za msimu huu; mwanzoni mwa msimu zinajumuishwa za mwaka uliopita."""
        current = [m for m in self.matches if m["date"] >= self.start]
        if len(current) < 40:
            current = [m for m in self.matches if m["date"] >= self.today - timedelta(days=365)]
        return sorted({t for m in current + self.upcoming for t in (m["home"], m["away"])})

    def backtest(self):
        """Prediction za mechi zilizopita, kwa kutumia data ya kabla ya siku husika tu."""
        played = [m for m in self.matches if m["date"] >= self.start]
        if len(played) < 40:
            played = self.matches[-80:]
        rows, tally = [], {}
        for m in played[-BACKTEST_LIMIT:]:
            try:
                p, categories = evaluate(self.models(m["date"]), m["home"], m["away"], m)
            except ValueError:
                continue
            for c in categories:
                if c["hit"] is not None:
                    total = tally.setdefault(c["id"], {"n": 0, "said": 0, "actual": 0})
                    total["n"] += 1
                    total["said"] += c["pick"]["p"]
                    total["actual"] += c["hit"]
            actual = result_of(m["hg"], m["ag"])
            market = None
            if m.get("market"):
                market = "HDA"[m["market"].index(max(m["market"]))] == actual
            rows.append({
                "date": m["date"].isoformat(), "home": m["home"], "away": m["away"],
                "score": f"{m['hg']}-{m['ag']}", "probs": p["probs"], "pick": p["pick"],
                "best": best_of(categories),
                "actual": actual, "hit": p["pick"] == actual, "marketHit": market,
                "exact": p["scores"][0]["score"] == f"{m['hg']}-{m['ag']}",
            })
        rate = lambda values: sum(values) / len(values) if values else None
        self._calibration = {
            k: {**v, "said": v["said"] / v["n"], "actual": v["actual"] / v["n"]} for k, v in tally.items()
        }
        return {
            "rows": rows[::-1],
            "count": len(rows),
            "accuracy": rate([r["hit"] for r in rows]),
            "marketAccuracy": rate([r["marketHit"] for r in rows if r["marketHit"] is not None]),
            "homeBaseline": rate([r["actual"] == "H" for r in rows]),
            "exact": rate([r["exact"] for r in rows]),
            "categories": self._calibration,
        }

    def overview(self):
        """Mechi zijazo na chaguo kwa kila kichujio cha website. Ita baada ya backtest()."""
        models = self.models(self.today + timedelta(days=1))
        team_scorers, league_scorers = self.scorers()
        upcoming = []
        for g in sorted(self.upcoming, key=lambda g: g["kickoff"])[:UPCOMING_LIMIT]:
            p, categories = evaluate(models, g["home"], g["away"], calibration=self._calibration)
            upcoming.append({
                **g, "probs": p["probs"], "pick": p["pick"], "predictedScore": p["scores"][0]["score"],
                "scorers": {"home": team_scorers.get(g["home"]), "away": team_scorers.get(g["away"])},
                "picks": {
                    "all": best_of(categories),
                    "result": best_of(categories, ("result", "double")),
                    "subs": best_of(categories, ("subs",)),
                    "cards": best_of(categories, ("yellows",)) or best_of(categories, ("reds",)),
                },
            })
        last = self.matches[-1]
        return {
            "upcoming": upcoming, "teams": self.teams(),
            "latest": {"date": last["date"].isoformat(), "home": last["home"], "away": last["away"],
                       "score": f"{last['hg']}-{last['ag']}"},
            "updated": datetime.now(timezone.utc).isoformat(),
            "topScorers": league_scorers,
        }

    def team_report(self, before, team):
        games = [m for m in before if team in (m["home"], m["away"])]
        rows = []
        for m in games[::-1][:6]:
            at_home = m["home"] == team
            gf, ga = (m["hg"], m["ag"]) if at_home else (m["ag"], m["hg"])
            rows.append({
                "date": m["date"].isoformat(), "opponent": m["away"] if at_home else m["home"],
                "venue": "H" if at_home else "A", "score": f"{gf}-{ga}",
                "result": "W" if gf > ga else "L" if gf < ga else "D",
            })
        season = [m for m in games if m["date"] >= self.start]
        sums = {"points": 0, "gf": 0, "ga": 0}
        for m in season:
            gf, ga = (m["hg"], m["ag"]) if m["home"] == team else (m["ag"], m["hg"])
            sums["gf"] += gf
            sums["ga"] += ga
            sums["points"] += 3 if gf > ga else 1 if gf == ga else 0

        def average(home_key, away_key):
            values = [m.get(home_key if m["home"] == team else away_key) for m in season]
            values = [v for v in values if v is not None]
            return sum(values) / len(values) if values else None

        return {
            "form": rows, "played": len(season), **sums,
            "shotsOnTarget": average("hst", "ast"), "corners": average("hc", "ac"),
            "yellows": average("hy", "ay"),
        }

    def scorers(self):
        first = years_before(self.start, 1)
        played = [m for m in self.matches if m["date"] >= first]
        per_team, league = {}, []
        league_count = Counter()
        for m in played:
            for team, key in ((m["home"], "hscorers"), (m["away"], "ascorers")):
                names = [name for name in m.get(key, []) if name]
                if not names:
                    continue
                counter = per_team.setdefault(team, Counter())
                for name in names:
                    counter[name] += 1
                    league_count[(name, team)] += 1
        top_team = {}
        for team, counter in per_team.items():
            player, goals = counter.most_common(1)[0]
            top_team[team] = {"player": player, "goals": goals}
        for (player, team), goals in league_count.most_common(20):
            league.append({"player": player, "team": team, "goals": goals})
        return top_team, league

    def report(self, home, away, day, market=None):
        """Uchambuzi kamili; `day` tupu maana yake mechi ijayo au ya kufikirika."""
        as_of = date.fromisoformat(day) if day else self.today + timedelta(days=1)
        before = [m for m in self.matches if m["date"] < as_of]
        match = next((m for m in self.matches
                      if day and m["date"] == as_of and m["home"] == home and m["away"] == away), None)
        prediction, categories = evaluate(self.models(as_of), home, away, match, self._calibration)
        for key in ("goals", "pick"):
            prediction.pop(key)
        return {
            "home": home, "away": away, "actual": f"{match['hg']}-{match['ag']}" if match else None,
            "prediction": prediction, "categories": categories, "best": best_of(categories),
            "market": market,
            "homeTeam": self.team_report(before, home),
            "awayTeam": self.team_report(before, away),
            "h2h": head_to_head(before, home, away),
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
