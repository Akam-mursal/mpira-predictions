# ⚽ MpiraStats

**Website:** https://akam-mursal.github.io/mpira-predictions/

## Kiswahili

Uchambuzi na prediction za mechi za mpira kwa ligi 8 za Ulaya: 1X2, magoli, kona, kadi, penalti,
substitutions, fomu, head to head na usahihi wa mechi zilizopita. Lugha mbili (Kiswahili/English) na mwanga/giza.

GitHub Actions huendesha `build.py` kila baada ya saa 3 na kuchapisha matokeo kwenye GitHub Pages.

## English

Football match analysis and predictions for 8 European leagues: 1X2, goals, corners, cards, penalties,
substitutions, form, head to head and a backtest of past predictions. Swahili/English, light/dark.

GitHub Actions runs `build.py` every 3 hours and publishes the result to GitHub Pages.

## Run locally / Kuendesha kwenye kompyuta

```
python build.py
python -m http.server 8766 --directory dist
```

## Data

[football-data.co.uk](https://www.football-data.co.uk), [fixturedownload.com](https://fixturedownload.com)
and ESPN's public (unofficial) API.

> 18+. Makadirio ya takwimu, si uhakika. / Statistical estimates, not guarantees.
