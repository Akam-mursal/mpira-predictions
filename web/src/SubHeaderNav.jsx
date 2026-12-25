import { useI18n } from './i18n.js';
import { Calendar, Chart, Clock, Microscope } from './icons.jsx';
import { Segmented } from './ui.jsx';

export default function SubHeaderNav({ tab, onTab, meta }) {
  const { t } = useI18n();
  const tabs = [['upcoming', Calendar], ['accuracy', Chart], ['analyse', Microscope], ['history', Clock], ['footballData', Chart]]
    .map(([id, Icon]) => [id, <><Icon size={16} />{t(id)}</>]);
  return (
    <nav className="subheader">
      <Segmented items={tabs} value={tab} onChange={onTab} className="tabs" />
      <p className="meta">
        {meta.updatedAt ? (
          <>
            <span><i className="live" />{t('updated')} <b className="num">{meta.updatedAt}</b></span>
            <span>{t('latestResult')}: <b className="num">{meta.latestResult || '–'}</b></span>
            <span className="source-meta">{t('source')}: {meta.sourceNote}</span>
          </>
        ) : <span>{t('noMeta')}</span>}
      </p>
    </nav>
  );
}
