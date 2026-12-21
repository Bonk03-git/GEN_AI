// Węzeł: "Waliduj odpowiedź AI" – nie ufamy modelowi, sprawdzamy odpowiedź z danymi z bazy.
const ctx = $('Zbuduj prompt').first().json;
const resp = $input.first().json;
const errors = [];

// Baza ma skrócone nazwy ("Man United"), a AI pisze też pełne i odmienione ("z Manchesterem United", "Aston Villi").
// Kluby z Manchesteru: wymagany drugi człon (United / City). Pozostałe: wystarczy nazwa bez dopisku (np. "Leeds").
const mentions = (text, team) => {
  const man = team.match(/^Man(?:chester)? (United|City)$/);
  const pattern = man
    ? `Man(?:chester\\p{L}*)?\\s+${man[1] === 'United' ? '(?:United|Utd)' : 'City'}`
    : team.replace(/ (?:City|Town|United|Utd|Hove|Villa)$/, '').replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  return new RegExp(`(?<!\\p{L})${pattern}`, 'u').test(text);
};
let out = null;

try {
  let txt = (resp.choices && resp.choices[0] && resp.choices[0].message && resp.choices[0].message.content) || '';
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
    if (!mentions(out.preview, f.home_team)) errors.push(`w tekście brak nazwy ${f.home_team}`);
    if (!mentions(out.preview, f.away_team)) errors.push(`w tekście brak nazwy ${f.away_team}`);
    // Zakazane tematy: całe wyrazy (rdzeń + odmiana). Granice wyrazu przez \p{L} (flaga u),
    // bo \b nie działa z polskimi literami. Nie łapie np. "składa się", "rozkład", "przetrenowany".
    const FORBIDDEN = [
      'kontuzj\\p{L}*',                          // kontuzja, kontuzji, kontuzjowany...
      'zawieszon\\p{L}*',                        // zawieszony, zawieszona...
      'transfer\\p{L}*',                         // transfer, transferu, transferowy...
      'trener\\p{L}*',                           // trener, trenera, trenerem...
      'szkoleniow(?:iec|ca|cem|cu|cy|ców)',     // szkoleniowiec, szkoleniowca...
      'skład(?:zie|u|em|y|ów|ach|ami|om)?',     // skład, składzie, składu... (nie "składa")
    ];
    const forbiddenRe = new RegExp(`(?<!\\p{L})(?:${FORBIDDEN.join('|')})(?!\\p{L})`, 'iu');
    if (forbiddenRe.test(out.preview))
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
