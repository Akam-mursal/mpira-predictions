"""Publish the CC0 international football results dataset as static JSON by year."""
import csv
import io
import json
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

REPOSITORY = "martj42/international_results"
BRANCH = "master"
TREE_URL = f"https://api.github.com/repos/{REPOSITORY}/git/trees/{BRANCH}?recursive=1"
RAW_URL = f"https://raw.githubusercontent.com/{REPOSITORY}/{BRANCH}/results.csv"


def _request(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Akam-Stats/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def _score(value):
    try:
        result = int(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return result if result >= 0 else None


def parse_results(content):
    """Return only published international results, partitioned by match year."""
    grouped = defaultdict(list)
    for row in csv.DictReader(io.StringIO(content)):
        try:
            day = date.fromisoformat(row.get("date", "")).isoformat()
        except (TypeError, ValueError):
            continue
        home, away = row.get("home_team", "").strip(), row.get("away_team", "").strip()
        home_score, away_score = _score(row.get("home_score")), _score(row.get("away_score"))
        if not home or not away or home_score is None or away_score is None:
            continue
        neutral_value = row.get("neutral", "").strip().casefold()
        neutral = True if neutral_value == "true" else False if neutral_value == "false" else None
        city, country = row.get("city", "").strip(), row.get("country", "").strip()
        venue = ", ".join(value for value in (city, country) if value) or None
        grouped[day[:4]].append({
            "date": day,
            "time": None,
            "round": row.get("tournament") or None,
            "home": home,
            "away": away,
            "score": [home_score, away_score],
            "status": "finished",
            "venue": venue,
            "neutral": neutral,
        })
    return dict(grouped)


def _write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")


def sync_archive(output_dir, cache_root):
    output_dir, cache_root = Path(output_dir), Path(cache_root)
    tree_cache = cache_root / "tree.json"
    csv_cache = cache_root / "results.csv"
    sha_cache = cache_root / "results.sha"
    try:
        tree = json.loads(_request(TREE_URL).decode("utf-8"))
        if tree.get("truncated"):
            raise ValueError("International results repository tree is truncated")
        _write_json(tree_cache, tree)
    except Exception as error:
        if not tree_cache.is_file():
            raise RuntimeError(f"International results discovery failed and no cached tree exists: {error}") from error
        print(f"International results discovery: using cached tree ({error})", flush=True)
        tree = json.loads(tree_cache.read_text(encoding="utf-8"))

    entry = next((item for item in tree.get("tree", [])
                  if item.get("type") == "blob" and item.get("path") == "results.csv"
                  and isinstance(item.get("sha"), str)), None)
    if not entry:
        raise ValueError("International results repository has no results.csv file")

    cached_sha = sha_cache.read_text(encoding="ascii").strip() if sha_cache.is_file() else ""
    if not csv_cache.is_file() or cached_sha != entry["sha"]:
        try:
            content = _request(RAW_URL).decode("utf-8-sig")
        except Exception as error:
            if not csv_cache.is_file():
                raise RuntimeError(f"International results download failed and no cached data exists: {error}") from error
            print(f"International results download: using cached data ({error})", flush=True)
            content = csv_cache.read_text(encoding="utf-8")
        else:
            cache_root.mkdir(parents=True, exist_ok=True)
            csv_cache.write_text(content, encoding="utf-8")
            sha_cache.write_text(entry["sha"], encoding="ascii")
    else:
        content = csv_cache.read_text(encoding="utf-8")

    grouped = parse_results(content)
    index = []
    for season, matches in grouped.items():
        relative = Path(f"{season}.json")
        _write_json(output_dir / relative, {
            "provider": "International Football Results",
            "license": "CC0-1.0",
            "competition": "International matches",
            "season": season,
            "source": f"https://github.com/{REPOSITORY}/blob/{BRANCH}/results.csv",
            "matches": matches,
        })
        index.append({
            "id": f"international_results/{season}",
            "competition": "International matches",
            "season": season,
            "file": f"history/international_results/{season}.json",
            "matches": len(matches),
            "provider": "International Football Results",
            "license": "CC0-1.0",
            "source": f"https://github.com/{REPOSITORY}",
        })

    index.sort(key=lambda item: item["season"])
    result = {
        "provider": "International Football Results",
        "license": "CC0-1.0",
        "source": f"https://github.com/{REPOSITORY}",
        "updated": datetime.now(timezone.utc).isoformat(),
        "coverage": "Published international results by year; coverage and latest dates vary.",
        "datasets": index,
    }
    print(f"International results: published {len(index)} years", flush=True)
    return result
