// Raport o meczach pominiętych / niewykrytych (schedule_report.js).
const { test } = require('node:test');
const assert = require('node:assert');
const { load } = require('./helpers');

const report = json => new Function('$input', load('schedule_report.js'))({ first: () => ({ json }) });
const base = { date_from: '2026-12-18', date_to: '2026-12-24', total: 10, skipped: [], teams_without_match: [] };

test('komplet meczów do opisania -> brak wiadomości', () => {
  assert.deepStrictEqual(report(base), []);
});

test('pusty terminarz -> alert "nie wykryto żadnego meczu"', () => {
  assert.match(report({ ...base, total: 0 })[0].json.text, /nie wykryto żadnego meczu/);
});

test('mecz z gotową zapowiedzią -> nazwa meczu i powód', () => {
  const t = report({ ...base, total: 5, skipped: ['Nottingham - Everton (2026-12-20)'] })[0].json.text;
  assert.match(t, /Nottingham - Everton/);
  assert.match(t, /już w bazie/);
  assert.match(t, /do opisania teraz: 4/);
});

test('drużyny bez meczu w terminarzu -> lista drużyn', () => {
  assert.match(report({ ...base, teams_without_match: ['Arsenal', 'Everton'] })[0].json.text, /dla drużyn: Arsenal, Everton/);
});
