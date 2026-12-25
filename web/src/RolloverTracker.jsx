import { useEffect, useRef, useState } from 'react';
import { pct, useI18n } from './i18n.js';
import { Check, Clock, Close, Down } from './icons.jsx';

export default function RolloverTracker({ rows, summary, onOpen, loading = false }) {
  const { t, dateTime, date } = useI18n();
  const [open, setOpen] = useState(false);
  const dialogRef = useRef(null);
  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (open && !dialog.open) dialog.showModal();
    else if (!open && dialog.open) dialog.close();
  }, [open]);
  return (
    <>
      <button type="button" className="card rollover-toggle" aria-expanded={open}
        aria-haspopup="dialog" aria-controls="rollover-dialog" onClick={() => setOpen(true)}>
        <span>
          <strong>{t('rolloverTarget')}</strong>
          <small>{loading ? t('loading') : rows.length
            ? `${t('liveNow')} ${summary.live} · ${t('pending')} ${summary.pending} · ${t('win')} ${summary.win} · ${t('loss')} ${summary.loss}`
            : t('noRollover')}</small>
        </span>
        <Down size={16} />
      </button>
      <dialog ref={dialogRef} className="dialog rollover-dialog" id="rollover-dialog"
        aria-labelledby="rollover-title" onClose={() => setOpen(false)}>
        <div className="dialog-inner">
          <div className="dialog-head">
            <div className="row">
              <strong id="rollover-title">{t('rolloverTarget')}</strong>
              <button type="button" className="icon-button square" aria-label={t('close')}
                onClick={() => dialogRef.current?.close()}><Close size={16} /></button>
            </div>
          </div>
          <div className="dialog-body">
            <div className="card rollover-unavailable">
              <strong>{t('realOddsUnavailable')}</strong>
              <p>{t('rolloverOddsDisclosure')}</p>
              <small>{t('notGuaranteed')}</small>
            </div>
            <div className="row">
              <strong>{t('modelRolloverHeading')}</strong>
              <small className="num">
                {loading ? t('loading') : `${t('liveNow')} ${summary.live} · ${t('pending')} ${summary.pending} · ${t('win')} ${summary.win} · ${t('loss')} ${summary.loss}`}
              </small>
            </div>
            {!loading && !rows.length && <small className="muted">{t('modelRolloverEmpty')}</small>}
            {!!rows.length && (
              <div className="rollover-list">
                {rows.slice(0, 6).map(row => (
                  <button key={row.id} type="button" className="rollover-row" onClick={() => onOpen(row.home, row.away, row.date)}>
                    <span>
                      <b>{row.fixture}</b>
                      <small className="muted">{row.market}</small>
                    </span>
                    <span className="num">{t('modelFairOdds')} {row.odds.toFixed(2)} · {pct(row.confidence)}</span>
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
        </div>
      </dialog>
    </>
  );
}
