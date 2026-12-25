import { useEffect, useRef, useState } from 'react';
import { useI18n } from './i18n.js';
import { Close, Down } from './icons.jsx';

export default function LeagueTopScorers({ scorers }) {
  const { t } = useI18n();
  const [open, setOpen] = useState(false);
  const dialogRef = useRef(null);
  useEffect(() => {
    if (!scorers?.length) {
      setOpen(false);
      return;
    }
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (open && !dialog.open) dialog.showModal();
    else if (!open && dialog.open) dialog.close();
  }, [open, scorers?.length]);
  if (!scorers?.length) return null;
  return (
    <>
      <button type="button" className="card league-scorers-toggle" aria-expanded={open}
        aria-haspopup="dialog" aria-controls="league-scorers-dialog" onClick={() => setOpen(true)}>
        <strong>{t('leagueTopScorers')}</strong><Down size={16} />
      </button>
      <dialog ref={dialogRef} className="dialog scorer-dialog" id="league-scorers-dialog"
        aria-labelledby="league-scorers-title" onClose={() => setOpen(false)}>
        <div className="dialog-inner">
          <div className="dialog-head">
            <div className="row">
              <strong id="league-scorers-title">{t('leagueTopScorers')}</strong>
              <button type="button" className="icon-button square" aria-label={t('close')}
                onClick={() => dialogRef.current?.close()}><Close size={16} /></button>
            </div>
          </div>
          <div className="dialog-body">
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
        </div>
      </dialog>
    </>
  );
}
