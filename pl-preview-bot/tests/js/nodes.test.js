// Testy węzłów n8n (build_prompt, validate, alert) – uruchamianie: node --test tests/js/
const { test } = require('node:test');
const assert = require('node:assert');
const { load, run } = require('./helpers');

const fixture = { id: 1, match_date: '2026-12-08', home_team: 'Arsenal', away_team: 'Chelsea' };
const stats = { form: [
  { team: 'Arsenal', played: 5, wins: 1, draws: 1, losses: 3, goals_for: 7, goals_against: 13 },
  { team: 'Chelsea', played: 5, wins: 2, draws: 2, losses: 1, goals_for: 9, goals_against: 6 }],
  h2h: { n: 10, home_team_wins: 5, draws: 3, away_team_wins: 2 } };

const text = 'Arsenal podejmuje Chelsea w meczu, w którym gospodarze mają za sobą słabszy okres: tylko jedna wygrana w ostatnich pięciu spotkaniach i bilans bramek 7:13. Goście są w lepszej dyspozycji, ale bezpośrednie pojedynki z ostatnich lat przemawiają za Arsenalem (5 zwycięstw w 10 meczach). Spodziewamy się wyrównanego, walczonego spotkania.';
const reply = content => ({ choices: [{ message: { role: 'assistant', content } }] }); // format odpowiedzi Groq
const ok = reply(JSON.stringify({ preview: text, predicted_result: 'H', confidence: 'medium', echo: { home_wins_last5: 1, away_wins_last5: 2, h2h_matches: 10 } }));
const bad = reply('```json\n' + JSON.stringify({ preview: text + ' Trener Arteta ...', predicted_result: 'H', confidence: 'high', echo: { home_wins_last5: 2, away_wins_last5: 2, h2h_matches: 10 } }) + '\n```');
const garbage = reply('Oto zapowiedź: ...');

const buildPrompt = (fx, input) => run(load('build_prompt.js'), { 'Pętla po meczach': fx }, input);
const validate = (ctx, input) => run(load('validate.js'), { 'Zbuduj prompt': ctx }, input);
const alert = input => run(load('alert.js'), { 'Pętla po meczach': fixture }, input);

// Wspólne dane pośrednie (deterministyczne, liczone raz).
const ctx = buildPrompt(fixture, stats);
const badResult = validate(ctx, bad);

test('build_prompt: prompt zawiera "Arsenal (dom) vs Chelsea" i attempt === 0', () => {
  assert.ok(ctx.prompt.includes('Arsenal (dom) vs Chelsea'));
  assert.strictEqual(ctx.attempt, 0);
});

test('build_prompt: nieznana drużyna -> błąd "Brak danych"', () => {
  assert.throws(() => buildPrompt({ ...fixture, home_team: 'Luton' }, stats), /Brak danych/);
});

test('validate: poprawna odpowiedź -> valid', () => {
  const v = validate(ctx, ok);
  assert.ok(v.valid, JSON.stringify(v.errors));
});

test('validate: zła odpowiedź -> !valid i dokładnie 2 błędy', () => {
  assert.strictEqual(badResult.valid, false);
  assert.strictEqual(badResult.errors.length, 2, JSON.stringify(badResult.errors));
});

test('validate: śmieciowa odpowiedź -> !valid', () => {
  assert.ok(!validate(ctx, garbage).valid);
});

test('validate: pusta odpowiedź (np. ucięta przez limit tokenów) -> !valid, bez wyjątku', () => {
  assert.ok(!validate(ctx, reply('')).valid);
  assert.ok(!validate(ctx, {}).valid);
});

test('build_prompt (retry): attempt === 1 i "POPRZEDNIA ODPOWIEDŹ ODRZUCONA"', () => {
  const retry = buildPrompt(fixture, badResult);
  assert.strictEqual(retry.attempt, 1);
  assert.ok(retry.prompt.includes('POPRZEDNIA ODPOWIEDŹ ODRZUCONA'));
});

test('alert: walidacja nieudana po 3 próbach -> tekst z nazwami drużyn', () => {
  const a = alert({ ...badResult, attempt: 2 });
  assert.strictEqual(typeof a.text, 'string');
  assert.ok(a.text.length > 0);
  assert.ok(a.text.includes('Arsenal'));
  assert.ok(a.text.includes('Chelsea'));
});

test('alert: błąd HTTP 401 -> tekst z nazwami drużyn i kodem 401', () => {
  const a = alert({ error: { message: 'HTTP 401 Invalid API Key' } });
  assert.strictEqual(typeof a.text, 'string');
  assert.ok(a.text.length > 0);
  assert.ok(a.text.includes('Arsenal'));
  assert.ok(a.text.includes('Chelsea'));
  assert.ok(a.text.includes('401'));
});
