import { useEffect, useRef, useState } from 'react';
import { useI18n } from './i18n.js';
import { Close, Down } from './icons.jsx';

export default function RolloverTracker() {
  const { t } = useI18n();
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
          <small>{t('realOddsUnavailable')}</small>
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
          </div>
        </div>
      </dialog>
    </>
  );
}
