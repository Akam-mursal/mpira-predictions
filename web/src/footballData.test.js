import assert from 'node:assert/strict';
import test from 'node:test';
import { validFootballData } from './footballData.js';

function snapshot() {
  const data = { upcoming: [], recentFinished: [], standings: null, scorers: null };
  return { source: 'football-data.org', updatedAt: '2026-12-25T12:00:00Z',
    leagues: Object.fromEntries(['PL', 'PD', 'BL1', 'SA', 'FL1'].map(code => [code, { ...data }])) };
}

test('accepts unavailable optional sections and valid matches', () => {
  const data = snapshot();
  data.leagues.PL.upcoming.push({ id: 1, utcDate: '2026-12-26T12:00:00Z',
    homeTeam: { name: 'Home', crest: null }, awayTeam: { name: 'Away', crest: null } });
  assert.equal(validFootballData(data), true);
});

test('rejects malformed or untrusted public data', () => {
  const data = snapshot();
  data.leagues.PL.recentFinished = [{ id: 1, utcDate: '2026-12-26T12:00:00Z',
    homeTeam: { name: 'Home', crest: 'https://evil.example/a.png' },
    awayTeam: { name: 'Away', crest: null }, homeGoals: 1, awayGoals: 0 }];
  assert.equal(validFootballData(data), false);
  assert.equal(validFootballData({ source: 'football-data.org' }), false);
});
