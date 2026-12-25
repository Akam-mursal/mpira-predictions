"""League catalog and football-data.co.uk historical results."""
import csv
import io
import math
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

CACHE = Path(__file__).parent / "cache" / "v2"
class SourceUnavailable(RuntimeError):
    """The source cannot supply a current, validated league snapshot."""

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
    ("SC1", "Scotland", "Championship", "europe", "sco.2", None),
    ("SC2", "Scotland", "League One", "europe", "sco.3", None),
    ("SC3", "Scotland", "League Two", "europe", "sco.4", None),
    ("AUT", "Austria", "Bundesliga", "europe", "aut.1", None),
    ("DEN", "Denmark", "Superliga", "europe", "den.1", None),
    ("FIN", "Finland", "Veikkausliiga", "europe", None, None),
    ("IRL", "Ireland", "Premier Division", "europe", None, None),
    ("NOR", "Norway", "Eliteserien", "europe", "nor.1", None),
    ("POL", "Poland", "Ekstraklasa", "europe", None, None),
    ("ROU", "Romania", "Liga 1", "europe", None, None),
    ("SWE", "Sweden", "Allsvenskan", "europe", "swe.1", None),
    ("SWZ", "Switzerland", "Super League", "europe", None, None),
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


def espn(league_id, slug):
    raise SourceUnavailable("ESPN automated imports are disabled pending explicit permission")


# ---------- football-data.co.uk ----------

def _parse_date(text):
    for fmt in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            pass


def csv_matches(code):
    if code not in {entry[5] for entry in LEAGUES if entry[5]}:
        raise SourceUnavailable("No Football-Data mapping for this league")
    today = date.today()
    current = today.year if today.month >= 7 else today.year - 1
    matches = {}
    for start in range(current - 2, current + 1):
        season = f"{start % 100:02d}{(start + 1) % 100:02d}"
        cache_file = CACHE / "football-data" / f"{season}-{code}.csv"
        try:
            if cache_file.is_file() and 0 <= time.time() - cache_file.stat().st_mtime < 12 * 3600:
                text = cache_file.read_text(encoding="utf-8")
                downloaded = False
            else:
                text = fetch(f"https://www.football-data.co.uk/mmz4281/{season}/{code}.csv")
                downloaded = True
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            raise SourceUnavailable(f"Football-Data {code} {season} unavailable: {error}") from error
        rows = csv.DictReader(io.StringIO(text))
        if not rows.fieldnames or not {"Div", "Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"}.issubset(rows.fieldnames):
            raise SourceUnavailable(f"Football-Data {code} {season} has an invalid CSV header")
        for row in rows:
            day = _parse_date(row.get("Date") or "")
            home, away = (row.get("HomeTeam") or "").strip(), (row.get("AwayTeam") or "").strip()
            hg, ag = row.get("FTHG") or "", row.get("FTAG") or ""
            if (row.get("Div") != code or not day or day > today or not home or not away or home == away
                    or not hg.isascii() or not hg.isdigit() or not ag.isascii() or not ag.isdigit()):
                continue
            match = {"date": day, "home": home, "away": away, "hg": int(hg), "ag": int(ag), "market": None}
            odds = [number(row.get(key)) for key in ("AvgH", "AvgD", "AvgA")]
            if all(value is not None and math.isfinite(value) and value > 1 for value in odds):
                inverse = [1 / value for value in odds]
                match["market"] = [value / sum(inverse) for value in inverse]
            for column in ("HST", "AST", "HC", "AC", "HY", "AY", "HR", "AR"):
                value = row.get(column) or ""
                if value.isascii() and value.isdigit():
                    match[column.lower()] = int(value)
            key = (day, home, away)
            if key in matches and matches[key] != match:
                raise SourceUnavailable(f"Football-Data {code} contains conflicting results for {day}")
            matches[key] = match
        if downloaded:
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            cache_file.write_text(text, encoding="utf-8")
    if not matches:
        raise SourceUnavailable(f"Football-Data {code} returned no valid results")
    return sorted(matches.values(), key=lambda item: item["date"])


def upcoming_odds():
    raise SourceUnavailable("Football-Data.co.uk automated imports are disabled due to provider terms")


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
    matches = []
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
        if (type(e.get("hg")) is not int or type(e.get("ag")) is not int
                or min(e["hg"], e["ag"]) < 0 or kickoff > now):
            print(f"{league_id} {e['id']}: incomplete or future result excluded", flush=True)
            continue
        day = _day(e)
        match = next((m for m in index.get((home, away), []) if abs((m["date"] - day).days) <= 2), None)
        if match is None:
            match = {"date": day, "home": home, "away": away, "hg": e["hg"], "ag": e["ag"], "market": None}
            played.append(match)
        for key, value in stats.get(e["id"], {}).items():
            match.setdefault(key, value)
    return sorted(matches + played, key=lambda m: m["date"]), upcoming, colors, logos, today_events
