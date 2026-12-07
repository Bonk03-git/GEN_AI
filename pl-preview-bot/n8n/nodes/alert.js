// Węzeł: "Przygotuj alert" – wspólny dla wszystkich ścieżek błędu.
const j = $input.first().json;
let match = '';
try { const fx = $('Pętla po meczach').first().json; match = `${fx.home_team} - ${fx.away_team}`; } catch (e) {}

let reason;
if (j.valid === false) reason = `AI nie przeszło walidacji po ${j.attempt + 1} próbach: ${j.errors.join('; ')}`;
else if (j.error) reason = typeof j.error === 'string' ? j.error : (j.error.message || JSON.stringify(j.error));
else reason = 'nieznany błąd';

return [{ json: { text: `⚠️ Premier League Bot – nie udało się wygenerować zapowiedzi${match ? ' dla ' + match : ''}.\nPowód: ${reason}` } }];
