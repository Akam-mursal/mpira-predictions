"""Models za vipengele vya mechi (kona, kadi, penalti, substitutions) na uchaguzi wa option bora."""
import math

MAX_PICK = 0.80  # option yenye uwezekano mkubwa kuliko huu ina thamani ndogo sana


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
        if start <= m["date"] < as_of and m.get(home_key) is not None and m.get(away_key) is not None
    ]


def fit_extras(matches, as_of, start):
    models = {}
    for name, keys, shrink in (("corners", ("hc", "ac"), 8), ("yellows", ("hy", "ay"), 8),
                               ("reds", ("hr", "ar"), 30), ("pens", ("hp", "ap"), 30),
                               ("scoredPens", ("hps", "aps"), 30)):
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
    for key in ("reds", "pens", "scoredPens"):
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
        "pens": both("hp", "ap"), "scoredPens": both("hps", "aps"), "subs": both("hsub", "asub"),
    }
