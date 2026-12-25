import { useEffect, useRef, useState } from 'react';
import { useI18n } from './i18n.js';
import { Close, Search, Shield } from './icons.jsx';
import LeagueFlag from './LeagueFlag.jsx';
import { EmptyState } from './ui.jsx';

const REGIONS = ['europe', 'americas', 'asia', 'africa'];

export default function LeaguePicker({ open, leagues, value, onSelect, onClose }) {
  const { t } = useI18n();
  const ref = useRef(null);
  const [query, setQuery] = useState('');
  useEffect(() => {
    const dialog = ref.current;
    if (open && !dialog.open) { setQuery(''); dialog.showModal(); }
    if (!open && dialog.open) dialog.close();
  }, [open]);

  const wanted = query.trim().toLowerCase();
  const found = leagues.filter(l => `${l.country} ${l.name}`.toLowerCase().includes(wanted));

  return (
    <dialog ref={ref} className="dialog picker" onClose={onClose} aria-label={t('chooseLeague')}
      onClick={e => e.target === e.currentTarget && onClose()}>
      <div className="dialog-inner">
        <div className="dialog-head">
          <div className="row">
            <h2>{t('chooseLeague')}</h2>
            <button type="button" className="icon-button square" onClick={onClose} aria-label={t('close')}><Close /></button>
          </div>
          <label className="search">
            <Search size={16} />
            <input type="search" value={query} onChange={e => setQuery(e.target.value)} placeholder={t('searchLeague')} />
          </label>
        </div>
        <div className="dialog-body">
          {!found.length && <EmptyState icon={<Shield size={26} />} title={t('noMeta')} />}
          {REGIONS.map(region => {
            const items = found.filter(l => l.region === region);
            return items.length > 0 && (
              <section key={region}>
                <h3>{t(region)}</h3>
                <div className="league-grid">
                  {items.map(l => (
                    <button key={l.id} type="button" className={`league-option ${l.id === value ? 'on' : ''}`}
                      onClick={() => onSelect(l.id)}>
                      <small className="league-option-country"><LeagueFlag country={l.country} size={16} />{l.country}</small>
                      <b>{l.name}</b>
                    </button>
                  ))}
                </div>
              </section>
            );
          })}
        </div>
      </div>
    </dialog>
  );
}
