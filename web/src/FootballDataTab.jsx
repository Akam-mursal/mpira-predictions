import { useEffect, useState } from 'react';
import { Calendar } from './icons.jsx';
import { validFootballData } from './footballData.js';
import { useI18n } from './i18n.js';
import { EmptyState } from './ui.jsx';

const COMPETITIONS = [
  ['PL', 'Premier League'], ['PD', 'La Liga'], ['BL1', 'Bundesliga'],
  ['SA', 'Serie A'], ['FL1', 'Ligue 1'],
];
const LEAGUE_CODES = { E0: 'PL', SP1: 'PD', D1: 'BL1', I1: 'SA', F1: 'FL1' };
const dataUrl = (window.AKAM_CONFIG || {}).dataUrl || 'data';

function Team({ team }) {
  const [failed, setFailed] = useState(false);
  return <span className="fd-team">
    {team.crest && !failed && <img src={team.crest} alt="" loading="lazy"
      referrerPolicy="no-referrer" onError={() => setFailed(true)} />}
    {team.name}
  </span>;
}

function MatchList({ matches, finished, dateTime, scorers }) {
  const { t } = useI18n();
  const side = team => {
    const top = scorers?.filter(row => row.team.name === team.name && row.goals !== null)
      .reduce((best, row) => !best || row.goals > best.goals ? row : best, null);
    return <span className="fd-side"><Team team={team} />
      {!finished && <small>{t('fdTopListed')}: {top ? `${top.player} (${top.goals})` : t('fdUnavailable')}</small>}
    </span>;
  };
  if (!matches.length) return <p className="muted">{t('fdEmpty')}</p>;
  return <div className="fd-list">
    {matches.map(match => <article className="card fd-match" key={match.id}>
      <time dateTime={match.utcDate}>{dateTime(match.utcDate)}</time>
      {side(match.homeTeam)}
      <b className="num">{finished ? `${match.homeGoals}–${match.awayGoals}` : t('versus')}</b>
      {side(match.awayTeam)}
    </article>)}
  </div>;
}

function Standings({ rows }) {
  const { t } = useI18n();
  if (rows === null) return <p className="muted">{t('fdUnavailable')}</p>;
  if (!rows.length) return <p className="muted">{t('fdEmpty')}</p>;
  const columns = [
    ['position', '#'], ['playedGames', 'P'], ['won', 'W'], ['draw', 'D'], ['lost', 'L'],
    ['goalsFor', 'GF'], ['goalsAgainst', 'GA'], ['goalDifference', 'GD'], ['points', 'Pts'],
  ];
  return <div className="fd-table-wrap"><table className="fd-table">
    <caption className="sr-only">{t('fdStandings')}</caption>
    <thead><tr><th scope="col">#</th><th scope="col">{t('fdTeam')}</th>
      {columns.slice(1).map(([key, label]) => <th key={key} scope="col" title={t(`fd_${key}`)}>{label}</th>)}
    </tr></thead>
    <tbody>{rows.map((row, index) => <tr key={`${row.team.name}|${index}`}>
      <td className="num">{row.position ?? '–'}</td><td><Team team={row.team} /></td>
      {columns.slice(1).map(([key]) => <td className="num" key={key}>{row[key] ?? '–'}</td>)}
    </tr>)}</tbody>
  </table></div>;
}

function Scorers({ rows }) {
  const { t } = useI18n();
  if (rows === null) return <p className="muted">{t('fdUnavailable')}</p>;
  if (!rows.length) return <p className="muted">{t('fdEmpty')}</p>;
  return <div className="fd-list">{rows.map((row, index) =>
    <div className="card line" key={`${row.player}|${row.team.name}|${index}`}>
      <span>{row.player} <small> · {row.team.name}</small></span><b className="num">{row.goals ?? '–'}</b>
    </div>)}</div>;
}

export default function FootballDataTab({ leagueId }) {
  const { t, dateTime } = useI18n();
  const [code, setCode] = useState(LEAGUE_CODES[leagueId] || 'PL');
  const [state, setState] = useState({ loading: true, payload: null, error: false });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => { setCode(LEAGUE_CODES[leagueId] || 'PL'); }, [leagueId]);
  useEffect(() => {
    const controller = new AbortController();
    setState({ loading: true, payload: null, error: false });
    fetch(`${dataUrl}/football_data.json?t=${Date.now()}`, { signal: controller.signal })
      .then(response => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json();
      })
      .then(payload => {
        if (!validFootballData(payload)) {
          throw new Error('Invalid football-data.org snapshot');
        }
        setState({ loading: false, payload, error: false });
      })
      .catch(error => {
        if (error.name !== 'AbortError') setState({ loading: false, payload: null, error: true });
      });
    return () => controller.abort();
  }, [attempt]);
  const data = state.payload?.leagues?.[code];
  const updated = state.payload?.updatedAt && Date.parse(state.payload.updatedAt);
  const stale = updated && (updated > Date.now() || Date.now() - updated > 12 * 3600e3);

  return <section className="panel fd-panel">
    <div className="fd-heading">
      <div><h2>{t('footballData')}</h2><p className="muted">{t('fdDescription')}</p></div>
      <label className="selector"><span>{t('league')}</span>
        <select value={code} onChange={event => setCode(event.target.value)}>
          {COMPETITIONS.map(([id, name]) => <option key={id} value={id}>{name}</option>)}
        </select>
      </label>
    </div>
    {state.loading ? <EmptyState icon={<Calendar size={28} />} title={t('loading')} />
      : state.error ? <EmptyState icon={<Calendar size={28} />} title={t('fdUnavailable')}
        hint={t('fdUnavailableHint')} action={<button type="button" className="primary"
          onClick={() => setAttempt(value => value + 1)}>{t('retry')}</button>} />
        : !data ? <EmptyState icon={<Calendar size={28} />} title={t('fdUnavailable')} />
          : <div className="fd-content">
            <p><a href="https://www.football-data.org/" target="_blank" rel="noreferrer">football-data.org</a>
              {updated ? ` · ${t('updated')}: ${dateTime(state.payload.updatedAt)}` : ` · ${t('fdUnavailable')}`}</p>
            {stale && <p className="source-warning" role="status">{t('fdStale')}</p>}
            <section><h3>{t('upcoming')}</h3><MatchList
              matches={data.upcoming.filter(match => Date.parse(match.utcDate) > Date.now())}
              scorers={data.scorers} dateTime={dateTime} /></section>
            <section><h3>{t('fdRecentResults')}</h3><MatchList matches={data.recentFinished} finished dateTime={dateTime} /></section>
            <section><h3>{t('fdStandings')}</h3><Standings rows={data.standings} /></section>
            <section><h3>{t('leagueTopScorers')}</h3><Scorers rows={data.scorers} /></section>
          </div>}
  </section>;
}
