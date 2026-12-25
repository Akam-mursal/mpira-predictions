import assert from 'node:assert/strict';
import test from 'node:test';

globalThis.window = { AKAM_CONFIG: { dataUrl: 'data', payload: null } };
const { toMatches } = await import('./data.js');

test('expired source snapshots do not appear in upcoming matches', () => {
  const future = new Date(Date.now() + 3600000).toISOString();
  const past = new Date(Date.now() - 3600000).toISOString();
  const match = { id: '1', kickoff: future, home: 'Home', away: 'Away',
    picks: {}, probs: [0.4, 0.3, 0.3] };
  const league = { upcoming: [{ ...match, validUntil: past }, { ...match, id: '2', validUntil: future }],
    codes: {}, colors: {}, logos: {} };
  assert.deepEqual(toMatches(league, 'all', value => value).map(row => row.id), ['2']);
});

test('fixture without sufficient model data remains visible without an analysis link', () => {
  const future = new Date(Date.now() + 3600000).toISOString();
  const league = { upcoming: [{ id: '1', kickoff: future, home: 'Home', away: 'Away',
    picks: {}, probs: [null, null, null], analysisAvailable: false }], codes: {}, colors: {}, logos: {} };
  const [fixture] = toMatches(league, 'all', value => value);
  assert.equal(fixture.analysisAvailable, false);
  assert.equal(fixture.market, null);
  assert.equal(fixture.probs.home, null);
});
