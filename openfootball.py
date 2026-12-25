"""Discover and publish OpenFootball's CC0 JSON match archive."""
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path

import github_requests

REPOSITORY = "openfootball/football.json"
BRANCH = "master"
TREE_URL = f"https://api.github.com/repos/{REPOSITORY}/git/trees/{BRANCH}?recursive=1"
RAW_URL = f"https://raw.githubusercontent.com/{REPOSITORY}/{BRANCH}"
SEASON_FILE = re.compile(r"^\d{4}(?:-\d{2})?/[A-Za-z0-9._-]+\.json$")


def _request(url):
    return github_requests.request(url, TREE_URL)


def _score(value):
    if type(value) is int:
        return value if value >= 0 else None
    if not isinstance(value, str) or not value.isascii() or not value.isdigit():
        return None
    return int(value)


def parse_matches(payload):
    """Normalize documented OpenFootball JSON fields without inventing results."""
    if not isinstance(payload, dict) or not isinstance(payload.get("matches"), list):
        raise ValueError("OpenFootball dataset must contain a matches array")
    normalized = []
    for match in payload["matches"]:
        if not isinstance(match, dict):
            continue
        try:
            day = date.fromisoformat(match.get("date", "")).isoformat()
        except (TypeError, ValueError):
            continue
        home, away = match.get("team1"), match.get("team2")
        if not isinstance(home, str) or not home.strip() or not isinstance(away, str) or not away.strip():
            continue
        score_data = match.get("score")
        full_time = score_data.get("ft") if isinstance(score_data, dict) else None
        score = None
        if isinstance(full_time, (list, tuple)) and len(full_time) == 2:
            parsed = [_score(full_time[0]), _score(full_time[1])]
            if all(value is not None for value in parsed):
                score = parsed
        normalized.append({
            "date": day,
            "time": match.get("time") if isinstance(match.get("time"), str) else None,
            "round": match.get("round") if isinstance(match.get("round"), str) else None,
            "home": home.strip(),
            "away": away.strip(),
            "score": score,
            "status": "finished" if score is not None else "scheduled",
        })
    return normalized


def _read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")


def _cached_dataset(cache_root, item):
    relative = Path(item["path"])
    data_path = cache_root / relative
    sha_path = data_path.with_suffix(data_path.suffix + ".sha")
    if data_path.is_file() and sha_path.is_file() and sha_path.read_text(encoding="ascii").strip() == item["sha"]:
        try:
            return _read_json(data_path)
        except (OSError, ValueError):
            return None
    return None


def _load_dataset(item, cache_root):
    cached = _cached_dataset(cache_root, item)
    if cached is not None:
        return item, cached
    try:
        raw = _request(f"{RAW_URL}/{item['path']}")
        payload = json.loads(raw.decode("utf-8"))
    except Exception as error:
        relative = Path(item["path"])
        stale = cache_root / relative
        if stale.is_file():
            try:
                print(f"OpenFootball {item['path']}: using cached data ({error})", flush=True)
                return item, _read_json(stale)
            except (OSError, ValueError):
                pass
        print(f"OpenFootball {item['path']}: unavailable ({error})", flush=True)
        return item, None

    relative = Path(item["path"])
    _write_json(cache_root / relative, payload)
    (cache_root / relative).with_suffix(relative.suffix + ".sha").write_text(item["sha"], encoding="ascii")
    return item, payload


def sync_archive(output_dir, cache_root, seasons=None):
    """Discover available season files and write normalized static JSON by dataset."""
    output_dir, cache_root = Path(output_dir), Path(cache_root)
    tree_cache = cache_root / "tree.json"
    tree_verified = True
    try:
        tree = json.loads(_request(TREE_URL).decode("utf-8"))
        if tree.get("truncated"):
            raise ValueError("OpenFootball repository tree is truncated")
        _write_json(tree_cache, tree)
    except Exception as error:
        tree_verified = False
        if not tree_cache.is_file():
            raise RuntimeError(f"OpenFootball discovery failed and no cached tree exists: {error}") from error
        print(f"OpenFootball discovery: using cached tree ({error})", flush=True)
        tree = _read_json(tree_cache)

    items = [
        {"path": entry["path"], "sha": entry["sha"]}
        for entry in tree.get("tree", [])
        if entry.get("type") == "blob"
        and isinstance(entry.get("path"), str)
        and SEASON_FILE.fullmatch(entry["path"])
        and (seasons is None or entry["path"].split("/")[0] in seasons)
        and isinstance(entry.get("sha"), str)
    ]
    if not items and seasons is None:
        raise ValueError("OpenFootball repository tree contains no season JSON files")

    with ThreadPoolExecutor(max_workers=6) as pool:
        datasets = list(pool.map(lambda item: _load_dataset(item, cache_root), items))

    index = []
    for item, payload in datasets:
        if payload is None:
            continue
        try:
            matches = parse_matches(payload)
        except ValueError as error:
            print(f"OpenFootball {item['path']}: invalid dataset ({error})", flush=True)
            continue
        season, filename = item["path"].split("/", 1)
        if seasons is not None:
            year = int(season[:4])
            month = 7 if "-" in season else 1
            start, end = date(year, month, 1), date(year + 1, month, 1)
            matches = [row for row in matches if start <= date.fromisoformat(row["date"]) < end]
        dataset_id = item["path"][:-5]
        competition = payload.get("name")
        if not isinstance(competition, str) or not competition.strip():
            competition = filename[:-5]
        relative = Path(item["path"])
        _write_json(output_dir / relative, {
            "provider": "OpenFootball",
            "license": "CC0-1.0",
            "competition": competition,
            "season": season,
            "source": f"https://github.com/{REPOSITORY}/blob/{BRANCH}/{item['path']}",
            "matches": matches,
        })
        index.append({
            "id": dataset_id,
            "competition": competition,
            "season": season,
            "file": f"history/openfootball/{item['path']}",
            "matches": len(matches),
            "provider": "OpenFootball",
            "license": "CC0-1.0",
            "source": f"https://github.com/{REPOSITORY}",
            "verified": tree_verified and _cached_dataset(cache_root, item) is not None,
        })

    index.sort(key=lambda entry: (entry["competition"].casefold(), entry["season"]), reverse=False)
    result = {
        "provider": "OpenFootball",
        "license": "CC0-1.0",
        "source": f"https://github.com/{REPOSITORY}",
        "updated": datetime.now(timezone.utc).isoformat(),
        "coverage": "Available published competition and season files; coverage is partial and varies by competition.",
        "datasets": index,
    }
    _write_json(output_dir / "index.json", result)
    print(f"OpenFootball: discovered {len(items)} datasets; published {len(index)}", flush=True)
    return result
