function validTeam(team) {
  return team && typeof team.name === 'string' && team.name.trim()
    && (team.crest === null || (typeof team.crest === 'string'
      && /^https:\/\/crests\.football-data\.org\/[^?#]*(?:\?[^#]*)?$/.test(team.crest)));
}

function validMatch(match, finished) {
  return match && Number.isSafeInteger(match.id) && match.id > 0
    && Number.isFinite(Date.parse(match.utcDate)) && validTeam(match.homeTeam) && validTeam(match.awayTeam)
    && (!finished || (Number.isSafeInteger(match.homeGoals) && match.homeGoals >= 0
      && Number.isSafeInteger(match.awayGoals) && match.awayGoals >= 0));
}

function validNumber(value, signed = false) {
  return value === null || (Number.isSafeInteger(value) && (signed || value >= 0));
}

export function validFootballData(payload) {
  if (!payload || payload.source !== 'football-data.org'
      || !Number.isFinite(Date.parse(payload.updatedAt))
      || !payload.leagues || typeof payload.leagues !== 'object') return false;
  return ['PL', 'PD', 'BL1', 'SA', 'FL1'].every(code => {
    const data = payload.leagues[code];
    return data && Array.isArray(data.upcoming) && data.upcoming.every(row => validMatch(row, false))
      && Array.isArray(data.recentFinished) && data.recentFinished.every(row => validMatch(row, true))
      && (data.standings === null || (Array.isArray(data.standings) && data.standings.every(row =>
        row && validTeam(row.team) && ['position', 'playedGames', 'won', 'draw', 'lost', 'goalsFor',
          'goalsAgainst', 'goalDifference', 'points'].every(key => validNumber(row[key], key === 'goalDifference')))))
      && (data.scorers === null || (Array.isArray(data.scorers) && data.scorers.every(row =>
        row && typeof row.player === 'string' && row.player.trim() && validTeam(row.team) && validNumber(row.goals))));
  });
}
