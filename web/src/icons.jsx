const Icon = ({ size = 18, children, ...props }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"
    strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false" {...props}>{children}</svg>
);

export const UIcon = ({ name, size = 18, className = '', ...props }) => (
  <i className={`uicon fi fi-rr-${name}${className ? ` ${className}` : ''}`}
    style={{ fontSize: size }} aria-hidden="true" focusable="false" {...props} />
);

export const Emblem = ({ size = 34 }) => (
  <svg width={size} height={size} viewBox="0 0 32 32" fill="none" aria-hidden="true">
    <path d="M16 2 28 7v9c0 7-5 12-12 14C9 28 4 23 4 16V7Z" fill="var(--surface-elevated)" stroke="var(--accent)" strokeWidth="1.8" />
    <path d="M10 22 16 9l6 13M12.6 18h6.8" stroke="var(--accent-bright)" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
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

export const MarketIcon = ({ id, ...props }) => <Icon {...props}>{MARKETS[id] || MARKETS.result}</Icon>;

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
