import { useEffect, useRef, useState } from 'react';
import { pct, useI18n } from './i18n.js';
import { Check, Close, MarketIcon, Microscope, Stars } from './icons.jsx';
import { teamInfo, useReport } from './data.js';
import { Crest, EmptyState, ProbBars, Segmented } from './ui.jsx';

function Summary({ r }) {
  const { t, marketName, option } = useI18n();
  const p = r.prediction;
  const best = r.best && r.categories.find(c => c.id === r.best.id);
  return (
    <>
      {r.best && (
        <div className="card best">
          <span className="label"><MarketIcon id={r.best.id} size={15} />{t('best')}</span>
          <div className="row"><strong>{marketName(r.best.id)}: {option(r.best.label)}</strong><b className="num">{pct(r.best.p)}</b></div>
          <Stars p={r.best.p} />
        </div>
      )}
      <div className="card">
        <span className="label">{t('breakdown')}</span>
        <ProbBars values={p.probs} names={['1', 'X', '2']} />
        {r.market && <><span className="label">{t('vsBookies')}</span><ProbBars values={r.market} /></>}
      </div>
      <div className="card rationale">
        <span className="label">{t('rationale')}</span>
        <p>
          {r.best ? t('rationaleText')(r.home, r.away, p.xg[0].toFixed(2), p.xg[1].toFixed(2),
            `${marketName(r.best.id)}: ${option(r.best.label)}`, pct(r.best.p)) : t('noMarket')}
          {best?.history && ` ${t('rationaleHistory')(pct(best.history.said), pct(best.history.actual), best.history.n)}`}
        </p>
      </div>
      <div className="stat-grid">
        <div className="card"><span>{t('xg')}</span><b className="num">{p.xg[0].toFixed(2)} – {p.xg[1].toFixed(2)}</b></div>
        <div className="card"><span>{t('over25')}</span><b className="num">{pct(p.over25)}</b></div>
        <div className="card"><span>{t('btts')}</span><b className="num">{pct(p.btts)}</b></div>
        <div className="card"><span>H2H</span><b className="num">{r.h2h.home} – {r.h2h.draw} – {r.h2h.away}</b></div>
      </div>
      <div className="card">
        <span className="label">{t('scores')}</span>
        <div className="chips">{p.scores.map(s => <span key={s.score} className="chip num"><b>{s.score}</b> {pct(s.p)}</span>)}</div>
      </div>
    </>
  );
}

function Markets({ r }) {
  const { t, marketName, option } = useI18n();
  const [open, setOpen] = useState([]);
  const toggle = id => setOpen(list => (list.includes(id) ? list.filter(x => x !== id) : [...list, id]));
  return (
    <>
      <div className="market-grid">
        {r.categories.map(c => {
          const [total, home, away] = c.expected;
          const expanded = open.includes(c.id);
          return (
            <button key={c.id} type="button" className="card market" aria-expanded={expanded} onClick={() => toggle(c.id)}>
              <span className="row"><span className="label"><MarketIcon id={c.id} size={15} />{marketName(c.id)}</span><Stars p={c.pick.p} /></span>
              <span className="row"><strong>{option(c.pick.label)}</strong><b className="num">{pct(c.pick.p)}</b></span>
              <small className="num">{t('fair')} {(1 / c.pick.p).toFixed(2)}{c.history && ` · ${t('season')} ${pct(c.history.actual)}`}</small>
              {c.hit != null && (
                <small className={`outcome ${c.hit ? 'hit' : 'miss'}`}>
                  {c.hit ? <Check size={13} /> : <Close size={13} />}{t('was')}: {option(String(c.actual))}
                </small>
              )}
              {expanded && (
                <>
                  {total != null && (
                    <small className="num">{t('expected')}: {total.toFixed(1)}{home != null && ` (${home.toFixed(1)} – ${away.toFixed(1)})`}</small>
                  )}
                  <span className="chips">{c.options.map(o => <span key={o.label} className="chip num">{option(o.label)} <b>{pct(o.p)}</b></span>)}</span>
                </>
              )}
            </button>
          );
        })}
        {['reds', 'pens'].filter(id => !r.categories.some(c => c.id === id)).map(id => (
          <div key={id} className="card market">
            <span className="label"><MarketIcon id={id} size={15} />{marketName(id)}</span>
            <small className="muted">{t('eventDataUnavailable')}</small>
          </div>
        ))}
      </div>
      {r.categories.some(c => c.id === 'scoredPens') && <p className="muted">{t('penaltyScoredNote')}</p>}
      <p className="muted">{t('fairNote')}</p>
    </>
  );
}

function Form({ r }) {
  const { t, date } = useI18n();
  const [side, setSide] = useState('home');
  const name = r[side];
  const s = r[`${side}Team`];
  return (
    <>
      <Segmented items={[['home', r.home], ['away', r.away]]} value={side} onChange={setSide} />
      <p className="muted"><b>{name}</b> · {t('played')} {s.played} · {t('pts')} {s.points} · {t('goals')} {s.gf}-{s.ga}</p>
      {s.form.map(f => (
        <div key={`${f.date}${f.opponent}`} className="card line">
          <small className="num">{date(f.date)}</small>
          <span>{f.opponent} <small>({t(f.venue === 'H' ? 'homeShort' : 'awayShort')})</small></span>
          <b className="num">{f.score}</b>
          <b className={`result ${f.result}`}>{t(f.result)}</b>
        </div>
      ))}
    </>
  );
}

function H2H({ r }) {
  const { t, date } = useI18n();
  const h = r.h2h;
  return (
    <>
      <div className="stat-grid three">
        <div className="card"><span>{r.home}</span><b className="num">{h.home}</b></div>
        <div className="card"><span>{t('draw')}</span><b className="num">{h.draw}</b></div>
        <div className="card"><span>{r.away}</span><b className="num">{h.away}</b></div>
      </div>
      {!h.games.length && <p className="muted">{t('noH2h')}</p>}
      {h.games.map(g => (
        <div key={`${g.date}${g.home}`} className="card line">
          <small className="num">{date(g.date, { day: 'numeric', month: 'short', year: '2-digit' })}</small>
          <span>{g.home} <b className="num">{g.score}</b> {g.away}</span>
        </div>
      ))}
    </>
  );
}

const TABS = { summary: Summary, markets: Markets, form: Form, h2h: H2H };

export default function MatchDetailModal({ leagueId, leagueName, league, leagueLoading = false, match, onClose }) {
  const { t, date } = useI18n();
  const ref = useRef(null);
  const body = useRef(null);
  const [tab, setTab] = useState('summary');
  const { report, loading } = useReport(leagueId, league, match);

  useEffect(() => {
    const dialog = ref.current;
    if (match && !dialog.open) { setTab('summary'); dialog.showModal(); }
    if (!match && dialog.open) dialog.close();
  }, [match]);

  const Body = TABS[tab];
  return (
    <dialog ref={ref} className="dialog" onClose={onClose} aria-labelledby="detail-title"
      onClick={e => e.target === e.currentTarget && onClose()}>
      {match && (
        <div className="dialog-inner">
          <div className="dialog-head">
            <div className="row">
              <span className="muted num">{match.date ? date(match.date, { day: 'numeric', month: 'short', year: 'numeric' }) : leagueName}
                {report?.actual && <> · {t('actual')} <b>{report.actual}</b></>}</span>
              <button type="button" className="icon-button square" onClick={onClose} aria-label={t('close')}><Close /></button>
            </div>
            <h2 id="detail-title" className="versus">
              <span><Crest {...teamInfo(league, match.home)} />{match.home}</span>
              <small>vs</small>
              <span><Crest {...teamInfo(league, match.away)} />{match.away}</span>
            </h2>
            <Segmented items={Object.keys(TABS).map(id => [id, t(id)])} value={tab}
              onChange={id => { setTab(id); body.current.scrollTop = 0; }} />
          </div>
          <div className="dialog-body" ref={body}>
            {report ? <Body key={`${match.home}${match.away}${match.date}`} r={report} />
              : <EmptyState icon={<Microscope size={28} />} title={t(loading || leagueLoading ? 'loading' : 'error')} />}
          </div>
        </div>
      )}
    </dialog>
  );
}
