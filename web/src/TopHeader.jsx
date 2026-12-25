import { useI18n } from './i18n.js';
import { Down, Emblem, Globe, Moon, Sun } from './icons.jsx';
import LeagueFlag from './LeagueFlag.jsx';

export default function TopHeader({ league, onLeague, onLanguage, theme, onTheme }) {
  const { t, lang } = useI18n();
  return (
    <header className="top">
      <div className="brand">
        <Emblem />
        <h1>Akam <span>Stats</span></h1>
      </div>
      <button type="button" className="league-badge" onClick={onLeague} aria-haspopup="dialog">
        {league && <LeagueFlag country={league.country} size={18} />}
        <span>{league ? `${league.country} · ${league.name}` : t('league')}</span>
        <Down size={14} />
      </button>
      <div className="actions">
        <button type="button" className="icon-button" onClick={onLanguage} aria-label={t('language')}>
          <Globe size={17} /><span>{lang === 'sw' ? 'EN' : 'SW'}</span>
        </button>
        <button type="button" className="icon-button square" onClick={onTheme} aria-label={t('theme')} title={t('theme')}>
          {theme === 'dark' ? <Sun /> : <Moon />}
        </button>
      </div>
    </header>
  );
}
