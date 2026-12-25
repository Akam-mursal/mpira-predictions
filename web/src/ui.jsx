import { useLayoutEffect, useState } from 'react';
import { pct } from './i18n.js';

/** Idadi ya kadi zinazoingia kwenye grid kulingana na vipimo vya CSS. */
export function useFit() {
  const [element, setElement] = useState(null);
  const [size, setSize] = useState(1);
  useLayoutEffect(() => {
    if (!element) return undefined;
    const measure = () => {
      const style = getComputedStyle(element);
      const columns = style.gridTemplateColumns.trim().split(/\s+/).filter(Boolean).length;
      const itemHeight = parseFloat(style.gridAutoRows);
      const gap = parseFloat(style.rowGap) || 0;
      if (!columns || !Number.isFinite(itemHeight) || itemHeight <= 0) return;
      const rows = Math.max(1, Math.floor((element.clientHeight + gap) / (itemHeight + gap)));
      const nextSize = columns * rows;
      setSize(current => current === nextSize ? current : nextSize);
    };
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(element);
    window.addEventListener('resize', measure);
    return () => {
      observer.disconnect();
      window.removeEventListener('resize', measure);
    };
  }, [element]);
  return [setElement, size];
}

export function paginate(items, page, size) {
  const pages = items.length ? Math.ceil(items.length / size) : 0;
  const current = Math.max(0, Math.min(page, pages - 1));
  return { pages, current, visible: items.slice(current * size, (current + 1) * size) };
}

export const Segmented = ({ items, value, onChange, label, className = '' }) => (
  <div className={`segmented ${className}`} role="tablist" aria-label={label}>
    {items.map(([id, content]) => (
      <button key={id} type="button" role="tab" aria-selected={id === value}
        className={id === value ? 'on' : ''} onClick={() => onChange(id)}>{content}</button>
    ))}
  </div>
);

export const EmptyState = ({ icon, title, hint, action }) => (
  <div className="empty">
    <span className="empty-icon">{icon}</span>
    <strong>{title}</strong>
    {hint && <p>{hint}</p>}
    {action}
  </div>
);

export const Meter = ({ value, color }) => (
  <span className="meter"><span style={{ width: `${(value || 0) * 100}%`, background: color }} /></span>
);

export const ProbBars = ({ values, names = ['1', 'X', '2'] }) => (
  <div className="probs">
    {values.map((v, i) => (
      <div key={names[i]} className={`prob ${v === Math.max(...values) ? 'top' : ''}`}>
        <span>{names[i]}</span><Meter value={v} /><b className="num">{pct(v)}</b>
      </div>
    ))}
  </div>
);

export function Crest({ code, color, logo, name }) {
  const [failedLogo, setFailedLogo] = useState(null);
  return (
    <span className="crest" style={{ '--team': color }}>
      {logo && failedLogo !== logo
        ? <img src={logo} alt={name ? `${name} crest` : ''} loading="lazy" decoding="async"
          referrerPolicy="no-referrer" onError={() => setFailedLogo(logo)} />
        : code}
    </span>
  );
}
