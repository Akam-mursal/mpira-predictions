import assert from 'node:assert/strict';
import test from 'node:test';
import { translator } from './i18n.js';

test('English remains the default language with localized labels and dates', () => {
  const { t, marketLabel, option, date } = translator();
  assert.equal(t('upcoming'), 'Upcoming');
  assert.equal(t('analyse'), 'Analyse');
  assert.equal(marketLabel('goals', 'o2.5'), 'Total goals: Over 2.5');
  assert.equal(option('yes'), 'Yes');
  assert.equal(date('2026-12-25T12:00:00Z', { day: 'numeric', month: 'long', timeZone: 'UTC' }), '25 December');
});

test('Kiswahili localizes navigation, market labels, and options', () => {
  const { t, marketLabel, option } = translator('sw');
  assert.equal(t('upcoming'), 'Zinazokuja');
  assert.equal(t('history'), 'Historia');
  assert.equal(marketLabel('goals', 'o2.5'), 'Jumla ya magoli: Zaidi ya 2.5');
  assert.equal(option('yes'), 'Ndiyo');
});

test('unknown language codes fall back to English', () => {
  assert.equal(translator('fr').t('upcoming'), 'Upcoming');
});
