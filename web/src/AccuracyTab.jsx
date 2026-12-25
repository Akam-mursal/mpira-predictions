import { useState } from 'react';
import { pct, useI18n } from './i18n.js';
import { Chart, Check, Clock, Close, MarketIcon } from './icons.jsx';
import { toRecords } from './data.js';
import PaginationBar from './PaginationBar.jsx';
import { EmptyState, Meter, Segmented, paginate, useFit } from './ui.jsx';

const OUTCOME_ICON = { hit: Check, miss: Close, pending: Clock };

export default function AccuracyTab({ league, onOpen }) {
  const { t, marketName, marketLabel, date } = useI18n();
  const [view, setView] = useState('results');
  const [page, setPage] = useState(0);
  const [ref, size] = useFit(view === 'records' ? 46 : 58, 6);
  const backtest = league.backtest;
  const records = toRecords(league, marketLabel);
  const results = league.results || [];
  const settled = records.filter(r => r.outcome !== 'pending');
  const hitRate = settled.length ? settled.filter(r => r.outcome === 'hit').length / settled.length : null;
  const items = view === 'records' ? records : view === 'results' ? results : Object.entries(backtest.categories);
  const { pages, current, visible } = paginate(items, page, size);

  const kpis = [['hitRate', hitRate], ['modelAccuracy', backtest.accuracy], ['bookies', backtest.marketAccuracy],
    ['alwaysHome', backtest.homeBaseline], ['exact', backtest.exact]];

  return (
    <section className="panel">
      <div className="kpi-cards">
        {kpis.map(([key, value]) => (
          <div key={key} className="card kpi">
            <span>{t(key)}</span><b className="num">{pct(value)}</b><Meter value={value} />
          </div>
        ))}
      </div>
      <Segmented items={[['results', `${t('results')} (${results.length})`],
        ['records', `${t('records')} (${records.length})`], ['markets', t('marketsView')]]}
        value={view} onChange={v => { setView(v); setPage(0); }} />
      {view === 'records' && records.length > 0 && (
        <div className="record head" aria-hidden="true">
          <span>{t('fixture')}</span><span>{t('pick')}</span><span>{t('chance')}</span><span>{t('outcome')}</span>
        </div>
      )}
      <div ref={ref} className={`fit ${view === 'markets' ? 'categories' : 'records'}`}>
        {!items.length && <EmptyState icon={<Chart size={28} />} title={t('emptyRecords')} hint={t('emptyRecordsHint')} />}
        {view === 'results' ? visible.map(r => (
          <div key={`${r.date}|${r.home}|${r.away}`} className="card line">
            <small className="num">{date(r.date, { day: 'numeric', month: 'short', year: 'numeric' })}</small>
            <span>{r.home} <b className="num">{r.score}</b> {r.away}</span>
          </div>
        )) : view === 'records' ? visible.map(r => {
          const Icon = OUTCOME_ICON[r.outcome];
          const Tag = league.analysisAvailable === false ? 'div' : 'button';
          return (
            <Tag key={r.id} type={Tag === 'button' ? 'button' : undefined} className="card record"
              onClick={Tag === 'button' ? () => onOpen(r.home, r.away, r.date) : undefined}>
              <span><b>{r.fixtureLabel}</b><small className="num">{date(r.date)}</small></span>
              <span>{r.marketLabel}</span>
              <span className="num">{pct(r.predictedPct)}</span>
              <span className={`outcome ${r.outcome}`}><Icon size={14} /><em>{t(r.outcome)}</em></span>
            </Tag>
          );
        }) : visible.map(([id, c]) => (
          <div key={id} className="card category">
            <MarketIcon id={id} />
            <b>{marketName(id)}</b>
            <span className="num muted">{c.n} · {t('said')} {pct(c.said)}</span>
            <span className={`num ${c.actual >= c.said - 0.05 ? 'good' : 'bad'}`}>{t('happened')} {pct(c.actual)}</span>
            <Meter value={c.actual} />
          </div>
        ))}
      </div>
      <PaginationBar page={current} pages={pages} onPage={setPage} />
    </section>
  );
}
