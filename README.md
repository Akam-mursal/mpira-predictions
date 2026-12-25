# AKAM STATS PRO

Football Intelligence & Analytics · Data. Intelligence. Performance.

**Website:** https://akam-mursal.github.io/mpira-predictions/

## English

Football match probabilities, accuracy tracking, head-to-head analysis and historical results in English or Kiswahili. Dark and light themes are available.
The model uses OpenLigaDB results for the English Premier League, German Bundesliga 1 and 2, German
Cup, Dutch Eredivisie and UEFA Champions, Europa and Conference Leagues when available, otherwise verified OpenFootball results for
explicitly mapped leagues. Football-Data.co.uk is
not automatically downloaded or used for model training because its stated usage conditions restrict
data-training products. Results are restricted to the 2026/27 season (1 July 2026 to 30 June 2027),
or the 2026 and 2027 calendar seasons for calendar-year leagues. The Results view includes published
scores even when there is insufficient data for a prediction; accuracy only counts actual backtests.
Available API fixtures are included only when their competition and both teams can be matched unambiguously.
[open-matchday](https://github.com/oladeeayo/open-matchday) supplies upcoming fixtures for mapped
leagues when its latest build is less than 48 hours old. Where history exists, both teams must match it;
if no verified history is available, fixtures are shown using source team names without predictions.
the browser also hides these fixtures when that snapshot expires.
Its fixtures are limited to the next seven days. Its fixed UTC+1 kickoff convention can differ by up
to one hour; fixtures can change, and the source is updated daily rather than live. OpenLigaDB also
supplies future fixtures for its mapped competitions; the dashboard shows up to 30 upcoming matches
in kickoff order when available.
Leagues without sufficient recent results have no current predictions; published results remain visible
and data older than 30 days is flagged as stale. Coverage is partial; OpenFootball does not currently
cover all the requested leagues or seasons. Expected goals
shown by the model are estimates from historical scores, not observed shot-based xG.

GitHub Actions runs `build.py` every 3 hours and publishes the result to GitHub Pages.
The workflow uses its built-in read-only GitHub token for source discovery to reduce API rate limits.
If OpenFootball discovery cannot be verified, the build fails instead of replacing the live dashboard
with empty data. OpenFootball updates depend on its upstream contributors and are not a live feed.

The Today tab is not displayed. Optional RapidAPI and SportDB data is not used as historical model
training data; missing or failed providers do not supply fixtures for analysis.

### OpenLigaDB

[OpenLigaDB](https://www.openligadb.de/) provides community-maintained data under
[ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Each published normalized results
database is available without restrictions at `data/openligadb/<league-id>.json` under the same
license, with source, modification and license information. Model predictions are separate works.
OpenLigaDB does not grant rights to the external club logos in its API, so they are not imported.
The separate "Penalty scored" market estimates whether a penalty is **scored**, not whether one is
awarded: missed or saved penalties are not in the goal feed. A match is used for this market only
when the provider's goal events and score progression are complete and consistent; this does not
independently verify their accuracy. Penalty-attempt and red-card forecasts remain unavailable unless
sufficient event data is supplied; missing events are never treated as zero.

The server-side build caches each league centrally and checks the latest and next matchdays at most
every 12 hours using `getlastchangedate`; a changed or newly tracked matchday triggers a full refresh.
For fixtures, the build also checks matchdays represented in the next 30 available fixtures and
refreshes the snapshot if their change timestamps differ; fixtures expire 48 hours after the last
successful check. Changes to other matchdays may not be detected immediately. The feed does not
provide a separate postponement status, so fixture dates and times may
change and should be checked with the competition. Requests use jitter and backoff; if the API is
unavailable, the build uses a snapshot last checked within 48 hours or falls back to OpenFootball.
Community data may be incomplete or incorrect and is not live.

Selected team crests come from individually reviewed public-domain or CC0 files on
[Wikimedia Commons](https://commons.wikimedia.org/); the direct image URLs identify each file.
Club trademarks remain the property of their owners. Unverified crests use the team abbreviation.
The separate football-data.org view uses provider-supplied crest URLs only from its crest host,
subject to the account holder's publishing rights.

### Optional football-data.org

The `Update football-data.org snapshot` workflow runs every six hours and can also be started
manually from Actions on `main`. Set `FOOTBALL_DATA_API_KEY` as a repository Actions secret; never
commit the token or put it in browser code. Confirm the account's plan, current quota, attribution
and public redistribution and crest rights with the provider before enabling it.

The updater requests scheduled fixtures, completed results, standings and the first 50 scorer
entries for Premier League, La Liga, Bundesliga, Serie A and Ligue 1. Its public normalized snapshot
is committed to `data/football_data.json`, copied to the Pages data directory during deployment,
and shown in the **Leagues / Ligi** tab. Team scorer labels refer only to the returned scorer list,
not necessarily the complete squad. Snapshot timestamps show the start of the synchronization;
the site warns when data is more than 12 hours old. This is not a live feed.

Requests, including retries, are spaced by at least 6.5 seconds per workflow run. HTTP 429 responses
respect `Retry-After` when supplied (or wait 65 seconds), with bounded retries; other applications using
the same token can still cause rate limits. A failed required request, invalid response or missing
token aborts the update without replacing the prior snapshot. Denied standings or scorer endpoints
are marked unavailable, not zero. After a successful commit, the updater explicitly triggers the
Pages workflow because commits made with `GITHUB_TOKEN` do not trigger ordinary push workflows.
Actions must allow the workflow to write repository contents and dispatch workflows.

Fresh football-data.org fixtures are added to the existing Upcoming view only when the competition
and teams can be matched safely to existing history, or without predictions if history is unavailable.
Other providers remain available; the new results do not replace historical model data or backtests.
Fixtures expire for prediction use after 12 hours. A failed deployment leaves the last published
Pages version in place.

### Optional API-Football via RapidAPI

Set the repository Actions secret `RAPIDAPI_KEY` in GitHub Settings → Secrets and variables → Actions.
Do not put the key in source files or browser code. Subscribe to API-Football on RapidAPI and check its
current plan, quotas and data-use terms before enabling it. For local builds, set `RAPIDAPI_KEY` in the
process environment. Rotate any key shared in chat or otherwise exposed.

Each build makes at most one API-Football request for today's fixtures in Africa/Dar_es_Salaam.
Only scheduled fixtures in mapped competitions with uniquely matched OpenFootball teams can be used.
The site rebuilds every three hours, so fixtures can be delayed; this is not a real-time feed.

### Optional Free API Live Football Data via RapidAPI

This is a separate RapidAPI subscription from API-Football. Rotate any key shared in chat, then set the
new key as the GitHub Actions secret `FREE_FOOTBALL_RAPIDAPI_KEY`; never put it in browser code or source.
The [provider's Basic plan](https://rapidapi.com/Creativesdev/api/free-api-live-football-data/pricing)
currently has a hard limit of 100 requests per month. The build caches match requests for 12 hours and
league metadata for 24 hours (up to 93 scheduled requests in a 31-day month when the cache persists).
Manual tests, lost caches, or other applications using the subscription also consume its quota.

Only scheduled fixtures in the explicitly mapped English, Spanish, Italian and German top divisions
are used for analysis, and only if the most recent successful snapshot is at most three hours old.
As the cache refreshes every 12 hours, fixtures may be unavailable between refreshes.

### Optional SportDB fixture cross-check

SportDB's free plan does not permit publishing raw fixtures or results as a dataset. If configured,
the build makes one private Premier League request and uses unambiguous team matches to exclude
open-matchday fixtures with conflicting status or kickoff time. It does not publish SportDB's response,
scores, fixtures, IDs, or logos. Failed, stale or incomplete responses are ignored; existing sources
continue to operate. This check covers only the Premier League and is not live monitoring.

Rotate any key exposed in chat, then set the new key as the GitHub Actions secret `SPORTDB_API_KEY`.
Never put it in browser code or source. Scheduled builds make at most eight requests per day;
manual builds and other applications count against the provider's quota.

### StatsBomb Open Data

StatsBomb permits non-commercial research and credited public analysis, but not redistribution of
its raw data. Its open historical coverage is partial: e.g. its English Premier League sample is
2015/16. It is not used as current results or published as a raw dataset in this site.

## Structure

| Path | Contents |
|---|---|
| `sources.py` | League list and legacy Football-Data.co.uk CSV parser (not used by the build) |
| `analysis_sources.py` | Verified OpenFootball results and conservative API fixture matching |
| `open_matchday.py` | Commit-pinned, freshness-checked open-matchday fixtures |
| `openligadb.py` | Centrally cached and validated OpenLigaDB season results |
| `scripts/update_data.py`, `football_data.py` | Scheduled football-data.org snapshot and fresh fixture adapter |
| `markets.py`, `engine.py` | Poisson / Dixon-Coles model, markets and backtest |
| `openfootball.py`, `international_results.py` | Discover and normalize CC0 match archives; the build publishes only selected OpenFootball seasons |
| `build.py` | Writes league data and the historical archive index to `dist/data` |
| `web/` | React dashboard (Vite), built into `dist`; upcoming matches, accuracy, team analysis and the published-results history archive |

The static GitHub Pages deployment has no private backend, user accounts or administrator console. Optional provider credentials are only read by the scheduled server-side GitHub Actions build and must remain repository Actions secrets. The public site only receives provider data intentionally published in the generated `dist/data` files.

## Run locally

```
cd web
npm ci
npm run build
cd ..
python build.py            # or a few leagues: python build.py E0 SP1
python -m http.server 8766 --directory dist
```

The dashboard reads `data/` by default. Set `window.AKAM_CONFIG` in `web/index.html` to point `dataUrl`
at another JSON source, or to pass a `payload` object directly (see `web/src/types.js`).

## Data

[OpenFootball's CC0 football.json archive](https://github.com/openfootball/football.json) has partial
coverage. Football-Data.co.uk is not automatically used by the build. Its
[usage conditions](https://www.football-data.co.uk/data.php) state restrictions for data-training products.
Direct ESPN imports remain disabled; open-matchday aggregates several upstream sources, including ESPN.
Its fixture kickoff times and status should be independently checked with the competition.

> 18+. Statistical estimates, not guarantees.
