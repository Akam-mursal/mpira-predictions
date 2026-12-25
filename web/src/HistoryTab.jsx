import { useEffect, useMemo, useState } from 'react';
import { Calendar, Search } from './icons.jsx';
import { useI18n } from './i18n.js';
import PaginationBar from './PaginationBar.jsx';
import { EmptyState, paginate, useFit } from './ui.jsx';

const dataUrl = (window.AKAM_CONFIG || {}).dataUrl || 'data';
const SOURCES = {
  OpenFootball: 'https://github.com/openfootball/football.json',
  'International Football Results': 'https://github.com/martj42/international_results',
};

export default function HistoryTab() {
  const { t, date, dateTime } = useI18n();
  const [archive, setArchive] = useState(null);
  const [dataset, setDataset] = useState(null);
  const [selected, setSelected] = useState('');
  const [query, setQuery] = useState('');
  const [from, setFrom] = useState('');
  const [to, setTo] = useState('');
  const [page, setPage] = useState(0);
  const [loadingIndex, setLoadingIndex] = useState(true);
  const [loadingDataset, setLoadingDataset] = useState(false);
  const [error, setError] = useState(false);
  const [ref, size] = useFit();

  useEffect(() => {
    let active = true;
    fetch(`${dataUrl}/history/index.json?t=${Date.now()}`)
      .then(response => {
        if (!response.ok) throw new Error(`${response.status} OpenFootball index`);
        return response.json();
      })
      .then(value => {
        if (!active) return;
        setArchive(value);
        const latest = [...(value.datasets || [])].sort((a, b) => b.season.localeCompare(a.season))[0];
        if (latest) setSelected(latest.id);
        setLoadingIndex(false);
      })
      .catch(() => {
        if (!active) return;
        setError(true);
        setLoadingIndex(false);
      });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    const entry = archive?.datasets?.find(item => item.id === selected);
    if (!entry) {
      setDataset(null);
      return undefined;
    }
    let active = true;
    setLoadingDataset(true);
    setError(false);
    fetch(`${dataUrl}/${entry.file}?t=${Date.now()}`)
      .then(response => {
        if (!response.ok) throw new Error(`${response.status} OpenFootball dataset`);
        return response.json();
      })
      .then(value => {
        if (active) setDataset(value);
      })
      .catch(() => {
        if (active) {
          setDataset(null);
          setError(true);
        }
      })
      .finally(() => { if (active) setLoadingDataset(false); });
    return () => { active = false; };
  }, [archive, selected]);

  const filtered = useMemo(() => {
    const needle = query.trim().toLocaleLowerCase();
    return (dataset?.matches || []).filter(match => (
      (!from || match.date >= from)
      && (!to || match.date <= to)
      && (!needle || [match.home, match.away, match.round, match.venue, dataset.competition, dataset.season]
        .some(value => value?.toLocaleLowerCase().includes(needle)))
    ));
  }, [dataset, from, query, to]);
  const { pages, current, visible } = paginate(filtered, page, size);
  const datasets = archive?.datasets || [];
  const selectedEntry = datasets.find(item => item.id === selected);
  const source = selectedEntry && SOURCES[selectedEntry.provider];

  return (
    <section className="panel">
      <div className="history-heading">
        <div><h2>{t('history')}</h2><p className="muted">{t('historyCoverage')}</p></div>
        {selectedEntry && (
          <small>
            {source
              ? <a href={source} target="_blank" rel="noreferrer">{selectedEntry.provider} · {selectedEntry.license}</a>
              : <span>{selectedEntry.provider} · {selectedEntry.license}</span>}
            {archive?.updated && <> · {t('archiveUpdated')} {dateTime(archive.updated)}</>}
          </small>
        )}
      </div>
      <div className="history-tools">
        <label className="selector">
          <span>{t('competitionSeason')}</span>
          <select value={selected} disabled={!datasets.length} onChange={event => {
            setSelected(event.target.value);
            setPage(0);
          }}>
            {!datasets.length && <option value="">{t('archiveUnavailable')}</option>}
            {datasets.map(item => (
              <option value={item.id} key={item.id}>{item.competition} · {item.season}</option>
            ))}
          </select>
        </label>
        <label className="search">
          <Search size={16} />
          <input type="search" value={query} onChange={event => { setQuery(event.target.value); setPage(0); }}
            placeholder={t('historySearch')} aria-label={t('historySearch')} />
        </label>
        <label className="history-date-filter">{t('fromDate')}
          <input type="date" value={from} onChange={event => { setFrom(event.target.value); setPage(0); }} />
        </label>
        <label className="history-date-filter">{t('toDate')}
          <input type="date" value={to} onChange={event => { setTo(event.target.value); setPage(0); }} />
        </label>
      </div>
      <div ref={ref} className="fit history-list">
        {loadingIndex && <EmptyState icon={<Calendar size={28} />} title={t('loading')} />}
        {!loadingIndex && error && <EmptyState icon={<Calendar size={28} />} title={t('historyLoadError')} hint={t('historyRetryHint')} />}
        {!loadingIndex && !error && !datasets.length
          && <EmptyState icon={<Calendar size={28} />} title={t('archiveUnavailable')} hint={t('historyCoverage')} />}
        {!loadingIndex && !error && loadingDataset && <EmptyState icon={<Calendar size={28} />} title={t('loading')} />}
        {!loadingIndex && !error && !loadingDataset && dataset && !filtered.length
          && <EmptyState icon={<Calendar size={28} />} title={t('historyEmpty')} hint={t('historyEmptyHint')} />}
        {!loadingIndex && !error && !loadingDataset && visible.map((match, index) => (
          <article className="card history-record" key={`${match.date}|${match.home}|${match.away}|${index}`}>
            <span className="history-date num">
              <time dateTime={match.date}>{date(match.date)}</time>
              {match.time && <small>{match.time}</small>}
            </span>
            <span className="history-fixture">
              <span>{match.home}</span><small>{t('versus')}</small><span>{match.away}</span>
            </span>
            <span className="history-meta">
              {match.round && <small>{match.round}</small>}
              {match.venue && <small>{match.venue}</small>}
              {match.neutral && <small>{t('neutralVenue')}</small>}
            </span>
            <b className="history-score num">
              {match.score ? `${match.score[0]}–${match.score[1]}` : t('scheduled')}
            </b>
          </article>
        ))}
      </div>
      <PaginationBar page={current} pages={pages} onPage={setPage} />
    </section>
  );
}
