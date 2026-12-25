import { useEffect, useMemo, useState } from 'react';
import { pct, useI18n } from './i18n.js';
import { MarketIcon } from './icons.jsx';
import LeagueFlag from './LeagueFlag.jsx';
import { Crest, Meter } from './ui.jsx';

/** @param {{match: import('./types.js').MatchItem, onOpen: () => void}} props */
export default function MatchCard({ match, country, onOpen }) {
  const { t, marketName, option } = useI18n();
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, []);

  const countdown = useMemo(() => {
    if (!match.kickoff) return null;
    const diff = new Date(match.kickoff).getTime() - now;
    if (diff <= 0) return null;
    const total = Math.floor(diff / 1000);
    const h = Math.floor(total / 3600);
    const m = Math.floor((total % 3600) / 60);
    const s = total % 60;
    if (h >= 24) return null;
    return `${h.toString().padStart(2, '0')}:${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
  }, [match.kickoff, now]);

  const probs = [['1', match.probs.home], ['X', match.probs.draw], ['2', match.probs.away]];
  const top = match.probs.home == null ? null : Math.max(match.probs.home, match.probs.draw, match.probs.away);
  const Tag = match.analysisAvailable ? 'button' : 'div';
  return (
    <Tag type={match.analysisAvailable ? 'button' : undefined} className="card match"
      onClick={match.analysisAvailable ? onOpen : undefined}>
      <span className="match-meta">
        <LeagueFlag country={country} size={17} />
        <span className="match-time num">
          {match.live ? `${t('liveNow')} · ${match.status || ''}` : match.kickoffLabel}
          {!match.live && countdown && <> · {t('startsIn')} {countdown}</>}
        </span>
      </span>
      <span className="match-teams">
        <span className="side"><Crest code={match.homeCode} color={match.homeColor} logo={match.homeLogo} name={match.homeName} /><b title={match.homeName}>{match.homeName}</b></span>
        <span className="score">
          <small>{match.live ? t('liveNow') : match.analysisAvailable ? t('predicted') : t('scheduled')}</small>
          <b className="num">{match.scoreLabel || '–'}</b>
        </span>
        <span className="side away"><Crest code={match.awayCode} color={match.awayColor} logo={match.awayLogo} name={match.awayName} /><b title={match.awayName}>{match.awayName}</b></span>
      </span>
      {match.scorers && (
        <span className="scorer-row">
          <small title={`${t('topScorer')}: ${match.scorers.home?.player || '–'} (${match.scorers.home?.goals ?? 0})`}>
            {t('topScorer')}: <b>{match.scorers.home?.player || '–'}</b> ({match.scorers.home?.goals ?? 0})
          </small>
          <small title={`${match.scorers.away?.player || '–'} (${match.scorers.away?.goals ?? 0})`}>
            <b>{match.scorers.away?.player || '–'}</b> ({match.scorers.away?.goals ?? 0})
          </small>
        </span>
      )}
      <span className="match-probs">
        {probs.map(([name, value]) => (
          <span key={name} className={top != null && value === top ? 'top' : ''}>
            <span className="num">{name} · {pct(value)}</span><Meter value={value} />
          </span>
        ))}
      </span>
      {match.market ? (
        <span className="match-market">
          <MarketIcon id={match.market.category} size={14} />
          <span className="badge" title={`${marketName(match.market.category)}: ${option(match.market.label)} · ${t('modelFairOdds')} ${match.market.odds.toFixed(2)}`}>
            {marketName(match.market.category)}: <b>{option(match.market.label)}</b> · <b className="num">{t('modelFairShort')} {match.market.odds.toFixed(2)}</b>
          </span>
          <Meter value={match.market.confidence} />
          <b className="num">{pct(match.market.confidence)}</b>
        </span>
      ) : <span className="match-market muted">{t('noMarket')}</span>}
    </Tag>
  );
}
