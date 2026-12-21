// Nazwy drużyn w validate.js: pełne i odmienione formy, bez mylenia klubów z Manchesteru.
const { test } = require('node:test');
const assert = require('node:assert');
const { load, run } = require('./helpers');

const nameErrors = (home, away, sentence) => {
  const ctx = { facts: { home_team: home, away_team: away, home: { wins: 1 }, away: { wins: 1 }, h2h: { n: 6 } } };
  const preview = sentence + ' Spodziewamy się wyrównanego spotkania.'.repeat(6);
  const content = JSON.stringify({ preview, predicted_result: 'H', confidence: 'medium',
    echo: { home_wins_last5: 1, away_wins_last5: 1, h2h_matches: 6 } });
  return run(load('validate.js'), { 'Zbuduj prompt': ctx }, { choices: [{ message: { content } }] }).errors;
};

const OK = [
  // trzy odpowiedzi odrzucone na żywo 20.12.2026
  ['Arsenal', 'Man United', 'Arsenal przyjmie na Emirates kolejny mecz z Manchesterem United.'],
  ['Arsenal', 'Man United', 'Arsenal przyjmuje Manchester United w sobotnim meczu.'],
  ['Arsenal', 'Man United', 'Arsenal podejmuje Man United.'],
  ['Man City', 'Man United', 'Derby Manchesteru City z Manchesterem United.'],
  ['Chelsea', 'Aston Villa', 'Chelsea czeka na przyjazd Aston Villi.'],
  ['Brighton Hove', 'Ipswich Town', 'Brighton zagra z Ipswich.'],
  ['Leeds United', 'Hull City', 'Leeds zmierzy się z Hull.'],
];
for (const [h, a, s] of OK) test(`nazwy OK: ${s}`, () => assert.deepStrictEqual(nameErrors(h, a, s), []));

const BAD = [
  ['Arsenal', 'Man United', 'Arsenal podejmuje Manchester City.', 'Man United'],
  ['Man City', 'Chelsea', 'Manchester United podejmuje Chelsea.', 'Man City'],
  ['Arsenal', 'Man United', 'Arsenal zagra z United.', 'Man United'],
  ['Leeds United', 'Fulham', 'Manchester United zagra z Fulham.', 'Leeds United'],
];
for (const [h, a, s, missing] of BAD)
  test(`nazwy złe: ${s}`, () => assert.deepStrictEqual(nameErrors(h, a, s), [`w tekście brak nazwy ${missing}`]));
