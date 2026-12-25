/**
 * Data contract. Hakuna data ya mfano: kila kitu huanza tupu na kujazwa kutoka JSON/API.
 *
 * @typedef {Object} MatchItem
 * @property {string} id
 * @property {string} kickoffLabel
 * @property {string} homeCode
 * @property {string} homeName
 * @property {string} homeColor
 * @property {string|null} homeLogo
 * @property {string} awayCode
 * @property {string} awayName
 * @property {string} awayColor
 * @property {string|null} awayLogo
 * @property {string} scoreLabel
 * @property {{home: number, draw: number, away: number}} probs
 * @property {{category: string, label: string, confidence: number} | null} market
 * @property {number} page
 *
 * @typedef {Object} MetaInfo
 * @property {string} league
 * @property {string} updatedAt
 * @property {string} latestResult
 * @property {string} sourceNote
 * @property {string} disclaimer
 * @property {boolean} matchday
 * @property {boolean} openligadb
 *
 * @typedef {Object} AccuracyRecord
 * @property {string} id
 * @property {string} fixtureLabel
 * @property {string} marketLabel
 * @property {number} predictedPct
 * @property {'hit' | 'miss' | 'pending'} outcome
 */

/** @type {{updated: string|null, leagues: Array<{id: string, country: string, name: string, region: string}>}} */
export const EMPTY_INDEX = { updated: null, leagues: [] };

export const EMPTY_LEAGUE = {
  upcoming: [],
  results: [],
  teams: [],
  topScorers: [],
  codes: {},
  colors: {},
  logos: {},
  latest: null,
  updated: null,
  dataSources: [],
  unavailableReason: null,
  backtest: {
    rows: [], count: 0, accuracy: null, marketAccuracy: null, homeBaseline: null, exact: null, categories: {},
  },
};
