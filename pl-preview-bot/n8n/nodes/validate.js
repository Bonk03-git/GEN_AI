// Węzeł: "Waliduj odpowiedź AI" – nie ufamy modelowi, sprawdzamy odpowiedź z danymi z bazy.
const ctx = $('Zbuduj prompt').first().json;
const resp = $input.first().json;
const errors = [];
let out = null;

try {
  let txt = (resp.content && resp.content[0] && resp.content[0].text) || '';
  txt = txt.replace(/```json|```/g, '').trim();
  out = JSON.parse(txt);
} catch (e) {
  errors.push('odpowiedź nie jest poprawnym JSON-em');
}

if (out) {
  const f = ctx.facts;
  if (typeof out.preview !== 'string') errors.push('brak pola preview');
  else {
    if (out.preview.length < 200 || out.preview.length > 1200) errors.push(`długość zapowiedzi poza zakresem (${out.preview.length} zn.)`);
    if (!out.preview.includes(f.home_team)) errors.push(`w tekście brak nazwy ${f.home_team}`);
    if (!out.preview.includes(f.away_team)) errors.push(`w tekście brak nazwy ${f.away_team}`);
    if (/kontuzj|zawieszon|transfer|trener|szkoleniowiec|skład/i.test(out.preview))
      errors.push('tekst zawiera informacje spoza bazy (kontuzje/skład/trener/transfery)');
  }
  if (!['H', 'D', 'A'].includes(out.predicted_result)) errors.push('predicted_result musi być H, D albo A');
  if (!['low', 'medium', 'high'].includes(out.confidence)) out.confidence = 'low';
  const e = out.echo || {};
  if (e.home_wins_last5 !== f.home.wins) errors.push(`echo.home_wins_last5=${e.home_wins_last5}, w bazie ${f.home.wins}`);
  if (e.away_wins_last5 !== f.away.wins) errors.push(`echo.away_wins_last5=${e.away_wins_last5}, w bazie ${f.away.wins}`);
  if (e.h2h_matches !== f.h2h.n) errors.push(`echo.h2h_matches=${e.h2h_matches}, w bazie ${f.h2h.n}`);
}

return [{
  json: {
    ...ctx,
    valid: errors.length === 0,
    errors,
    preview: out && out.preview,
    predicted_result: out && out.predicted_result,
    confidence: out && out.confidence,
  },
}];
