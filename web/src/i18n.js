import { createContext, useContext } from 'react';

const TEXT = {
  en: {
    upcoming: 'Upcoming', accuracy: 'Accuracy', analyse: 'Analyse', history: 'History', loading: 'Loading…',
    error: 'Could not load data.', retry: 'Retry',
    updated: 'Updated', latestResult: 'Latest result', source: 'Source', noMeta: 'No data loaded yet',
    sourceNote: 'OpenFootball', sourceUnavailable: 'Free sources have not published recent data for this league yet.',
    staleAnalysis: 'Caution: the model results are over 30 days old; analysis may be outdated.',
    analysisUnavailable: 'Predictions are unavailable because there are not enough recent results.',
    disclaimer: 'Statistical estimates only, not guaranteed outcomes.',
    age: '18+', risk: 'Please gamble responsibly; you can lose money.', attribution: 'Data',
    league: 'League', chooseLeague: 'Choose a league', searchLeague: 'Search league or country…',
    europe: 'Europe', americas: 'Americas', asia: 'Asia & Oceania', africa: 'Africa',
    search: 'Search team or code…', clear: 'Clear',
    all: 'All', resultFilter: '1X2 / Double Chance', subsFilter: 'Substitutions', cardsFilter: 'Cards',
    modelFairFilter: 'Model fair ≥1.5',
    insights: 'Insights',
    modelFairShort: 'Model fair',
    rolloverTarget: 'Combined odds target: 1.50',
    realOddsUnavailable: 'No approved source for actual bookmaker odds is available.',
    rolloverOddsDisclosure: 'The exact 1.50 accumulator stays empty until an approved bookmaker-odds source and display rights are confirmed. Model fair odds are not bookmaker odds.',
    modelFairOdds: 'Model fair odds',
    notGuaranteed: 'No result is guaranteed.',
    historyCoverage: 'OpenFootball results and fixtures plus published international results; coverage varies by competition and year.',
    archiveUpdated: 'Archive synced',
    competitionSeason: 'Competition · season',
    archiveUnavailable: 'History archive unavailable',
    historySearch: 'Search competition or team…',
    fromDate: 'From',
    toDate: 'To',
    historyLoadError: 'Could not load historical data.',
    historyRetryHint: 'Try again later; the archive depends on provider-published data.',
    historyEmpty: 'No matching matches',
    historyEmptyHint: 'Change the competition, team, or date range.',
    versus: 'vs',
    scheduled: 'Fixture',
    neutralVenue: 'Neutral venue',
    matches: 'Matches', avgConfidence: 'Avg confidence', strong: 'Picks ≥70%', modelAccuracy: '1X2 accuracy',
    emptyMatches: 'No upcoming matches right now', emptyMatchesHint: 'Fixtures appear here once announced. Try another league.',
    emptySearch: 'No matching matches', emptySearchHint: 'Change the search or filter.',
    noMarket: 'No data for this market', predicted: 'Predicted', draw: 'Draw',
    hitRate: 'Best pick', bookies: 'Bookmakers', alwaysHome: 'Always home', exact: 'Exact score',
    marketsView: 'Markets', records: 'Records', results: 'Results', said: 'predicted', happened: 'happened',
    fixture: 'Fixture', pick: 'Pick', chance: 'Chance', outcome: 'Result',
    hit: 'Hit', miss: 'Miss', pending: 'Pending',
    emptyRecords: 'No accuracy records yet', emptyRecordsHint: 'Records appear once matches in this league have been played.',
    homeTeam: 'Home team', awayTeam: 'Away team', select: 'Select team', swap: 'Swap sides',
    fullAnalysis: 'Full analysis', emptyAnalyse: 'No teams to compare',
    emptyAnalyseHint: 'Analysis requires enough recent season results.', pickTwo: 'Pick two different teams',
    winProb: 'Win probability', xg: 'Model-estimated goals', points: 'Points this season',
    goalsFor: 'Goals scored', goalsAgainst: 'Goals conceded', sot: 'Shots on target / game',
    cornersAvg: 'Corners / game', yellowsAvg: 'Yellow cards / game', h2hWins: 'H2H wins',
    previous: 'Previous', next: 'Next', close: 'Close',
    liveNow: 'Live', startsIn: 'Starts in', ended: 'Finished', win: 'Win', loss: 'Loss',
    topScorer: 'Top scorer', leagueTopScorers: 'League top scorers',
    summary: 'Summary', markets: 'Markets', form: 'Form', h2h: 'H2H', best: 'Best pick for this match',
    breakdown: 'Result probabilities', rationale: 'Why this pick',
    over25: 'Over 2.5 goals', btts: 'Both teams to score', scores: 'Most likely scores',
    vsBookies: 'Bookmakers comparison', actual: 'Actual result', was: 'Actual', expected: 'expected',
    fair: 'fair odds', season: 'hit rate', fairNote: 'Tap a market to see every option. Fair odds = 1 ÷ probability.',
    played: 'played', pts: 'points', goals: 'goals', noH2h: 'No recent meetings in this league.',
    homeShort: 'H', awayShort: 'A', W: 'W', D: 'D', L: 'L', yes: 'Yes', no: 'No', over: 'Over', under: 'Under',
    result: 'Match result (1X2)', double: 'Double chance', totalGoals: 'Total goals', corners: 'Corners',
    yellows: 'Yellow cards', reds: 'Red card', pens: 'Penalty', scoredPens: 'Penalty scored', subs: 'Substitutions',
    eventDataUnavailable: 'Unavailable: not enough verified event data.',
    penaltyScoredNote: 'Penalty scored excludes penalties that were missed or saved.',
    rationaleText: (h, a, xh, xa, pick, p) => `The model expects ${xh} goals for ${h} and ${xa} for ${a}. “${pick}” comes out at ${p}.`,
    rationaleHistory: (said, actual, n) => `Over ${n} past matches this market predicted ${said} and landed ${actual}.`,
    theme: 'Toggle light / dark',
  },
};

export const pct = v => (v == null ? '–' : `${Math.round(v * 100)}%`);

export function translator() {
  const t = key => TEXT.en[key] ?? key;
  const locale = 'en-GB';
  const marketName = id => t(id === 'goals' ? 'totalGoals' : id);
  const option = code => (code === 'yes' || code === 'no' ? t(code)
    : code[0] === 'o' ? `${t('over')} ${code.slice(1)}`
      : code[0] === 'u' ? `${t('under')} ${code.slice(1)}` : code);
  const date = (iso, options = { day: 'numeric', month: 'short' }) => new Date(iso).toLocaleDateString(locale, options);
  const dateTime = iso => new Date(iso).toLocaleString(locale,
    { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
  return { t, marketName, option, date, dateTime, marketLabel: (id, code) => `${marketName(id)}: ${option(code)}` };
}

export const I18n = createContext(translator());
export const useI18n = () => useContext(I18n);
