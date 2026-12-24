# Akam Stats

**Website:** https://akam-mursal.github.io/mpira-predictions/

## Kiswahili

Makadirio ya mechi za mpira, ufuatiliaji wa usahihi na uchambuzi wa head to head kwa ligi za Ulaya, Amerika,
Asia na Afrika. Lugha mbili (Kiswahili/English) na mwanga/giza. Takwimu za kona, kadi, penalti na
substitutions zinaonyeshwa pale chanzo kinapozitoa tu.

GitHub Actions huendesha `build.py` kila baada ya saa 3 na kuchapisha matokeo kwenye GitHub Pages.

## English

Football match probabilities, accuracy tracking and head-to-head analysis for leagues across Europe, the Americas,
Asia and Africa. Swahili/English, light/dark. Corner, card, penalty and substitution statistics appear only
where the data source provides them.

GitHub Actions runs `build.py` every 3 hours and publishes the result to GitHub Pages.

## Structure

| Path | Contents |
|---|---|
| `sources.py` | League list and data download |
| `markets.py`, `engine.py` | Poisson / Dixon-Coles model, markets and backtest |
| `build.py` | Writes the JSON files to `dist/data` |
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

[football-data.co.uk](https://www.football-data.co.uk) and ESPN's public (unofficial) API.

> 18+. Makadirio ya takwimu, si uhakika. / Statistical estimates, not guarantees.
