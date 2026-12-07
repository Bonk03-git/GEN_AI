const fs = require('fs'); const assert = require('assert');
const load = f => fs.readFileSync(`n8n/nodes/${f}`, 'utf8');
const run = (code, nodes, input) => {
  const $ = name => ({ first: () => ({ json: nodes[name] }) });
  const fn = new Function('$', '$input', code.replace(/^const DEMO_BREAK/m, 'var DEMO_BREAK'));
  return fn($, { first: () => ({ json: input }) })[0].json;
};
const fixture = { id: 1, match_date: '2026-12-08', home_team: 'Arsenal', away_team: 'Chelsea' };
const stats = { form: [
  { team: 'Arsenal', played: 5, wins: 1, draws: 1, losses: 3, goals_for: 7, goals_against: 13 },
  { team: 'Chelsea', played: 5, wins: 2, draws: 2, losses: 1, goals_for: 9, goals_against: 6 }],
  h2h: { n: 10, home_team_wins: 5, draws: 3, away_team_wins: 2 } };

// 1. prompt
const ctx = run(load('build_prompt.js'), { 'Pętla po meczach': fixture }, stats);
assert(ctx.prompt.includes('Arsenal (dom) vs Chelsea') && ctx.attempt === 0);
// brak danych -> błąd
assert.throws(() => run(load('build_prompt.js'), { 'Pętla po meczach': { ...fixture, home_team: 'Luton' } }, stats), /Brak danych/);

const text = 'Arsenal podejmuje Chelsea w meczu, w którym gospodarze mają za sobą słabszy okres: tylko jedna wygrana w ostatnich pięciu spotkaniach i bilans bramek 7:13. Goście są w lepszej dyspozycji, ale bezpośrednie pojedynki z ostatnich lat przemawiają za Arsenalem (5 zwycięstw w 10 meczach). Spodziewamy się wyrównanego, walczonego spotkania.';
const ok = { content: [{ text: JSON.stringify({ preview: text, predicted_result: 'H', confidence: 'medium', echo: { home_wins_last5: 1, away_wins_last5: 2, h2h_matches: 10 } }) }] };
const bad = { content: [{ text: '```json\n' + JSON.stringify({ preview: text + ' Trener Arteta ...', predicted_result: 'H', confidence: 'high', echo: { home_wins_last5: 2, away_wins_last5: 2, h2h_matches: 10 } }) + '\n```' }] };
const garbage = { content: [{ text: 'Oto zapowiedź: ...' }] };

let v = run(load('validate.js'), { 'Zbuduj prompt': ctx }, ok);
assert(v.valid, v.errors); console.log('poprawna odpowiedź -> valid');
v = run(load('validate.js'), { 'Zbuduj prompt': ctx }, bad);
assert(!v.valid && v.errors.length === 2, v.errors); console.log('zła odpowiedź ->', v.errors);
assert(!run(load('validate.js'), { 'Zbuduj prompt': ctx }, garbage).valid);
// 2. ponowienie
const retry = run(load('build_prompt.js'), { 'Pętla po meczach': fixture }, v);
assert(retry.attempt === 1 && retry.prompt.includes('POPRZEDNIA ODPOWIEDŹ ODRZUCONA')); console.log('retry ok, attempt =', retry.attempt);
// 3. alerty
let a = run(load('alert.js'), { 'Pętla po meczach': fixture }, { ...v, attempt: 2 });
console.log(a.text);
a = run(load('alert.js'), { 'Pętla po meczach': fixture }, { error: { message: 'HTTP 401 invalid x-api-key' } });
console.log(a.text);
console.log('WSZYSTKO OK');
