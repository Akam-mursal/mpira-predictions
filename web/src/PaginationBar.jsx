import { useI18n } from './i18n.js';
import { Left, Right } from './icons.jsx';

/** `page` huanza na 0; bila data huonyesha 0 / 0. */
export default function PaginationBar({ page, pages, onPage }) {
  const { t } = useI18n();
  return (
    <div className="pagination">
      <button type="button" onClick={() => onPage(page - 1)} disabled={page <= 0}><Left size={15} />{t('previous')}</button>
      <span className="num" aria-live="polite">{pages ? page + 1 : 0} / {pages}</span>
      <button type="button" onClick={() => onPage(page + 1)} disabled={page >= pages - 1}>{t('next')}<Right size={15} /></button>
    </div>
  );
}
