import { pct, useI18n } from './i18n.js';
import { MarketIcon } from './icons.jsx';
import { Crest, Meter } from './ui.jsx';

/** @param {{match: import('./types.js').MatchItem, onOpen: () => void}} props */
export default function MatchCard({ match, onOpen }) {
  const { t, marketName, option } = useI18n();
  const probs = [['1', match.probs.home], ['X', match.probs.draw], ['2', match.probs.away]];
  const top = Math.max(match.probs.home, match.probs.draw, match.probs.away);
  return (
    <button type="button" className="card match" onClick={onOpen}>
      <span className="match-time num">{match.kickoffLabel}</span>
      <span className="match-teams">
        <span className="side"><Crest code={match.homeCode} color={match.homeColor} /><b>{match.homeName}</b></span>
        <span className="score"><small>{t('predicted')}</small><b className="num">{match.scoreLabel || '–'}</b></span>
        <span className="side away"><Crest code={match.awayCode} color={match.awayColor} /><b>{match.awayName}</b></span>
      </span>
      <span className="match-probs">
        {probs.map(([name, value]) => (
          <span key={name} className={value === top ? 'top' : ''}>
            <span className="num">{name} · {pct(value)}</span><Meter value={value} />
          </span>
        ))}
      </span>
      {match.market ? (
        <span className="match-market">
          <MarketIcon id={match.market.category} size={14} />
          <span className="badge">{marketName(match.market.category)}: <b>{option(match.market.label)}</b></span>
          <Meter value={match.market.confidence} />
          <b className="num">{pct(match.market.confidence)}</b>
        </span>
      ) : <span className="match-market muted">{t('noMarket')}</span>}
    </button>
  );
}
