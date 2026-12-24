import { useCallback, useEffect, useMemo, useState } from 'react';
import { I18n, translator } from './i18n.js';
import { Calendar, Chart, Emblem, Search } from './icons.jsx';
import { toMatches, toRolloverRows, useIndex, useLeague } from './data.js';
import AccuracyTab from './AccuracyTab.jsx';
import AnalyseTab from './AnalyseTab.jsx';
import FilterToolbar from './FilterToolbar.jsx';
import FooterDisclaimer from './FooterDisclaimer.jsx';
import LeaguePicker from './LeaguePicker.jsx';
import LeagueTopScorers from './LeagueTopScorers.jsx';
import MatchCard from './MatchCard.jsx';
import MatchDetailModal from './MatchDetailModal.jsx';
import PaginationBar from './PaginationBar.jsx';
import RolloverTracker from './RolloverTracker.jsx';
import SubHeaderNav from './SubHeaderNav.jsx';
import TopHeader from './TopHeader.jsx';
import { EmptyState, paginate, useFit } from './ui.jsx';

function useStored(key, initial) {
  const [value, setValue] = useState(() => {
    try { return localStorage.getItem(key) || initial; } catch { return initial; }
  });
  useEffect(() => { try { localStorage.setItem(key, value); } catch { /* hali ya faragha */ } }, [key, value]);
  return [value, setValue];
}

function useStoredUser() {
  const [user, setUser] = useState(() => {
    try { return JSON.parse(localStorage.getItem('akam.user') || 'null'); } catch { return null; }
  });
  useEffect(() => {
    try {
      if (user) localStorage.setItem('akam.user', JSON.stringify(user));
      else localStorage.removeItem('akam.user');
    } catch { /* hali ya faragha */ }
  }, [user]);
  return [user, setUser];
}

export default function App() {
  const [theme, setTheme] = useStored('akam.theme', 'dark');
  const [lang, setLang] = useStored('akam.lang', navigator.language.startsWith('sw') ? 'sw' : 'en');
  const [savedLeague, setLeague] = useStored('akam.league', 'E0');
  const [user, setUser] = useStoredUser();
  const [booting, setBooting] = useState(true);
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [authError, setAuthError] = useState('');
  const [tab, setTab] = useState('upcoming');
  const [query, setQuery] = useState('');
  const [filter, setFilter] = useState('all');
  const [page, setPage] = useState(0);
  const [detail, setDetail] = useState(null);
  const [picking, setPicking] = useState(false);
  const [selection, setSelection] = useState({});
  const i18n = useMemo(() => translator(lang), [lang]);
  const { t } = i18n;

  const index = useIndex();
  const leagues = index.data.leagues;
  const entry = leagues.find(l => l.id === savedLeague) || leagues[0];
  const league = useLeague(entry?.id);
  const data = league.data;

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', theme === 'dark' ? '#040a06' : '#f3fcf7');
  }, [theme]);
  useEffect(() => { document.documentElement.lang = lang; }, [lang]);
  useEffect(() => {
    const timer = setTimeout(() => setBooting(false), 1200);
    return () => clearTimeout(timer);
  }, []);

  // kitufe cha "back" cha simu kifunge uchambuzi, si kuondoka kwenye website
  const open = useCallback((home, away, date) => {
    history.pushState({ match: true }, '');
    setDetail({ home, away, date });
  }, []);
  const close = useCallback(() => { if (history.state?.match) history.back(); else setDetail(null); }, []);
  useEffect(() => {
    const onPop = () => setDetail(null);
    addEventListener('popstate', onPop);
    return () => removeEventListener('popstate', onPop);
  }, []);

  const all = toMatches(data, filter, i18n.dateTime);
  const rollover = toRolloverRows(data, i18n.marketLabel);
  const wanted = query.trim().toLowerCase();
  const matches = all
    .filter(m => {
      if (filter === 'all') return true;
      if (filter === 'rollover') return m.today && m.allMarket && m.allMarket.odds >= 1.5;
      return m.market;
    })
    .filter(m => !wanted || [m.homeName, m.awayName, m.homeCode, m.awayCode].some(v => v.toLowerCase().includes(wanted)));
  const [gridRef, size] = useFit(148);
  const { pages, current, visible } = paginate(matches, page, size);

  const meta = {
    league: entry ? `${entry.country} · ${entry.name}` : '',
    updatedAt: data.updated ? i18n.dateTime(data.updated) : '',
    latestResult: data.latest ? `${data.latest.home} ${data.latest.score} ${data.latest.away} (${i18n.date(data.latest.date)})` : '',
    sourceNote: data.unavailableReason ? t('sourceUnavailable') : t('sourceNote'),
    disclaimer: t('disclaimer'),
  };

  const busy = index.loading || league.loading;
  const failed = index.error || league.error;
  const retry = () => { index.retry(); league.retry(); };

  let empty = null;
  if (busy) empty = <EmptyState icon={<Calendar size={28} />} title={t('loading')} />;
  else if (failed) {
    empty = <EmptyState icon={<Chart size={28} />} title={t('error')}
      action={<button type="button" className="primary" onClick={retry}>{t('retry')}</button>} />;
  }

  let content;
  if (empty && tab !== 'upcoming') content = <section className="panel">{empty}</section>;
  else if (tab === 'accuracy') content = <AccuracyTab key={entry?.id} league={data} onOpen={open} />;
  else if (tab === 'analyse') {
    content = <AnalyseTab leagueId={entry?.id} league={data} selection={selection} onSelection={setSelection} onOpen={open} />;
  } else {
    content = null;
  }

  const selectLeague = id => { setLeague(id); setPage(0); setQuery(''); setSelection({}); setPicking(false); };
  const signUp = event => {
    event.preventDefault();
    const trimmed = name.trim();
    if (trimmed.length < 2) return setAuthError(t('signupNameError'));
    if (!/.+@.+\..+/.test(email.trim())) return setAuthError(t('signupEmailError'));
    if (password.length < 6) return setAuthError(t('signupPasswordError'));
    setAuthError('');
    setUser({ name: trimmed, email: email.trim().toLowerCase(), joinedAt: new Date().toISOString() });
  };

  if (!user) {
    return (
      <I18n.Provider value={i18n}>
        <div className="entry-screen">
          <div className="entry-card">
            <div className="entry-brand">
              <Emblem size={42} />
              <h1>Akam <span>Stats</span></h1>
              <p>{t('entrySubtitle')}</p>
            </div>
            {booting ? (
              <div className="entry-boot">
                <span className="entry-spinner" />
                <b>{t('entryBooting')}</b>
                <button type="button" className="icon-button" onClick={() => location.reload()}>{t('reloadPage')}</button>
              </div>
            ) : (
              <form className="entry-form" onSubmit={signUp}>
                <label>
                  <span>{t('signupName')}</span>
                  <input value={name} onChange={e => setName(e.target.value)} autoComplete="name" />
                </label>
                <label>
                  <span>{t('signupEmail')}</span>
                  <input type="email" value={email} onChange={e => setEmail(e.target.value)} autoComplete="email" />
                </label>
                <label>
                  <span>{t('signupPassword')}</span>
                  <input type="password" value={password} onChange={e => setPassword(e.target.value)} autoComplete="new-password" />
                </label>
                {authError && <p className="entry-error">{authError}</p>}
                <button type="submit" className="primary">{t('signupButton')}</button>
                <div className="entry-actions">
                  <button type="button" className="icon-button" onClick={() => location.reload()}>{t('reloadPage')}</button>
                  <button type="button" className="icon-button" onClick={() => setLang(lang === 'sw' ? 'en' : 'sw')}>
                    {lang === 'sw' ? 'English' : 'Kiswahili'}
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      </I18n.Provider>
    );
  }

  return (
    <I18n.Provider value={i18n}>
      <div className="app">
        <TopHeader league={entry} theme={theme} onLeague={() => setPicking(true)}
          onTheme={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
          onLanguage={() => setLang(lang === 'sw' ? 'en' : 'sw')} />
        <SubHeaderNav tab={tab} onTab={setTab} meta={meta} />
        <main>
          {tab === 'upcoming' ? (
            <section className="panel">
              <FilterToolbar query={query} onQuery={v => { setQuery(v); setPage(0); }} filter={filter}
                onFilter={v => { setFilter(v); setPage(0); }} matches={matches} accuracy={data.backtest.accuracy}
                rollover={rollover.summary} />
              <RolloverTracker rows={rollover.rows} summary={rollover.summary} onOpen={open} />
              <LeagueTopScorers scorers={data.topScorers} />
              <div ref={gridRef} className="fit matches">
                {empty || (!matches.length && (all.length
                  ? <EmptyState icon={<Search size={28} />} title={t('emptySearch')} hint={t('emptySearchHint')} />
                  : <EmptyState icon={<Calendar size={28} />} title={t('emptyMatches')} hint={t('emptyMatchesHint')} />))}
                {!empty && visible.map(m => <MatchCard key={m.id} match={{ ...m, page: current + 1 }} onOpen={() => open(m.homeName, m.awayName, '')} />)}
              </div>
              <PaginationBar page={current} pages={pages} onPage={setPage} />
            </section>
          ) : content}
        </main>
        <FooterDisclaimer meta={meta} />
      </div>
      <LeaguePicker open={picking} leagues={leagues} value={entry?.id} onSelect={selectLeague} onClose={() => setPicking(false)} />
      <MatchDetailModal leagueId={entry?.id} leagueName={meta.league} league={data} match={detail} onClose={close} />
    </I18n.Provider>
  );
}
