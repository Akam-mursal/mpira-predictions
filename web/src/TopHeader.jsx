import { useI18n } from './i18n.js';
import { Down, Emblem, Moon, Sun } from './icons.jsx';
import LeagueFlag from './LeagueFlag.jsx';

export default function TopHeader({ league, onLeague, theme, language, onLanguage, onTheme }) {
  const { t } = useI18n();
  return (
    <header className="top">
      <div className="brand">
        <Emblem />
        <div className="brand-copy">
          <h1>AKAM <span>STATS PRO</span></h1>
          <small>{t('brandSubtitle')} <span>·</span> {t('brandSlogan')}</small>
        </div>
      </div>
      <button type="button" className="league-badge" onClick={onLeague} aria-haspopup="dialog">
        {league && <LeagueFlag country={league.country} size={18} />}
        <span>{league ? `${league.country} · ${league.name}` : t('league')}</span>
        <Down size={14} />
      </button>
      <div className="actions">
        <label className="language-control">
          <span className="sr-only">{t('language')}</span>
          <select value={language} onChange={event => onLanguage(event.target.value)} aria-label={t('language')}>
            <option value="en">{t('english')}</option>
            <option value="sw">{t('swahili')}</option>
          </select>
        </label>
        <button type="button" className="icon-button square" onClick={onTheme} aria-label={t('theme')} title={t('theme')}>
          {theme === 'dark' ? <Sun /> : <Moon />}
        </button>
      </div>
    </header>
  );
}
