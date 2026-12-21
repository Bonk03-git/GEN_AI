// Węzeł: "Raport terminarza" – mówi, których meczów bot NIE opisze i dlaczego.
// Pusta lista = nic do zgłoszenia, wiadomość na Telegram nie jest wysyłana.
const s = $input.first().json;
const range = `${s.date_from} – ${s.date_to}`;

if (s.total === 0) {
  return [{ json: { text: `⚠️ Premier League Bot – nie wykryto żadnego meczu w terminarzu (${range}).\n` +
    'Zapowiedzi nie będzie. Jeśli kolejka jest w tym tygodniu, uruchom import danych (import_data.py).' } }];
}

const parts = [];
if (s.skipped.length)
  parts.push(`Pominięte, bo zapowiedź jest już w bazie:\n- ${s.skipped.join('\n- ')}`);
if (s.teams_without_match.length)
  parts.push(`Nie wykryto meczu dla drużyn: ${s.teams_without_match.join(', ')}.\n` +
    'Nie grają w tym tygodniu albo terminarz jest nieaktualny (uruchom import_data.py).');
if (!parts.length) return [];

return [{ json: { text: `⚠️ Premier League Bot – mecze bez nowej zapowiedzi (${range}).\n` +
  `W terminarzu: ${s.total}, do opisania teraz: ${s.total - s.skipped.length}.\n\n${parts.join('\n\n')}` } }];
