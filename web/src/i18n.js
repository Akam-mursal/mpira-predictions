import { createContext, useContext } from 'react';

const TEXT = {
  sw: {
    upcoming: 'Zijazo', accuracy: 'Usahihi', analyse: 'Chambua', loading: 'Inapakia…',
    error: 'Imeshindwa kupakia data.', retry: 'Jaribu tena',
    updated: 'Imesasishwa', latestResult: 'Matokeo ya mwisho', source: 'Chanzo', noMeta: 'Bado hakuna data iliyopakiwa',
    sourceNote: 'football-data.co.uk · ESPN', sourceUnavailable: 'Chanzo cha bure hakijatoa data mpya kwa ligi hii bado.',
    disclaimer: 'Makadirio ya takwimu tu, si uhakika wa matokeo.',
    age: '18+', risk: 'Bashiri kwa uwajibikaji; unaweza kupoteza pesa.', attribution: 'Data',
    league: 'Ligi', chooseLeague: 'Chagua ligi', searchLeague: 'Tafuta ligi au nchi…',
    europe: 'Ulaya', americas: 'Amerika', asia: 'Asia na Oceania', africa: 'Afrika',
    search: 'Tafuta timu au kifupisho…', clear: 'Futa',
    all: 'Zote', resultFilter: '1X2 / Double Chance', subsFilter: 'Substitutions', cardsFilter: 'Kadi',
    rolloverFilter: 'Rollover 1.5+',
    matches: 'Mechi', avgConfidence: 'Wastani wa uhakika', strong: 'Chaguo ≥70%', modelAccuracy: 'Usahihi 1X2',
    rolloverWL: 'Rollover W/L',
    emptyMatches: 'Hakuna mechi zijazo kwa sasa', emptyMatchesHint: 'Ratiba ikitangazwa itaonekana hapa. Jaribu ligi nyingine.',
    emptySearch: 'Hakuna mechi inayolingana', emptySearchHint: 'Badilisha utafutaji au kichujio.',
    noMarket: 'Hakuna data ya kipengele hiki', predicted: 'Utabiri', draw: 'Sare',
    hitRate: 'Chaguo bora', bookies: 'Bookmakers', alwaysHome: 'Nyumbani daima', exact: 'Matokeo kamili',
    marketsView: 'Vipengele', records: 'Rekodi', said: 'ilisema', happened: 'ilitokea',
    fixture: 'Mechi', pick: 'Chaguo', chance: 'Uwezekano', outcome: 'Matokeo',
    hit: 'Sahihi', miss: 'Kosa', pending: 'Inasubiri',
    emptyRecords: 'Hakuna rekodi za usahihi bado', emptyRecordsHint: 'Rekodi huonekana baada ya mechi za ligi hii kuchezwa.',
    homeTeam: 'Timu ya nyumbani', awayTeam: 'Timu ya ugenini', select: 'Chagua timu', swap: 'Badilisha upande',
    fullAnalysis: 'Uchambuzi kamili', emptyAnalyse: 'Hakuna timu za kulinganisha',
    emptyAnalyseHint: 'Timu huonekana data ya ligi ikipakiwa.', pickTwo: 'Chagua timu mbili tofauti',
    winProb: 'Uwezekano wa kushinda', xg: 'Magoli yanayotarajiwa', points: 'Pointi msimu huu',
    goalsFor: 'Magoli yaliyofungwa', goalsAgainst: 'Magoli yaliyofungwa dhidi', sot: 'Shuti langoni / mechi',
    cornersAvg: 'Kona / mechi', yellowsAvg: 'Kadi za njano / mechi', h2hWins: 'Ushindi wa H2H',
    previous: 'Iliyopita', next: 'Inayofuata', close: 'Funga',
    liveNow: 'Live', startsIn: 'Inaanza ndani ya', ended: 'Imemalizika', todayRollover: 'Rollover za leo (odds ≥1.5)',
    noRollover: 'Hakuna rollover ya leo inayokidhi odds 1.5+', win: 'Win', loss: 'Loss',
    topScorer: 'Top scorer', leagueTopScorers: 'Top scorers wa ligi',
    summary: 'Muhtasari', markets: 'Options', form: 'Fomu', h2h: 'H2H', best: 'Chaguo bora la mechi',
    breakdown: 'Uwezekano wa matokeo', rationale: 'Kwa nini chaguo hili',
    over25: 'Zaidi ya magoli 2.5', btts: 'Timu zote kufunga', scores: 'Matokeo yanayowezekana zaidi',
    vsBookies: 'Kulinganisha na bookmakers', actual: 'Matokeo halisi', was: 'Ilikuwa', expected: 'yanayotarajiwa',
    fair: 'odds za haki', season: 'usahihi', fairNote: 'Gusa kipengele kuona options zote. Odds za haki = 1 ÷ uwezekano.',
    played: 'mechi', pts: 'pointi', goals: 'magoli', noH2h: 'Hawajakutana kwenye ligi hii katika misimu ya karibuni.',
    homeShort: 'N', awayShort: 'U', W: 'S', D: 'D', L: 'P', yes: 'Ndiyo', no: 'Hapana', over: 'Zaidi ya', under: 'Chini ya',
    result: 'Matokeo (1X2)', double: 'Double chance', totalGoals: 'Jumla ya magoli', corners: 'Kona',
    yellows: 'Kadi za njano', reds: 'Red card', pens: 'Penalti', subs: 'Substitutions',
    rationaleText: (h, a, xh, xa, pick, p) => `Model inatarajia magoli ${xh} kwa ${h} na ${xa} kwa ${a}. Chaguo “${pick}” lina uwezekano wa ${p}.`,
    rationaleHistory: (said, actual, n) => `Kwenye mechi ${n} zilizopita, kipengele hiki kilitabiri ${said} na kikatokea ${actual}.`,
    theme: 'Badili mwanga', language: 'Lugha',
  },
  en: {
    upcoming: 'Upcoming', accuracy: 'Accuracy', analyse: 'Analyse', loading: 'Loading…',
    error: 'Could not load data.', retry: 'Retry',
    updated: 'Updated', latestResult: 'Latest result', source: 'Source', noMeta: 'No data loaded yet',
    sourceNote: 'football-data.co.uk · ESPN', sourceUnavailable: 'Free sources have not published recent data for this league yet.',
    disclaimer: 'Statistical estimates only, not guaranteed outcomes.',
    age: '18+', risk: 'Please gamble responsibly; you can lose money.', attribution: 'Data',
    league: 'League', chooseLeague: 'Choose a league', searchLeague: 'Search league or country…',
    europe: 'Europe', americas: 'Americas', asia: 'Asia & Oceania', africa: 'Africa',
    search: 'Search team or code…', clear: 'Clear',
    all: 'All', resultFilter: '1X2 / Double Chance', subsFilter: 'Substitutions', cardsFilter: 'Cards',
    rolloverFilter: 'Rollover 1.5+',
    matches: 'Matches', avgConfidence: 'Avg confidence', strong: 'Picks ≥70%', modelAccuracy: '1X2 accuracy',
    rolloverWL: 'Rollover W/L',
    emptyMatches: 'No upcoming matches right now', emptyMatchesHint: 'Fixtures appear here once announced. Try another league.',
    emptySearch: 'No matching matches', emptySearchHint: 'Change the search or filter.',
    noMarket: 'No data for this market', predicted: 'Predicted', draw: 'Draw',
    hitRate: 'Best pick', bookies: 'Bookmakers', alwaysHome: 'Always home', exact: 'Exact score',
    marketsView: 'Markets', records: 'Records', said: 'predicted', happened: 'happened',
    fixture: 'Fixture', pick: 'Pick', chance: 'Chance', outcome: 'Result',
    hit: 'Hit', miss: 'Miss', pending: 'Pending',
    emptyRecords: 'No accuracy records yet', emptyRecordsHint: 'Records appear once matches in this league have been played.',
    homeTeam: 'Home team', awayTeam: 'Away team', select: 'Select team', swap: 'Swap sides',
    fullAnalysis: 'Full analysis', emptyAnalyse: 'No teams to compare',
    emptyAnalyseHint: 'Teams appear once league data is loaded.', pickTwo: 'Pick two different teams',
    winProb: 'Win probability', xg: 'Expected goals', points: 'Points this season',
    goalsFor: 'Goals scored', goalsAgainst: 'Goals conceded', sot: 'Shots on target / game',
    cornersAvg: 'Corners / game', yellowsAvg: 'Yellow cards / game', h2hWins: 'H2H wins',
    previous: 'Previous', next: 'Next', close: 'Close',
    liveNow: 'Live', startsIn: 'Starts in', ended: 'Finished', todayRollover: 'Today rollover (odds ≥1.5)',
    noRollover: 'No today rollover matches at odds 1.5+', win: 'Win', loss: 'Loss',
    topScorer: 'Top scorer', leagueTopScorers: 'League top scorers',
    summary: 'Summary', markets: 'Markets', form: 'Form', h2h: 'H2H', best: 'Best pick for this match',
    breakdown: 'Result probabilities', rationale: 'Why this pick',
    over25: 'Over 2.5 goals', btts: 'Both teams to score', scores: 'Most likely scores',
    vsBookies: 'Bookmakers comparison', actual: 'Actual result', was: 'Actual', expected: 'expected',
    fair: 'fair odds', season: 'hit rate', fairNote: 'Tap a market to see every option. Fair odds = 1 ÷ probability.',
    played: 'played', pts: 'points', goals: 'goals', noH2h: 'No recent meetings in this league.',
    homeShort: 'H', awayShort: 'A', W: 'W', D: 'D', L: 'L', yes: 'Yes', no: 'No', over: 'Over', under: 'Under',
    result: 'Match result (1X2)', double: 'Double chance', totalGoals: 'Total goals', corners: 'Corners',
    yellows: 'Yellow cards', reds: 'Red card', pens: 'Penalty', subs: 'Substitutions',
    rationaleText: (h, a, xh, xa, pick, p) => `The model expects ${xh} goals for ${h} and ${xa} for ${a}. “${pick}” comes out at ${p}.`,
    rationaleHistory: (said, actual, n) => `Over ${n} past matches this market predicted ${said} and landed ${actual}.`,
    theme: 'Toggle light / dark', language: 'Language',
  },
};

export const pct = v => (v == null ? '–' : `${Math.round(v * 100)}%`);

export function translator(lang) {
  const t = key => TEXT[lang][key] ?? key;
  const locale = lang === 'sw' ? 'sw' : 'en-GB';
  const marketName = id => t(id === 'goals' ? 'totalGoals' : id);
  const option = code => (code === 'yes' || code === 'no' ? t(code)
    : code[0] === 'o' ? `${t('over')} ${code.slice(1)}`
      : code[0] === 'u' ? `${t('under')} ${code.slice(1)}` : code);
  const date = (iso, options = { day: 'numeric', month: 'short' }) => new Date(iso).toLocaleDateString(locale, options);
  const dateTime = iso => new Date(iso).toLocaleString(locale,
    { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
  return { lang, t, marketName, option, date, dateTime, marketLabel: (id, code) => `${marketName(id)}: ${option(code)}` };
}

export const I18n = createContext(translator('en'));
export const useI18n = () => useContext(I18n);
