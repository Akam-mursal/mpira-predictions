import { useState } from 'react';
import { useToday } from './data.js';
import { useI18n } from './i18n.js';
import { Calendar } from './icons.jsx';
import LeagueFlag from './LeagueFlag.jsx';
import PaginationBar from './PaginationBar.jsx';
import { Crest, EmptyState, paginate, useFit } from './ui.jsx';

const darDay = () => {
  const parts = new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Africa/Dar_es_Salaam', year: 'numeric', month: '2-digit', day: '2-digit',
  }).formatToParts(new Date());
  const part = type => parts.find(item => item.type === type).value;
  return `${part('year')}-${part('month')}-${part('day')}`;
};

export default function TodayTab({ onAnalyse }) {
  const { t, lang } = useI18n();
  const { data, loading, error, retry } = useToday();
  const [query, setQuery] = useState('');
  const [competition, setCompetition] = useState('');
  const [page, setPage] = useState(0);
  const [ref, size] = useFit();
  const stale = data.date && data.date !== darDay();
  const fixtures = !stale && Array.isArray(data.fixtures) ? data.fixtures : [];
  const keyOf = match => [match.country, match.competition].filter(Boolean).join(' · ');
  const competitions = [...new Set(fixtures.map(keyOf))].sort((a, b) => a.localeCompare(b));
  const wanted = query.trim().toLocaleLowerCase();
  const filtered = fixtures.filter(match => (!competition || keyOf(match) === competition)
    && (!wanted || `${match.home} ${match.away} ${match.competition} ${match.country}`.toLocaleLowerCase().includes(wanted)));
  const { pages, current, visible } = paginate(filtered, page, size);
  const time = iso => new Date(iso).toLocaleTimeString(lang === 'sw' ? 'sw' : 'en-GB', {
    timeZone: 'Africa/Dar_es_Salaam', hour: '2-digit', minute: '2-digit',
  });
  const updated = data.updated ? new Date(data.updated).toLocaleString(lang === 'sw' ? 'sw' : 'en-GB', {
    timeZone: 'Africa/Dar_es_Salaam', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit',
  }) : '';
  const apiStatus = { denied: 'todayApiDenied', limited: 'todayApiLimited', error: 'todayApiError',
    not_configured: 'todayApiMissing' }[data.apiFootballStatus];
  const freeStatus = { denied: 'freeApiDenied', limited: 'freeApiLimited', error: 'freeApiError',
    not_configured: 'freeApiMissing' }[data.freeFootballStatus];
  const freeUpdated = data.freeFootballUpdated ? new Date(data.freeFootballUpdated).toLocaleString(lang === 'sw' ? 'sw' : 'en-GB', {
    timeZone: 'Africa/Dar_es_Salaam', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit',
  }) : '';
  return (
    <section className="panel">
      <div className="today-heading">
        <strong>{t('todayTitle')}</strong>
        <small>{t('todayZone')} {updated && `${t('updated')}: ${updated}`}</small>
        {apiStatus && <small role="status">{t(apiStatus)}</small>}
        {freeStatus && <small role="status">{t(freeStatus)}</small>}
        {freeUpdated && <small>{t('freeApiUpdated')}: {freeUpdated}</small>}
      </div>
      <div className="today-controls">
        <input type="search" value={query} aria-label={t('todaySearch')} placeholder={t('todaySearch')}
          onChange={event => { setQuery(event.target.value); setPage(0); }} />
        <select value={competition} aria-label={t('allCompetitions')}
          onChange={event => { setCompetition(event.target.value); setPage(0); }}>
          <option value="">{t('allCompetitions')}</option>
          {competitions.map(name => <option key={name} value={name}>{name}</option>)}
        </select>
      </div>
      <div ref={ref} className="fit today-list">
        {loading ? <EmptyState icon={<Calendar size={28} />} title={t('loading')} />
          : error ? <EmptyState icon={<Calendar size={28} />} title={t('error')}
            action={<button type="button" className="primary" onClick={retry}>{t('retry')}</button>} />
            : !filtered.length ? <EmptyState icon={<Calendar size={28} />}
              title={stale ? t('todayStale') : fixtures.length ? t('emptySearch') : t('todayNoMatches')}
              hint={stale || fixtures.length ? null : t('todayNoMatchesHint')} /> : null}
        {visible.map(match => (
          <article className="card today-match" key={`${match.source}-${match.id}`}>
            <div className="today-match-meta">
              <span>{match.country && <LeagueFlag country={match.country} size={16} />} {keyOf(match)}</span>
              <span>{match.live ? t(match.source === 'Free API Live Football Data via RapidAPI' ? 'scoreSnapshot' : 'liveNow')
                : match.finished ? t('ended') : time(match.kickoff)}</span>
            </div>
            <div className="today-match-teams">
              <span className="today-team"><Crest name={match.home} logo={match.homeLogo}
                code={match.home.slice(0, 3).toUpperCase()} /><b>{match.home}</b></span>
              <strong className="num">{match.score || '–'}</strong>
              <span className="today-team away"><Crest name={match.away} logo={match.awayLogo}
                code={match.away.slice(0, 3).toUpperCase()} /><b>{match.away}</b></span>
            </div>
            <div className="today-match-footer">
              <small className="muted">{match.status || t('scheduled')} · {match.source}</small>
              {match.leagueId && typeof match.analysisDate === 'string'
                ? <button type="button" className="today-analysis" onClick={() => onAnalyse(match)}>{t('analyse')}</button>
                : <small className="muted">{t('analysisUnavailable')}</small>}
            </div>
          </article>
        ))}
      </div>
      <PaginationBar page={current} pages={pages} onPage={setPage} />
    </section>
  );
}
