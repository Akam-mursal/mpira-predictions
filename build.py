"""Tengeneza website tuli kwenye dist/. Endesha: python build.py"""
import functools
import json
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path

import engine
import markets

HERE = Path(__file__).parent
DIST = HERE / "dist"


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
    path.write_text(json.dumps(rounded(data), separators=(",", ":")), encoding="utf-8")


def wait_for_espn(league):
    """Penalti na substitutions hupakuliwa nyuma; subiri zikamilike kabla ya kutengeneza model."""
    while markets.espn(league, engine.current_start())["busy"]:
        time.sleep(2)


def report(league, home, away, day):
    data = engine.match_report(league, home, away, day)
    for key in ("goals", "pick"):
        data["prediction"].pop(key)
    return data


def build_league(league):
    wait_for_espn(league)
    overview = engine.overview(league)
    backtest = engine.backtest(league)
    overview.pop("espn")
    teams = overview["teams"]
    write(DIST / "data" / f"{league}.json", {**overview, "backtest": backtest})

    # faili moja kwa kila timu ya nyumbani: mechi zote inazoweza kucheza + zilizochezwa msimu huu
    for index, home in enumerate(teams):
        reports = {f"{away}|": report(league, home, away, "") for away in teams if away != home}
        for row in backtest["rows"]:
            if row["home"] == home:
                reports[f"{row['away']}|{row['date']}"] = report(league, home, row["away"], row["date"])
        write(DIST / "data" / league / f"{index}.json", reports)
    print(f"{league}: mechi zijazo {len(overview['upcoming'])}, zilizopita {backtest['count']}", flush=True)


def main():
    engine.all_matches = functools.lru_cache(engine.all_matches)
    shutil.rmtree(DIST, ignore_errors=True)
    shutil.copytree(HERE / "site", DIST)
    for league in engine.LEAGUES:
        build_league(league)
    write(DIST / "data" / "index.json", {
        "updated": datetime.now(timezone.utc).isoformat(),
        "leagues": {code: name for code, (name, _) in engine.LEAGUES.items()},
    })


if __name__ == "__main__":
    main()
