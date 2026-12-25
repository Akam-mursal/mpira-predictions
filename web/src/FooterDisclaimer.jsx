import { useI18n } from './i18n.js';

/** @param {{meta: import('./types.js').MetaInfo}} props */
export default function FooterDisclaimer({ meta }) {
  const { t } = useI18n();
  return (
    <footer>
      <span className="age">{t('age')}</span>
      <span>{meta.disclaimer} <span className="wide">{t('risk')}</span></span>
      <span className="wide">{t('attribution')}: {meta.sourceNote || '–'}</span>
      <a className="uicons-attribution" href="https://www.flaticon.com/uicons" target="_blank" rel="noreferrer">
        UIcons by Flaticon
      </a>
    </footer>
  );
}
