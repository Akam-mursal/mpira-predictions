import { useCallback, useEffect, useState } from 'react';
import { EMPTY_INDEX, EMPTY_LEAGUE } from './types.js';

const config = window.AKAM_CONFIG || { dataUrl: 'data', payload: null };
const REFRESH_MS = 5 * 60000;

async function getJson(path) {
  const response = await fetch(`${config.dataUrl}/${path}`);
  if (!response.ok) throw new Error(`${response.status} ${path}`);
  return response.json();
}

const source = config.payload
  ? {
    index: async () => config.payload.index,
    league: async id => config.payload.leagues[id],
    reports: async (id, team) => config.payload.reports?.[id]?.[team] || {},
  }
  : {
    index: () => getJson(`index.json?t=${Date.now()}`),
    league: id => getJson(`${id}.json?t=${Date.now()}`),
    reports: (id, team, version) => getJson(`${id}/${team}.json?v=${encodeURIComponent(version)}`),
  };

/** Pakia `loader` na kurudia kila baada ya dakika 5; data ya zamani hubaki ikiwa ombi limeshindwa. */
function useResource(key, loader, empty) {
  const [state, setState] = useState({ key: null, data: empty, error: false });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    if (!key) return undefined;
    let active = true;
    const load = () => loader().then(
      data => active && setState({ key, data: { ...empty, ...data }, error: false }),
      () => active && setState(old => (old.key === key && !old.error ? old : { key, data: empty, error: true })),
    );
    load();
    const timer = setInterval(load, REFRESH_MS);
    return () => { active = false; clearInterval(timer); };
  }, [key, attempt]);
  const ready = state.key === key;
  const retry = useCallback(() => { setState({ key: null, data: empty, error: false }); setAttempt(n => n + 1); }, []);
  return { data: ready ? state.data : empty, loading: Boolean(key) && !ready, error: ready && state.error, retry };
}

export const useIndex = () => useResource('index', source.index, EMPTY_INDEX);
export const useLeague = id => useResource(id, () => source.league(id), EMPTY_LEAGUE);

const cache = new Map();

/** Uchambuzi wa mechi moja: {report, loading, error}. */
export function useReport(leagueId, league, match) {
  const [state, setState] = useState({ key: null, report: null });
  const team = match ? league.teams.indexOf(match.home) : -1;
  const key = match && league.updated ? `${leagueId}/${team}/${match.away}|${match.date}/${league.updated}` : null;
  useEffect(() => {
    if (!key) return undefined;
    let active = true;
    const file = `${leagueId}/${team}/${league.updated}`;
    if (!cache.has(file)) {
      cache.set(file, source.reports(leagueId, team, league.updated).catch(error => { cache.delete(file); throw error; }));
    }
    cache.get(file).then(
      reports => active && setState({ key, report: reports[`${match.away}|${match.date}`] || null }),
      () => active && setState({ key, report: null }),
    );
    return () => { active = false; };
  }, [key]);
  const ready = state.key === key;
  return { report: ready ? state.report : null, loading: Boolean(key) && !ready, error: ready && !state.report };
}

/* ---------- rangi na adapters ---------- */

export function teamColor(name, colors) {
  const hex = colors[name];
  if (hex && /^#[0-9a-f]{6}$/i.test(hex)) {
    const [r, g, b] = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16));
    const light = (0.299 * r + 0.587 * g + 0.114 * b) / 255;
    if (light > 0.18 && light < 0.85) return hex; // nyeusi/nyeupe hazionekani kwenye mada zote
  }
  const hue = [...name].reduce((sum, c) => (sum * 31 + c.charCodeAt(0)) % 360, 7);
  return `hsl(${hue} 65% 50%)`;
}

export const teamInfo = (league, name) => ({
  name,
  code: league.codes[name] || name.slice(0, 3).toUpperCase(),
  color: teamColor(name, league.colors),
});

const isSameLocalDay = (iso, now = new Date()) => {
  const d = new Date(iso);
  return d.getFullYear() === now.getFullYear() && d.getMonth() === now.getMonth() && d.getDate() === now.getDate();
};

/** @returns {import('./types.js').MatchItem[]} */
export function toMatches(league, filter, formatKickoff) {
  const soon = Date.now() - 3 * 3600e3;
  return league.upcoming
    .filter(m => new Date(m.kickoff) > soon)
    .map(m => {
      const home = teamInfo(league, m.home);
      const away = teamInfo(league, m.away);
      const pick = m.picks[filter] || (filter === 'rollover' ? m.picks.all : null);
      const fallback = m.picks.all;
      return {
        id: m.id,
        kickoffLabel: formatKickoff(m.kickoff),
        kickoff: m.kickoff,
        homeCode: home.code, homeName: home.name, homeColor: home.color,
        awayCode: away.code, awayName: away.name, awayColor: away.color,
        scoreLabel: m.liveScore || m.predictedScore,
        probs: { home: m.probs[0], draw: m.probs[1], away: m.probs[2] },
        scorers: m.scorers || null,
        market: pick ? { category: pick.id, label: pick.label, confidence: pick.p, odds: 1 / pick.p } : null,
        allMarket: fallback ? { category: fallback.id, label: fallback.label, confidence: fallback.p, odds: 1 / fallback.p } : null,
        live: Boolean(m.live),
        status: m.status || null,
        liveScore: m.liveScore || null,
        today: isSameLocalDay(m.kickoff),
        page: 1,
      };
    });
}

/** @returns {import('./types.js').AccuracyRecord[]} */
export function toRecords(league, marketLabel) {
  return league.backtest.rows.filter(row => row.best).map(row => ({
    id: `${row.date}|${row.home}|${row.away}`,
    fixtureLabel: `${row.home} ${row.score} ${row.away}`,
    marketLabel: marketLabel(row.best.id, row.best.label),
    predictedPct: row.best.p,
    outcome: row.best.hit == null ? 'pending' : row.best.hit ? 'hit' : 'miss',
    home: row.home, away: row.away, date: row.date,
  }));
}

export function toRolloverRows(league, marketLabel) {
  const upcoming = league.upcoming
    .filter(m => isSameLocalDay(m.kickoff))
    .map(m => ({ ...m, pick: m.picks?.all }))
    .filter(m => m.pick?.p && 1 / m.pick.p >= 1.5)
    .map(m => ({
      id: `u-${m.id}`,
      fixture: `${m.home} vs ${m.away}`,
      market: marketLabel(m.pick.id, m.pick.label),
      odds: 1 / m.pick.p,
      confidence: m.pick.p,
      status: m.live ? 'live' : 'pending',
      result: null,
      kickoff: m.kickoff,
      date: '',
      home: m.home,
      away: m.away,
    }));

  const today = new Date();
  const past = league.backtest.rows
    .filter(row => {
      const day = new Date(`${row.date}T12:00:00`);
      return day.getFullYear() === today.getFullYear() && day.getMonth() === today.getMonth() && day.getDate() === today.getDate();
    })
    .filter(row => row.best?.p && 1 / row.best.p >= 1.5)
    .map(row => ({
      id: `p-${row.date}-${row.home}-${row.away}`,
      fixture: `${row.home} ${row.score} ${row.away}`,
      market: marketLabel(row.best.id, row.best.label),
      odds: 1 / row.best.p,
      confidence: row.best.p,
      status: row.best.hit ? 'win' : 'loss',
      result: row.score,
      kickoff: '',
      date: row.date,
      home: row.home,
      away: row.away,
    }));

  const rows = [...upcoming, ...past].sort((a, b) => {
    const order = { live: 0, pending: 1, win: 2, loss: 3 };
    if (order[a.status] !== order[b.status]) return order[a.status] - order[b.status];
    return String(a.kickoff || a.date).localeCompare(String(b.kickoff || b.date));
  });
  const summary = rows.reduce((acc, row) => ({ ...acc, [row.status]: acc[row.status] + 1 }), { live: 0, pending: 0, win: 0, loss: 0 });
  return { rows, summary: { ...summary, total: rows.length } };
}
