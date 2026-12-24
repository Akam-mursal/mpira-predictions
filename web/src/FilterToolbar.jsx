import { pct, useI18n } from './i18n.js';
import { Close, Search } from './icons.jsx';

export const FILTERS = [['all', 'all'], ['result', 'resultFilter'], ['subs', 'subsFilter'], ['cards', 'cardsFilter']];

export default function FilterToolbar({ query, onQuery, filter, onFilter, matches, accuracy, rollover }) {
  const { t } = useI18n();
  const picks = matches.filter(m => m.market).map(m => m.market.confidence);
  const filters = [...FILTERS, ['rollover', 'rolloverFilter']];
  const kpis = [
    ['matches', matches.length],
    ['avgConfidence', pct(picks.length ? picks.reduce((a, b) => a + b, 0) / picks.length : null)],
    ['strong', picks.filter(p => p >= 0.7).length],
    [rollover?.total ? 'rolloverWL' : 'modelAccuracy', rollover?.total ? `${rollover.win}/${rollover.loss}` : pct(accuracy)],
  ];
  return (
    <div className="toolbar">
      <div className="toolbar-row">
        <label className="search">
          <Search size={16} />
          <input type="search" value={query} onChange={e => onQuery(e.target.value)} placeholder={t('search')}
            aria-label={t('search')} />
          {query && <button type="button" onClick={() => onQuery('')} aria-label={t('clear')}><Close size={14} /></button>}
        </label>
        <div className="pills">
          {filters.map(([id, key]) => (
            <button key={id} type="button" className={`pill ${id === filter ? 'on' : ''}`} aria-pressed={id === filter}
              onClick={() => onFilter(id)}>{t(key)}</button>
          ))}
        </div>
      </div>
      <dl className="kpi-strip">
        {kpis.map(([key, value]) => <div key={key}><dt>{t(key)}</dt><dd className="num">{value}</dd></div>)}
      </dl>
    </div>
  );
}
