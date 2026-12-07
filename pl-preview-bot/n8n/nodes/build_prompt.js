// Węzeł: "Zbuduj prompt". Obsługuje pierwsze wywołanie (dane z Postgresa) i ponowienie (dane z walidatora).
const DEMO_BREAK = false; // true = na filmie wymuś błąd AI w 1. próbie, żeby pokazać ścieżkę ponowienia

const fx = $('Pętla po meczach').first().json;
const input = $input.first().json;

// --- ponowienie po nieudanej walidacji ---
if (input.facts && input.base_prompt) {
  const feedback = 'POPRZEDNIA ODPOWIEDŹ ODRZUCONA. Błędy: ' + input.errors.join('; ') +
    '. Popraw je, trzymaj się wyłącznie danych i zwróć sam JSON.';
  return [{ json: { ...input, attempt: input.attempt + 1, prompt: input.base_prompt + '\n\n' + feedback } }];
}

// --- pierwsze wywołanie ---
const byTeam = Object.fromEntries((input.form || []).map(f => [f.team, f]));
const h = byTeam[fx.home_team];
const a = byTeam[fx.away_team];
if (!h || !a) {
  throw new Error(`Brak danych historycznych w bazie dla: ${!h ? fx.home_team : fx.away_team}`);
}
const h2h = input.h2h || { n: 0, home_team_wins: 0, draws: 0, away_team_wins: 0 };
const facts = { home_team: fx.home_team, away_team: fx.away_team, date: fx.match_date, home: h, away: a, h2h };

const fmt = (t) => `${t.wins}W-${t.draws}R-${t.losses}P, bramki ${t.goals_for}:${t.goals_against}`;
let prompt = `Jesteś analitykiem Premier League. Napisz po polsku zapowiedź meczu (400-800 znaków),
wykorzystując WYŁĄCZNIE dane poniżej. Nie wymyślaj kontuzji, składów, trenerów, transferów ani wyników spoza danych.

MECZ: ${fx.home_team} (dom) vs ${fx.away_team} (wyjazd), data ${fx.match_date}
FORMA GOSPODARZY (ostatnie ${h.played} meczów): ${fmt(h)}
FORMA GOŚCI (ostatnie ${a.played} meczów): ${fmt(a)}
BEZPOŚREDNIE SPOTKANIA (ostatnie ${h2h.n}): ${fx.home_team} wygrał ${h2h.home_team_wins}, remisów ${h2h.draws}, ${fx.away_team} wygrał ${h2h.away_team_wins}

Zwróć WYŁĄCZNIE obiekt JSON bez komentarza i bez markdown:
{"preview": "tekst zapowiedzi", "predicted_result": "H" lub "D" lub "A", "confidence": "low" | "medium" | "high",
 "echo": {"home_wins_last5": liczba, "away_wins_last5": liczba, "h2h_matches": liczba}}
Pole "echo" ma powtórzyć liczby z danych (służy do automatycznej kontroli).`;

if (DEMO_BREAK) prompt += '\nUWAGA TESTOWA: w polu echo.home_wins_last5 podaj wartość o 1 większą niż w danych.';

return [{ json: { fixture_id: fx.id, facts, base_prompt: prompt.replace(/\nUWAGA TESTOWA:.*$/s, ''), prompt, attempt: 0 } }];
