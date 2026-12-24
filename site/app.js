const $ = id => document.getElementById(id);
const esc = v => String(v).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const pct = v => v == null ? '–' : Math.round(v * 100) + '%';
const dec = v => v == null ? '–' : v.toFixed(1);

const TEXT = {
  sw: {
    upcoming: 'Zijazo', accuracy: 'Usahihi', analyse: 'Chambua', loading: 'Inapakia…',
    error: 'Imeshindwa kupakia data. Jaribu tena.', retry: 'Jaribu tena',
    updated: 'Imesasishwa', lastResult: 'matokeo ya mwisho', none: 'Hakuna mechi zijazo kwa sasa.',
    model: 'Mfumo', bookies: 'Bookmakers', alwaysHome: 'Nyumbani kila mara', exact: 'Matokeo kamili', games: 'Mechi',
    calibration: 'Vipengele', past: 'Mechi zilizopita', said: 'ilisema', happened: 'ilitokea', hit: 'Sahihi', miss: 'Kosa',
    analyseTitle: 'Chambua mechi yoyote', homeTeam: 'Timu ya nyumbani', awayTeam: 'Timu ya ugenini', go: 'Chambua mechi',
    footer: '18+ · Makadirio ya takwimu, si uhakika. Data: football-data.co.uk, fixturedownload, ESPN.',
    summary: 'Muhtasari', markets: 'Options', form: 'Fomu', h2h: 'H2H', draw: 'Sare', best: 'Chaguo bora la mechi',
    xg: 'Magoli yanayotarajiwa', over25: 'Zaidi ya magoli 2.5', btts: 'Timu zote kufunga', pick: 'Chaguo la mfumo',
    scores: 'Matokeo yanayowezekana zaidi', vsBookies: 'Kulinganisha na bookmakers', actual: 'Matokeo halisi',
    fair: 'odds za haki', season: 'usahihi', was: 'Ilikuwa', expected: 'yanayotarajiwa',
    fairNote: 'Gusa kipengele kuona options zote. Odds za haki = 1 ÷ uwezekano.',
    played: 'mechi', points: 'pointi', goals: 'magoli', sot: 'shuti langoni', corners: 'kona', perGame: 'kwa mechi',
    homeShort: 'N', awayShort: 'U', W: 'W', D: 'S', L: 'P', noH2h: 'Hawajakutana kwenye ligi hii katika misimu 6.',
    h2hTitle: 'Misimu 6, ligi hii', close: 'Funga', yes: 'Ndiyo', no: 'Hapana', over: 'Zaidi ya', under: 'Chini ya',
    result: 'Matokeo (1X2)', double: 'Double chance', totalGoals: 'Jumla ya magoli', cornersT: 'Kona (jumla)',
    yellows: 'Kadi za njano', reds: 'Red card', pens: 'Penalti kutolewa', subs: 'Substitutions',
    theme: 'Badili mwanga', langName: 'Switch to English',
  },
  en: {
    upcoming: 'Upcoming', accuracy: 'Accuracy', analyse: 'Analyse', loading: 'Loading…',
    error: 'Could not load data. Please try again.', retry: 'Retry',
    updated: 'Updated', lastResult: 'latest result', none: 'No upcoming matches right now.',
    model: 'Our model', bookies: 'Bookmakers', alwaysHome: 'Always home', exact: 'Exact score', games: 'Matches',
    calibration: 'Markets', past: 'Past matches', said: 'predicted', happened: 'happened', hit: 'Correct', miss: 'Wrong',
    analyseTitle: 'Analyse any match', homeTeam: 'Home team', awayTeam: 'Away team', go: 'Analyse match',
    footer: '18+ · Statistical estimates, not guarantees. Data: football-data.co.uk, fixturedownload, ESPN.',
    summary: 'Summary', markets: 'Markets', form: 'Form', h2h: 'H2H', draw: 'Draw', best: 'Best pick for this match',
    xg: 'Expected goals', over25: 'Over 2.5 goals', btts: 'Both teams to score', pick: 'Model pick',
    scores: 'Most likely scores', vsBookies: 'Bookmakers comparison', actual: 'Actual result',
    fair: 'fair odds', season: 'hit rate', was: 'Actual', expected: 'expected',
    fairNote: 'Tap a market to see every option. Fair odds = 1 ÷ probability.',
    played: 'played', points: 'points', goals: 'goals', sot: 'shots on target', corners: 'corners', perGame: 'per game',
    homeShort: 'H', awayShort: 'A', W: 'W', D: 'D', L: 'L', noH2h: 'No meetings in this league in the last 6 seasons.',
    h2hTitle: 'Last 6 seasons, this league', close: 'Close', yes: 'Yes', no: 'No', over: 'Over', under: 'Under',
    result: 'Match result (1X2)', double: 'Double chance', totalGoals: 'Total goals', cornersT: 'Total corners',
    yellows: 'Yellow cards', reds: 'Red card', pens: 'Penalty awarded', subs: 'Substitutions',
    theme: 'Toggle light / dark', langName: 'Badili kwenda Kiswahili',
  },
};
const MARKET_NAME = { goals: 'totalGoals', corners: 'cornersT' };

let lang = localStorage.lang || (navigator.language.startsWith('sw') ? 'sw' : 'en');
let index, league = localStorage.league || 'E0', data, tab = 'upcoming', subTab = 'calibration', page = 0;
let match = null, matchTab = 'summary', formSide = 0, openMarkets = new Set(), failed = false;
const files = new Map();

const t = key => TEXT[lang][key];
const marketName = id => t(MARKET_NAME[id] || id);
const label = code => code === 'yes' || code === 'no' ? t(code)
  : code[0] === 'o' ? `${t('over')} ${code.slice(1)}`
  : code[0] === 'u' ? `${t('under')} ${code.slice(1)}` : code;
const locale = () => lang === 'sw' ? 'sw' : 'en-GB';
const day = (iso, options) => new Date(iso).toLocaleDateString(locale(), options);
const shortDay = iso => day(iso, { day: 'numeric', month: 'short', year: '2-digit' });

function badge(name) {
  const hue = [...name].reduce((sum, c) => (sum * 31 + c.charCodeAt(0)) % 360, 7);
  return `<span class="badge" style="background:hsl(${hue} 60% 42%)">${esc(name.slice(0, 3).toUpperCase())}</span>`;
}
const team = name => `<span class="team">${badge(name)}<span>${esc(name)}</span></span>`;
const bar = (p, names = ['1', 'X', '2']) => `<div class="bar">${p.map((v, i) =>
  `<div style="width:${v * 100}%">${esc(names[i])} ${pct(v)}</div>`).join('')}</div>`;
const segmented = (items, active) => items.map(([id, name]) =>
  `<button data-id="${id}" class="${id === active ? 'on' : ''}">${name}</button>`).join('');

async function getJson(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(response.status);
  return response.json();
}

/* ---------- orodha na kurasa (badala ya scroll ndefu) ---------- */

// idadi ya vitu vinavyotosha kwenye nafasi iliyopo
function paginate(box, items, render, itemHeight) {
  const columns = getComputedStyle(box).gridTemplateColumns.split(' ').length;
  const rows = Math.max(1, Math.floor((box.clientHeight + 6) / (itemHeight + 6)));
  const size = rows * columns;
  const pages = Math.max(1, Math.ceil(items.length / size));
  page = Math.min(page, pages - 1);
  box.innerHTML = items.slice(page * size, (page + 1) * size).map(render).join('');
  const pager = $('pager');
  pager.hidden = pages < 2;
  pager.innerHTML = `<button data-step="-1" ${page ? '' : 'disabled'}>‹</button>
    <span class="muted">${page + 1} / ${pages}</span>
    <button data-step="1" ${page < pages - 1 ? '' : 'disabled'}>›</button>`;
}

function listView(head, classes, items, render, itemHeight) {
  $('view').innerHTML = `${head}<div class="items ${classes}" id="items"></div><div class="pager" id="pager"><button>‹</button></div>`;
  paginate($('items'), items, render, itemHeight);
}

function upcomingView() {
  const soon = Date.now() - 3 * 3600e3;
  const games = data.upcoming.filter(m => new Date(m.kickoff) > soon);
  if (!games.length) { $('view').innerHTML = `<div class="card">${t('none')}</div>`; return; }
  listView('', 'matches', games, m => `
    <button class="card" data-home="${esc(m.home)}" data-away="${esc(m.away)}" data-date="">
      <div class="muted">${new Date(m.kickoff).toLocaleString(locale(), { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })}</div>
      <div class="line">${team(m.home)}<span class="score">${m.score}</span>${team(m.away)}</div>
      ${bar(m.probs)}
      <div class="tip">${m.best ? `🏆 ${marketName(m.best.id)}: <b>${label(m.best.label)}</b> ${pct(m.best.p)}` : '&nbsp;'}</div>
    </button>`, 116);
}

function accuracyView() {
  const b = data.backtest;
  const stats = [['model', b.accuracy], ['bookies', b.marketAccuracy], ['alwaysHome', b.homeBaseline], ['exact', b.exact]]
    .map(([key, value]) => `<div class="card"><b>${pct(value)}</b><span>${t(key)}</span></div>`).join('') +
    `<div class="card"><b>${b.count}</b><span>${t('games')}</span></div>`;
  const head = `<div class="stats">${stats}</div>
    <nav class="segmented" id="subTabs">${segmented([['calibration', t('calibration')], ['past', t('past')]], subTab)}</nav>`;
  if (subTab === 'calibration') {
    listView(head, 'rows two', Object.entries(b.categories), ([id, c]) => `
      <div class="card row"><span class="grow"><b>${marketName(id)}</b></span>
        <span class="muted">${t('said')} ${pct(c.said)}</span>
        <span class="${c.actual >= c.said - 0.05 ? 'good' : 'bad'}">${t('happened')} <b>${pct(c.actual)}</b></span></div>`, 36);
  } else {
    listView(head, 'rows two', b.rows, m => `
      <button class="card row" data-home="${esc(m.home)}" data-away="${esc(m.away)}" data-date="${m.date}">
        <span class="muted">${day(m.date, { day: 'numeric', month: 'short' })}</span>
        <span class="grow">${esc(m.home)} <b>${m.score}</b> ${esc(m.away)}</span>
        <span class="${m.hit ? 'good' : 'bad'}" title="${t(m.hit ? 'hit' : 'miss')}">${m.pick.replace('H', '1').replace('D', 'X').replace('A', '2')} ${m.hit ? '✔' : '✘'}</span>
      </button>`, 36);
  }
}

function analyseView() {
  const previous = [$('home')?.value, $('away')?.value];
  const options = fallback => data.teams.map(name =>
    `<option ${name === fallback ? 'selected' : ''}>${esc(name)}</option>`).join('');
  const pick = i => data.teams.includes(previous[i]) ? previous[i] : data.teams[i];
  $('view').innerHTML = `<div class="card analyse"><h2>${t('analyseTitle')}</h2>
    <label>${t('homeTeam')}<select id="home">${options(pick(0))}</select></label>
    <label>${t('awayTeam')}<select id="away">${options(pick(1))}</select></label>
    <button class="primary" id="go">${t('go')}</button></div>`;
  const check = () => { $('go').disabled = $('home').value === $('away').value; };
  $('home').onchange = $('away').onchange = check;
  $('go').onclick = () => openMatch($('home').value, $('away').value, '');
  check();
}

function render() {
  document.documentElement.lang = lang;
  $('lang').textContent = lang === 'sw' ? '🌐 EN' : '🌐 SW';
  $('lang').title = t('langName');
  $('theme').textContent = document.documentElement.dataset.theme === 'dark' ? '☀️' : '🌙';
  $('theme').title = t('theme');
  $('theme').setAttribute('aria-label', t('theme'));
  $('footer').textContent = t('footer');
  $('tabs').innerHTML = segmented([['upcoming', t('upcoming')], ['accuracy', t('accuracy')], ['analyse', t('analyse')]], tab);
  if (failed) {
    $('view').innerHTML = `<div class="card">${t('error')} <button class="pill" id="retry">${t('retry')}</button></div>`;
    $('retry').onclick = () => load();
  } else if (!data) {
    $('view').innerHTML = `<div class="card">${t('loading')}</div>`;
  } else {
    $('status').innerHTML = `<i></i>${t('updated')} ${new Date(data.updated).toLocaleString(locale(), { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })} · ${t('lastResult')} ${day(data.lastResult, { day: 'numeric', month: 'short' })}`;
    ({ upcoming: upcomingView, accuracy: accuracyView, analyse: analyseView })[tab]();
  }
  if ($('detail').open) renderMatch();
}

/* ---------- uchambuzi wa mechi moja ---------- */

function stars(p) {
  const n = p >= 0.75 ? 5 : p >= 0.68 ? 4 : p >= 0.6 ? 3 : p >= 0.52 ? 2 : 1;
  return `<span class="stars">${'★'.repeat(n)}${'☆'.repeat(5 - n)}</span>`;
}

function summaryTab(r) {
  const p = r.prediction, names = [r.home, t('draw'), r.away];
  const pick = p.probs.indexOf(Math.max(...p.probs));
  return `${r.best ? `<div class="card best"><div class="muted">🏆 ${t('best')}</div>
      <b>${marketName(r.best.id)}: ${label(r.best.label)}</b> ${pct(r.best.p)} ${stars(r.best.p)}</div>` : ''}
    <div class="card">${bar(p.probs, ['1', 'X', '2'])}<div class="muted">${t('pick')}: <b>${esc(names[pick])}</b></div>
      ${r.market ? `<div class="muted" style="margin-top:6px">${t('vsBookies')}</div>${bar(r.market)}` : ''}</div>
    <div class="kpis">
      <div class="card"><span class="muted">${t('xg')}</span><b>${p.xg[0].toFixed(2)} – ${p.xg[1].toFixed(2)}</b></div>
      <div class="card"><span class="muted">${t('over25')}</span><b>${pct(p.over25)}</b></div>
      <div class="card"><span class="muted">${t('btts')}</span><b>${pct(p.btts)}</b></div>
      <div class="card"><span class="muted">H2H</span><b>${r.h2h.home} – ${r.h2h.draw} – ${r.h2h.away}</b></div>
    </div>
    <div class="card"><div class="muted">${t('scores')}</div>
      <div class="chips">${p.scores.map(s => `<span class="chip"><b>${s.score}</b> ${pct(s.p)}</span>`).join('')}</div></div>`;
}

function marketsTab(r) {
  const cards = r.categories.map(c => {
    const open = openMarkets.has(c.id);
    const [total, home, away] = c.expected;
    return `<button class="card market" data-market="${c.id}" aria-expanded="${open}">
      <div class="line"><span class="muted">${marketName(c.id)}</span>${stars(c.pick.p)}</div>
      <div class="line"><strong>${label(c.pick.label)} · ${pct(c.pick.p)}</strong>
        <span class="muted">${t('fair')} ${(1 / c.pick.p).toFixed(2)}${c.history ? ` · ${t('season')} ${pct(c.history.actual)}` : ''}</span></div>
      ${c.hit == null ? '' : `<div class="${c.hit ? 'good' : 'bad'}">${c.hit ? '✔' : '✘'} ${t('was')}: ${label(String(c.actual))}</div>`}
      ${open ? `<div class="options">${total == null ? '' : `<div class="muted">${t('expected')}: ${total.toFixed(1)}${home == null ? '' : ` (${home.toFixed(1)} – ${away.toFixed(1)})`}</div>`}
        <div class="chips">${c.options.map(o => `<span class="chip">${label(o.label)} <b>${pct(o.p)}</b></span>`).join('')}</div></div>` : ''}
    </button>`;
  });
  return `<div class="markets">${cards.join('')}</div><div class="muted">${t('fairNote')}</div>`;
}

function formTab(r) {
  const name = [r.home, r.away][formSide], s = [r.homeTeam, r.awayTeam][formSide];
  return `<nav class="segmented" data-side>${segmented([['0', esc(r.home)], ['1', esc(r.away)]], String(formSide))}</nav>
    <div class="card muted"><b>${esc(name)}</b> · ${t('played')} ${s.played} · ${t('points')} ${s.points} · ${t('goals')} ${s.gf}-${s.ga}<br>
      ${t('sot')} ${dec(s.shotsOnTarget)} ${t('perGame')} · ${t('corners')} ${dec(s.corners)} ${t('perGame')}</div>
    ${s.form.map(f => `<div class="card row"><span class="muted">${shortDay(f.date)}</span>
      <span class="grow">${esc(f.opponent)} <span class="muted">(${t(f.venue === 'H' ? 'homeShort' : 'awayShort')})</span></span>
      <b>${f.score}</b><b class="${{ W: 'good', D: 'warn', L: 'bad' }[f.result]}">${t(f.result)}</b></div>`).join('')}`;
}

function h2hTab(r) {
  const h = r.h2h;
  return `<div class="kpis" style="grid-template-columns:repeat(3,1fr)">
      <div class="card"><b>${h.home}</b><span class="muted">${esc(r.home)}</span></div>
      <div class="card"><b>${h.draw}</b><span class="muted">${t('draw')}</span></div>
      <div class="card"><b>${h.away}</b><span class="muted">${esc(r.away)}</span></div></div>
    <div class="muted">${t('h2hTitle')}</div>
    ${h.games.length ? h.games.map(g => `<div class="card row"><span class="muted">${shortDay(g.date)}</span>
      <span class="grow">${esc(g.home)} <b>${g.score}</b> ${esc(g.away)}</span></div>`).join('') : `<div class="card">${t('noH2h')}</div>`}`;
}

function renderMatch() {
  const r = match.report;
  $('detailHead').innerHTML = `<div class="line"><span class="muted">${match.date ? shortDay(match.date) : esc(index.leagues[league])}${r?.actual ? ` · ${t('actual')} <b>${r.actual}</b>` : ''}</span>
      <button class="close" id="close" aria-label="${t('close')}">✕</button></div>
    <div class="line">${team(match.home)}<span class="muted">vs</span>${team(match.away)}</div>`;
  $('close').onclick = () => $('detail').close();
  $('detailTabs').innerHTML = segmented(['summary', 'markets', 'form', 'h2h'].map(id => [id, t(id)]), matchTab);
  $('detailBody').innerHTML = r ? { summary: summaryTab, markets: marketsTab, form: formTab, h2h: h2hTab }[matchTab](r)
    : `<div class="card">${t(match.error ? 'error' : 'loading')}</div>`;
}

async function openMatch(home, away, date) {
  const current = match = { home, away, date };
  matchTab = 'summary';
  formSide = 0;
  openMarkets = new Set();
  renderMatch();
  $('detail').showModal();
  history.pushState({ match: true }, '');
  try {
    const url = `data/${league}/${data.teams.indexOf(home)}.json?v=${encodeURIComponent(data.updated)}`;
    if (!files.has(url)) files.set(url, await getJson(url));
    current.report = files.get(url)[`${away}|${date}`];
    current.error = !current.report;
  } catch {
    current.error = true;
  }
  if (match === current) renderMatch();
}

/* ---------- matukio ---------- */

async function load() {
  const wanted = league;
  try {
    index ||= await getJson('data/index.json');
    if (!index.leagues[league]) league = Object.keys(index.leagues)[0];
    $('league').innerHTML = Object.entries(index.leagues).map(([k, v]) => `<option value="${k}">${esc(v)}</option>`).join('');
    $('league').value = league;
    const fresh = await getJson(`data/${league}.json?t=${Date.now()}`);
    if (wanted !== league) return;
    const changed = fresh.updated !== data?.updated || failed;
    data = fresh;
    failed = false;
    // usimkatize mtumiaji anayechagua timu
    if (changed && !(tab === 'analyse' && $('home'))) render();
  } catch {
    if (wanted === league && !data) { failed = true; render(); }
  }
}

$('league').onchange = () => {
  league = localStorage.league = $('league').value;
  data = null;
  page = 0;
  $('status').textContent = '';
  render();
  load();
};
$('tabs').onclick = e => {
  const id = e.target.dataset.id;
  if (id) { tab = id; page = 0; render(); }
};
$('view').onclick = e => {
  const sub = e.target.closest('#subTabs button'), step = e.target.closest('[data-step]'), item = e.target.closest('[data-home]');
  if (sub) { subTab = sub.dataset.id; page = 0; render(); }
  else if (step) { page += Number(step.dataset.step); render(); }
  else if (item) openMatch(item.dataset.home, item.dataset.away, item.dataset.date);
};
$('detailTabs').onclick = e => {
  if (e.target.dataset.id) { matchTab = e.target.dataset.id; renderMatch(); }
};
$('detailBody').onclick = e => {
  const side = e.target.closest('[data-side] button'), market = e.target.closest('[data-market]');
  if (side) formSide = Number(side.dataset.id);
  else if (market) {
    const id = market.dataset.market;
    if (!openMarkets.delete(id)) openMarkets.add(id);
  } else return;
  const scroll = $('detailBody').scrollTop;
  renderMatch();
  $('detailBody').scrollTop = scroll;
};
// kitufe cha "back" cha simu kifunge uchambuzi, si kuondoka kwenye website
$('detail').onclose = () => { if (history.state?.match) history.back(); };
addEventListener('popstate', () => { if ($('detail').open) $('detail').close(); });
$('lang').onclick = () => { lang = localStorage.lang = lang === 'sw' ? 'en' : 'sw'; render(); };
$('theme').onclick = () => {
  const root = document.documentElement;
  root.dataset.theme = localStorage.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
  render();
};
let resizeTimer;
addEventListener('resize', () => {
  clearTimeout(resizeTimer);
  resizeTimer = setTimeout(() => { if (tab !== 'analyse') render(); }, 150);
});

render();
load();
setInterval(load, 5 * 60000);
