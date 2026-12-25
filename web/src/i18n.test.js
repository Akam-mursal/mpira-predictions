import assert from 'node:assert/strict';
import test from 'node:test';
import { translator } from './i18n.js';

test('translations and market labels remain English regardless of a legacy language value', () => {
  const { t, marketLabel, option, date } = translator('sw');
  assert.equal(t('upcoming'), 'Upcoming');
  assert.equal(t('analyse'), 'Analyse');
  assert.equal(marketLabel('goals', 'o2.5'), 'Total goals: Over 2.5');
  assert.equal(option('yes'), 'Yes');
  assert.equal(date('2026-12-25T12:00:00Z', { day: 'numeric', month: 'long', timeZone: 'UTC' }), '25 December');
});
