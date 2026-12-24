import { pct, useI18n } from './i18n.js';
import { Check, Clock, Close } from './icons.jsx';

export default function RolloverTracker({ rows, summary, onOpen }) {
  const { t, dateTime, date } = useI18n();
  return (
    <div className="card rollover">
      <div className="row">
        <strong>{t('todayRollover')}</strong>
        <small className="num">
          {t('liveNow')} {summary.live} · {t('pending')} {summary.pending} · {t('win')} {summary.win} · {t('loss')} {summary.loss}
        </small>
      </div>
      {!rows.length && <small className="muted">{t('noRollover')}</small>}
      {!!rows.length && (
        <div className="rollover-list">
          {rows.slice(0, 6).map(row => (
            <button key={row.id} type="button" className="rollover-row" onClick={() => onOpen(row.home, row.away, row.date)}>
              <span>
                <b>{row.fixture}</b>
                <small className="muted">{row.market}</small>
              </span>
              <span className="num">{row.odds.toFixed(2)} · {pct(row.confidence)}</span>
              <span className={`outcome ${row.status === 'win' ? 'hit' : row.status === 'loss' ? 'miss' : row.status}`}>
                {row.status === 'win' && <Check size={13} />}
                {row.status === 'loss' && <Close size={13} />}
                {row.status === 'live' && <Clock size={13} />}
                <em>
                  {row.status === 'live' ? t('liveNow')
                    : row.status === 'pending' ? t('pending')
                      : row.status === 'win' ? t('win') : t('loss')}
                </em>
                {row.kickoff ? <small className="num">{dateTime(row.kickoff)}</small> : row.date ? <small className="num">{date(row.date)}</small> : null}
              </span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
