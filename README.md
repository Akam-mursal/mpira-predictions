# Akam Stats

**Website:** https://akam-mursal.github.io/mpira-predictions/

## Kiswahili

Makadirio ya mechi za mpira, ufuatiliaji wa usahihi na uchambuzi wa head to head kwa ligi na vikombe (UEFA/CAF +
makombe ya nchi kadhaa) za Ulaya, Amerika, Asia na Afrika. Lugha mbili (Kiswahili/English) na mwanga/giza.
Takwimu za kona, kadi, penalti na substitutions zinaonyeshwa pale chanzo kinapozitoa tu.

Website inaonyesha pia:
- **Rollover za leo**: makadirio ya model (fair odds ≥ 1.5) yametenganishwa na odds za bookmaker. Chaguo la jumla halisi ya 1.50 hubaki tupu hadi ruhusa ya odds za bookmaker ithibitishwe.
- **Countdown ya mechi** na **alama za live** (score + hali ya mchezo) pale chanzo kinapotoa live feed.
- **Top scorers** wa ligi nzima na top scorer wa kila timu kwenye mechi husika (kutoka match-event data ya bure).
- **Historia ya mechi** kutoka OpenFootball na rekodi za timu za taifa za International Results (CC0); mashindano/misimu hugunduliwa, na upatikanaji hutofautiana.
- Ligi zisizo na data ya hivi karibuni (mfano Tanzania kwa sasa) huonekana na empty state badala ya kufichwa.

GitHub Actions huendesha `build.py` kila baada ya saa 3 na kuchapisha matokeo kwenye GitHub Pages.

## English

Football match probabilities, accuracy tracking and head-to-head analysis for leagues and cups (UEFA/CAF +
selected domestic cups) across Europe, the Americas, Asia and Africa. Swahili/English, light/dark. Corner,
card, penalty and substitution statistics appear only where the data source provides them.

The dashboard also includes:
- **Today rollover**: model fair-odds estimates (≥1.5) are distinguished from bookmaker odds. The exact 1.50 bookmaker accumulator stays empty until display rights are verified.
- **Kickoff countdown** and **live-match labels/scores** when live feed is available.
- **League top scorers** and per-match team top scorers built from free match-event data.
- **Match history** from OpenFootball and International Results national-team records (CC0); competitions and seasons are discovered, and availability varies.
- Flaticon UIcons, country flags with accessible fallbacks, and dashboard indicators backed by periodically refreshed JSON. The match archive has competition/season filters; current predictions, KPIs, and scorers are not published as historical season snapshots.
- Empty-state league entries when no recent free-source data is available (for example Tanzania at the moment).

GitHub Actions runs `build.py` every 3 hours and publishes the result to GitHub Pages.

The **Today** view groups fixtures and finished scores across available competitions for
Africa/Dar_es_Salaam, separately from prediction cards. It includes existing ESPN snapshots and,
when the configured RapidAPI subscription allows the request, API-Football competitions. Data may
be delayed; missing competitions or an empty list do not establish that no matches are being played.
Analysis opens only for matches with an available report; other fixtures are marked unavailable.

### Optional API-Football via RapidAPI

Set the repository Actions secret `RAPIDAPI_KEY` in GitHub Settings → Secrets and variables → Actions.
Do not put the key in source files or browser code. Subscribe to API-Football on RapidAPI and check its
current plan, quotas and data-use terms before enabling it. For local builds, set `RAPIDAPI_KEY` in the
process environment. Rotate any key shared in chat or otherwise exposed.

Each build makes at most one API-Football request for today's fixtures in Africa/Dar_es_Salaam.
For explicitly mapped competitions, only a uniquely matched existing fixture with matching team names
and kickoff can receive an in-progress score and status in the prediction view. Additional fixtures and
finished results may appear in the Today view but are not used to train the model. Because the site is
rebuilt every three hours, scores can be stale and are not a real-time feed. Missing keys,
provider errors, quota exhaustion and unsupported competitions leave existing sources unchanged. The
integration does not guarantee coverage or prediction accuracy, and does not request bookmaker odds.
Provider-reported fixtures and scores may also appear in the separate Today view, including competitions
without prediction models; the existing ESPN source takes precedence when both cover the same league.

### Optional Free API Live Football Data via RapidAPI

This is a separate RapidAPI subscription from API-Football. Rotate any key shared in chat, then set the
new key as the GitHub Actions secret `FREE_FOOTBALL_RAPIDAPI_KEY`; never put it in browser code or source.
The [provider's Basic plan](https://rapidapi.com/Creativesdev/api/free-api-live-football-data/pricing)
currently has a hard limit of 100 requests per month. The build caches match requests for 12 hours and
league metadata for 24 hours (up to 93 scheduled requests in a 31-day month when the cache persists).
Manual tests, lost caches, or other applications using the subscription also consume its quota.

The Today view displays provider-reported fixtures and scores, with the actual snapshot time shown.
Scores are not live updates: they may be at least 12 hours old, and coverage and timezone boundaries can
vary. Existing matched ESPN/API-Football fixtures take precedence; extra matches have no analysis unless
an existing report is available. Missing, denied, or exhausted subscriptions leave other sources in use.

## Structure

| Path | Contents |
|---|---|
| `sources.py` | League list and data download |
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

[OpenFootball's CC0 football.json archive](https://github.com/openfootball/football.json), [International Results](https://github.com/martj42/international_results) (CC0, historical international results from 1872 where published), [football-data.co.uk](https://www.football-data.co.uk) and ESPN's public (unofficial) API. OpenFootball coverage is partial and is not presented as complete worldwide coverage.
Top-scorer extraction comes from ESPN match summaries (`keyEvents`) when those events include scorer names.
Team crests use image URLs supplied by ESPN where available; team abbreviations remain the fallback.

> 18+. Makadirio ya takwimu, si uhakika. / Statistical estimates, not guarantees.
