import { useI18n } from './i18n.js';

export default function LeagueTopScorers({ scorers }) {
  const { t } = useI18n();
  if (!scorers?.length) return null;
  return (
    <div className="card league-scorers">
      <div className="row"><strong>{t('leagueTopScorers')}</strong></div>
      <div className="league-scorers-list">
        {scorers.slice(0, 6).map((scorer, index) => (
          <div className="league-scorer" key={`${scorer.player}|${scorer.team}`}>
            <span className="num">{index + 1}</span>
            <span><b>{scorer.player}</b><small>{scorer.team}</small></span>
            <b className="num">{scorer.goals}</b>
          </div>
        ))}
      </div>
    </div>
  );
}
