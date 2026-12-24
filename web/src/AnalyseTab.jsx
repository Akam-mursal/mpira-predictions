import { useState } from 'react';
import { useI18n } from './i18n.js';
import { Microscope, Swap } from './icons.jsx';
import { teamInfo, useReport } from './data.js';
import { Crest, EmptyState } from './ui.jsx';

const share = (a, b) => (a + b > 0 ? a / (a + b) : 0);

function Compare({ label, home, away, format = v => v }) {
  if (home == null || away == null) return null;
  return (
    <div className="compare">
      <b className="num">{format(home)}</b>
      <span className="bar left"><span style={{ width: `${share(home, away) * 100}%` }} /></span>
      <span className="compare-label">{label}</span>
      <span className="bar"><span style={{ width: `${share(away, home) * 100}%` }} /></span>
      <b className="num">{format(away)}</b>
    </div>
  );
}

export default function AnalyseTab({ leagueId, league, selection, onSelection, onOpen }) {
  const { t } = useI18n();
  const first = league.upcoming[0];
  const valid = name => league.teams.includes(name);
  const home = valid(selection.home) ? selection.home : first?.home || '';
  const away = valid(selection.away) ? selection.away : first?.away || '';
  const match = valid(home) && valid(away) && home !== away ? { home, away, date: '' } : null;
  const { report, loading, error } = useReport(leagueId, league, match);

  if (!league.teams.length) {
    return (
      <section className="panel">
        <EmptyState icon={<Microscope size={28} />} title={t('emptyAnalyse')} hint={t('emptyAnalyseHint')} />
      </section>
    );
  }

  const selector = (value, label, side) => (
    <label className="selector">
      <span>{label}</span>
      <span className="row">
        {valid(value) && <Crest {...teamInfo(league, value)} />}
        <select value={value} onChange={e => onSelection({ home, away, [side]: e.target.value })}>
          <option value="">{t('select')}</option>
          {league.teams.map(name => <option key={name}>{name}</option>)}
        </select>
      </span>
    </label>
  );

  let body = <EmptyState icon={<Microscope size={28} />} title={t('pickTwo')} />;
  if (match && loading) body = <EmptyState icon={<Microscope size={28} />} title={t('loading')} />;
  if (match && error) body = <EmptyState icon={<Microscope size={28} />} title={t('error')} />;
  if (match && report) {
    const { homeTeam: a, awayTeam: b, prediction, h2h } = report;
    const fixed = v => v.toFixed(1);
    const percent = v => `${Math.round(v * 100)}%`;
    body = (
      <>
        <div className="card compare-list">
          <Compare label={t('winProb')} home={prediction.probs[0]} away={prediction.probs[2]} format={percent} />
          <Compare label={t('xg')} home={prediction.xg[0]} away={prediction.xg[1]} format={v => v.toFixed(2)} />
          <Compare label={t('points')} home={a.points} away={b.points} />
          <Compare label={t('goalsFor')} home={a.gf} away={b.gf} />
          <Compare label={t('goalsAgainst')} home={a.ga} away={b.ga} />
          <Compare label={t('sot')} home={a.shotsOnTarget} away={b.shotsOnTarget} format={fixed} />
          <Compare label={t('cornersAvg')} home={a.corners} away={b.corners} format={fixed} />
          <Compare label={t('yellowsAvg')} home={a.yellows} away={b.yellows} format={fixed} />
          <Compare label={t('h2hWins')} home={h2h.home} away={h2h.away} />
        </div>
        <button type="button" className="primary" onClick={() => onOpen(home, away, '')}>
          <Microscope size={16} />{t('fullAnalysis')}
        </button>
      </>
    );
  }

  return (
    <section className="panel analyse">
      <div className="selectors">
        {selector(home, t('homeTeam'), 'home')}
        <button type="button" className="icon-button square" aria-label={t('swap')}
          onClick={() => onSelection({ home: away, away: home })}><Swap /></button>
        {selector(away, t('awayTeam'), 'away')}
      </div>
      {body}
    </section>
  );
}
