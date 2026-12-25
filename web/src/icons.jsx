const Icon = ({ size = 18, children, ...props }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"
    strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false" {...props}>{children}</svg>
);

export const UIcon = ({ name, size = 18, className = '', ...props }) => (
  <i className={`uicon fi fi-rr-${name}${className ? ` ${className}` : ''}`}
    style={{ fontSize: size }} aria-hidden="true" focusable="false" {...props} />
);

export const Emblem = () => (
  <span className="brand-emblem" aria-hidden="true">
    <svg className="brand-icon brand-trophy" viewBox="0 0 24 24" fill="none" stroke="currentColor"
      strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">
      <path d="M7 3h10v5c0 4-2 6-5 6S7 12 7 8V3ZM7 5H3v2c0 2.5 1.5 4 4.5 4M17 5h4v2c0 2.5-1.5 4-4.5 4M12 14v4M8 21h8M9 18h6" />
      <path d="m12 5 .6 1.2 1.3.2-.9.9.2 1.3-1.2-.6-1.2.6.2-1.3-.9-.9 1.3-.2Z" fill="currentColor" stroke="none" />
    </svg>
    <svg className="brand-icon brand-ball" viewBox="0 0 24 24" fill="none" stroke="currentColor"
      strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="12" r="9" />
      <path d="m12 8 3.8 2.8-1.4 4.4H9.6l-1.4-4.4L12 8ZM12 3v5M15.8 10.8l4.6-1.5M14.4 15.2 17 19.5M9.6 15.2 7 19.5M8.2 10.8 3.6 9.3" />
    </svg>
    <svg className="brand-icon brand-goal" viewBox="0 0 24 24" fill="none" stroke="currentColor"
      strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
      <path d="M3 19V5h18v14M3 9h18M3 14h18M8 5v14M16 5v14M2 19h20" />
      <circle cx="12" cy="17" r="3.1" fill="var(--surface-elevated)" />
      <path d="m12 15.5 1.3 1-.5 1.5h-1.6l-.5-1.5Z" fill="currentColor" stroke="none" />
    </svg>
  </span>
);

export const Shield = p => <UIcon name="shield-check" {...p} />;
export const Globe = p => <UIcon name="globe" {...p} />;
export const Sun = p => <UIcon name="sun" {...p} />;
export const Moon = p => <UIcon name="moon" {...p} />;
export const Calendar = p => <UIcon name="calendar" {...p} />;
export const Chart = p => <UIcon name="chart-histogram" {...p} />;
export const Microscope = p => <UIcon name="microscope" {...p} />;
export const Search = p => <UIcon name="search" {...p} />;
export const Close = p => <UIcon name="cross-small" {...p} />;
export const Left = p => <UIcon name="angle-small-left" {...p} />;
export const Right = p => <UIcon name="angle-small-right" {...p} />;
export const Down = p => <UIcon name="angle-small-down" {...p} />;
export const Check = p => <UIcon name="check" {...p} />;
export const Clock = p => <UIcon name="clock" {...p} />;
export const Swap = p => <UIcon name="exchange" {...p} />;

const MARKETS = {
  result: <><path d="M8 4h8v6a4 4 0 0 1-8 0ZM8 6H4c0 3 1.500 4.500 4 5M16 6h4c0 3-1.500 4.500-4 5M12 14v4M8 21h8M9 18h6" /></>,
  double: <><rect x="3" y="7" width="11" height="11" rx="3" /><path d="M10 4h8a3 3 0 0 1 3 3v8" /></>,
  goals: <><circle cx="12" cy="12" r="9" /><path d="m12 8 4 3-1.500 4.500h-5L8 11ZM12 3v5M16 11l4.500-1.500M14.500 15.500 17 19M9.500 15.500 7 19M8 11 3.500 9.500" /></>,
  btts: <><circle cx="8" cy="12" r="5" /><circle cx="16" cy="12" r="5" /></>,
  corners: <><path d="M6 21V3l12 4-12 4M3 21h9" /></>,
  yellows: <><rect x="6" y="4" width="12" height="16" rx="2.500" fill="#f5c84c" stroke="#f5c84c" /></>,
  reds: <><rect x="6" y="4" width="12" height="16" rx="2.500" fill="#ff5d5d" stroke="#ff5d5d" /></>,
  pens: <><circle cx="12" cy="12" r="9" /><circle cx="12" cy="12" r="4" /><circle cx="12" cy="12" r=".8" fill="currentColor" /></>,
  subs: <><path d="M8 20V5M4 9l4-4 4 4M16 4v15M12 15l4 4 4-4" /></>,
};

export const MarketIcon = ({ id, ...props }) => <Icon {...props}>{MARKETS[id === 'scoredPens' ? 'pens' : id] || MARKETS.result}</Icon>;

export const Stars = ({ p }) => {
  const n = p >= 0.75 ? 5 : p >= 0.68 ? 4 : p >= 0.6 ? 3 : p >= 0.52 ? 2 : 1;
  return (
    <span className="stars" role="img" aria-label={`${n}/5`}>
      {[1, 2, 3, 4, 5].map(i => (
        <Icon key={i} size={13} fill={i <= n ? 'currentColor' : 'none'} strokeWidth="1.5">
          <path d="m12 3 2.700 5.700 6.300.8-4.600 4.300 1.200 6.200-5.600-3.100L6.400 20l1.200-6.200L3 9.500l6.300-.8Z" />
        </Icon>
      ))}
    </span>
  );
};
