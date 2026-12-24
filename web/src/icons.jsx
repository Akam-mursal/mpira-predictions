const Icon = ({ size = 18, children, ...props }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"
    strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false" {...props}>{children}</svg>
);

export const Emblem = ({ size = 34 }) => (
  <svg width={size} height={size} viewBox="0 0 32 32" fill="none" aria-hidden="true">
    <path d="M16 2 28 7v9c0 7-5 12-12 14C9 28 4 23 4 16V7Z" fill="var(--surface-elevated)" stroke="var(--accent)" strokeWidth="1.8" />
    <path d="M10 22 16 9l6 13M12.6 18h6.8" stroke="var(--accent-bright)" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

export const Shield = p => <Icon {...p}><path d="M12 3 20 6v6c0 5-3.5 8-8 9-4.500-1-8-4-8-9V6Z" /><path d="m9 12 2 2 4-4" /></Icon>;
export const Globe = p => <Icon {...p}><circle cx="12" cy="12" r="9" /><path d="M3 12h18M12 3c3 3.2 3 14.800 0 18M12 3c-3 3.200-3 14.800 0 18" /></Icon>;
export const Sun = p => <Icon {...p}><circle cx="12" cy="12" r="4" /><path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.500 1.500M17.500 17.500 19 19M19 5l-1.500 1.500M6.500 17.500 5 19" /></Icon>;
export const Moon = p => <Icon {...p}><path d="M20 14.500A8.500 8.500 0 0 1 9.500 4a8.500 8.500 0 1 0 10.500 10.500Z" /></Icon>;
export const Calendar = p => <Icon {...p}><rect x="3" y="5" width="18" height="16" rx="3" /><path d="M3 10h18M8 3v4M16 3v4" /></Icon>;
export const Chart = p => <Icon {...p}><path d="M4 4v16h16M8 16v-4M12 16V8M16 16v-6" /></Icon>;
export const Microscope = p => <Icon {...p}><path d="m9 3 5 3-4 7-5-3ZM7 13l-1 2M12 9a6 6 0 0 1 1 11M4 20h16M8 17h6" /></Icon>;
export const Search = p => <Icon {...p}><circle cx="11" cy="11" r="7" /><path d="m20 20-4-4" /></Icon>;
export const Close = p => <Icon {...p}><path d="m6 6 12 12M18 6 6 18" /></Icon>;
export const Left = p => <Icon {...p}><path d="m15 5-7 7 7 7" /></Icon>;
export const Right = p => <Icon {...p}><path d="m9 5 7 7-7 7" /></Icon>;
export const Down = p => <Icon {...p}><path d="m6 9 6 6 6-6" /></Icon>;
export const Check = p => <Icon {...p}><path d="m5 13 4 4 10-10" /></Icon>;
export const Clock = p => <Icon {...p}><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></Icon>;
export const Swap = p => <Icon {...p}><path d="M7 4 3 8l4 4M3 8h14M17 12l4 4-4 4M21 16H7" /></Icon>;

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
