// Filtr zakazanych tematów w validate.js - całe wyrazy, bez fałszywych alarmów.
const { test } = require('node:test');
const assert = require('node:assert');
const { load, run } = require('./helpers');

const fixture = { id: 1, match_date: '2026-12-08', home_team: 'Arsenal', away_team: 'Chelsea' };
const stats = { form: [
  { team: 'Arsenal', played: 5, wins: 1, draws: 1, losses: 3, goals_for: 7, goals_against: 13 },
  { team: 'Chelsea', played: 5, wins: 2, draws: 2, losses: 1, goals_for: 9, goals_against: 6 }],
  h2h: { n: 10, home_team_wins: 5, draws: 3, away_team_wins: 2 } };
const ctx = run(load('build_prompt.js'), { 'Pętla po meczach': fixture }, stats);

const BASE = 'Arsenal podejmuje Chelsea w meczu, w którym gospodarze mają za sobą słabszy okres: tylko jedna wygrana w ostatnich pięciu spotkaniach i bilans bramek 7:13. Goście są w lepszej dyspozycji, ale bezpośrednie pojedynki przemawiają za Arsenalem (5 zwycięstw w 10 meczach).';
const TOPIC_ERROR = /informacje spoza bazy/;

const validate = sentence => {
  const preview = `${BASE} ${sentence}`;
  const resp = { choices: [{ message: { content: JSON.stringify({ preview, predicted_result: 'H', confidence: 'medium',
    echo: { home_wins_last5: 1, away_wins_last5: 2, h2h_matches: 10 } }) } }] };
  return run(load('validate.js'), { 'Zbuduj prompt': ctx }, resp);
};

test('kontrola: tekst bazowy bez zakazanych słów jest valid', () => {
  const v = validate('Spodziewamy się wyrównanego spotkania.');
  assert.ok(v.valid, JSON.stringify(v.errors));
});

// --- nie blokować (fałszywe alarmy starego filtra) ---
const ALLOWED = [
  ['składa się', 'Bilans gości składa się z dwóch wygranych i dwóch remisów.'],
  ['rozkład', 'Rozkład wyników w bezpośrednich meczach sprzyja gospodarzom.'],
  ['przetrenowany', 'Żaden zespół nie wygląda na przetrenowany po ostatnich tygodniach.'],
];
for (const [word, sentence] of ALLOWED) {
  test(`nie blokować: "${word}" -> valid`, () => {
    const v = validate(sentence);
    assert.ok(v.valid, JSON.stringify(v.errors));
    assert.ok(!v.errors.some(e => TOPIC_ERROR.test(e)));
  });
}

// --- blokować (lista zakazanych tematów) ---
const BLOCKED = [
  ['kontuzja', 'Gospodarzy martwi kontuzja ważnego zawodnika.'],
  ['kontuzjowany', 'Kontuzjowany pomocnik nie zagra.'],
  ['zawieszony', 'Obrońca gości jest zawieszony za kartki.'],
  ['transfer', 'Zimowy transfer może wiele zmienić.'],
  ['trener', 'Trener gospodarzy zapowiada ofensywę.'],
  ['szkoleniowiec', 'Szkoleniowiec gości ma problem.'],
  ['skład', 'Skład obu drużyn poznamy przed meczem.'],
  ['składzie', 'W składzie gości zabraknie lidera.'],
];
for (const [word, sentence] of BLOCKED) {
  test(`blokować: "${word}" -> !valid z błędem zakazanego tematu`, () => {
    const v = validate(sentence);
    assert.strictEqual(v.valid, false);
    assert.ok(v.errors.some(e => TOPIC_ERROR.test(e)), JSON.stringify(v.errors));
  });
}
