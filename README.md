# Akam Stats

**Website:** https://akam-mursal.github.io/mpira-predictions/

## Kiswahili

Makadirio ya mechi za mpira, ufuatiliaji wa usahihi na uchambuzi wa head to head. Lugha mbili
(Kiswahili/English) na mwanga/giza. Matokeo ya OpenFootball yaliyothibitishwa ndiyo yanayotumika
kwenye model; ratiba hutoka kwenye API zilizoidhinishwa tu inapowezekana kulinganisha timu kwa uhakika.
Ligi zisizo na data ya kutosha au ya hivi karibuni huonekana tupu badala ya kutoa makadirio.
Takwimu za kona, kadi, penalti, substitutions na wafungaji hazionyeshwi bila data inayozihalalisha.

GitHub Actions huendesha `build.py` kila baada ya saa 3 na kuchapisha matokeo kwenye GitHub Pages.

## English

Football match probabilities, accuracy tracking and head-to-head analysis in Swahili and English.
The model uses verified OpenFootball results for explicitly mapped leagues. Available authorized API
fixtures are included only when their competition and both teams can be matched unambiguously.
Leagues without sufficient results or a result from the last 150 days remain unavailable; data older
than 30 days is flagged as stale. Coverage is partial. Expected goals
shown by the model are estimates from historical scores, not observed shot-based xG.

GitHub Actions runs `build.py` every 3 hours and publishes the result to GitHub Pages.

The Today tab is not displayed. API data is not used as historical model training data; missing or
failed providers do not supply fixtures for analysis.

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

## Structure

| Path | Contents |
|---|---|
| `sources.py` | League list and disabled legacy providers |
| `analysis_sources.py` | Verified OpenFootball results and conservative API fixture matching |
| `markets.py`, `engine.py` | Poisson / Dixon-Coles model, markets and backtest |
| `openfootball.py`, `international_results.py` | Discover and normalize CC0 match archives into static JSON |
| `build.py` | Writes league data and the historical archive index to `dist/data` |
| `web/` | React dashboard (Vite), built into `dist` |

## Run locally / Kuendesha kwenye kompyuta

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

[OpenFootball's CC0 football.json archive](https://github.com/openfootball/football.json) and
[International Results](https://github.com/martj42/international_results) (CC0, historical international
results from 1872 where published) have partial coverage. Only verified OpenFootball results are used for
the current model. ESPN and Football-Data.co.uk automated imports are disabled pending explicit permission:
[ESPN terms](https://disneytermsofuse.com/english/) restrict automated collection and AI use, and
[Football-Data.co.uk](https://www.football-data.co.uk/data.php) restricts automated and AI training use.
Existing local caches and records are not deleted, but these providers' data is not used by the model.

> 18+. Makadirio ya takwimu, si uhakika. / Statistical estimates, not guarantees.
