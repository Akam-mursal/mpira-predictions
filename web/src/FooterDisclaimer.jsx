import { useI18n } from './i18n.js';

/** @param {{meta: import('./types.js').MetaInfo}} props */
export default function FooterDisclaimer({ meta }) {
  const { t } = useI18n();
  return (
    <footer>
      <span className="age">{t('age')}</span>
      <span>{meta.disclaimer} <span className="wide">{t('risk')}</span></span>
      <span className="wide">{t('attribution')}: {meta.sourceNote || '–'}</span>
      {meta.matchday && <span>Fixtures: <a href="https://github.com/oladeeayo/open-matchday" target="_blank" rel="noreferrer">open-matchday</a>
        {' · '}Updated daily; kickoff times may change or differ by up to one hour.</span>}
      {meta.openligadb && <span>Results and fixtures: <a href="https://www.openligadb.de/" target="_blank" rel="noreferrer">OpenLigaDB</a>
        {' · '}<a href="https://opendatacommons.org/licenses/odbl/1-0/" target="_blank" rel="noreferrer">ODbL 1.0</a></span>}
      {meta.footballData && <span>Fixtures: <a href="https://www.football-data.org/" target="_blank" rel="noreferrer">football-data.org</a></span>}
      {meta.commonsCrests && <span>Selected crests: <a href="https://commons.wikimedia.org/" target="_blank" rel="noreferrer">Wikimedia Commons</a></span>}
      <a className="uicons-attribution" href="https://www.flaticon.com/uicons" target="_blank" rel="noreferrer">
        UIcons by Flaticon
      </a>
    </footer>
  );
}
