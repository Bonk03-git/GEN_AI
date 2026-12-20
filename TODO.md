# TODO

## Zrobione
- [x] Testy automatyczne, poprawka historii zapowiedzi, walidator, dokumentacja (commit `b25086e`)
- [x] Migracja bazy `pl_preview` (kolumny `match_date`, `home_team`, `away_team`, FK `ON DELETE SET NULL`)
- [x] Kopia bazy sprzed migracji: `C:\Users\it\pl_preview_backup.dump`

## Do zrobienia

### 0. Odłożone: Telegram
- [ ] Założyć konto Telegram (na razie problem z rejestracją).
- [ ] Utworzyć bota: czat z `@BotFather` → `/newbot` → skopiować token.
- [ ] Napisać do bota dowolną wiadomość, potem wkleić token w n8n (credential Telegram, pole *Access Token*) i ustawić chat id (punkt 1.5).

### 1. Import nowego workflow do n8n
1. PowerShell: `n8n start` (okno zostaw otwarte) → http://localhost:5678
2. Stary workflow „Premier League Match Preview Bot”: wyłącz *Active* albo usuń (credentials zostaną).
3. *Create Workflow* → „…” → *Import from File* →
   `C:\Users\it\Desktop\projekty_programowanie\GEN_AI\pl-preview-bot\n8n\premier_league_preview_bot.json` → zapisz.
4. Podepnij istniejące credentials (import ustawia `REPLACE_ME`):

   | Węzeł | Credentials |
   |---|---|
   | Pobierz najbliższe mecze | Postgres |
   | Pobierz statystyki z bazy | Postgres |
   | Zapisz zapowiedź w bazie | Postgres |
   | Wywołaj AI (Groq) | Header Auth (Name `Authorization`, Value `Bearer <klucz>`) |
   | Wyślij zapowiedź na Telegram | Telegram |
   | Alert na Telegram | Telegram |
   | Alert globalny | Telegram |

5. W 3 węzłach Telegram zamień `REPLACE_WITH_CHAT_ID` na swój chat id
   (napisz do bota → `https://api.telegram.org/bot<TOKEN>/getUpdates` → `"chat":{"id": ...}`).
6. *Settings* → *Error workflow* → wskaż ten sam workflow → zapisz.

### 2. Test na żywo
1. *Execute workflow* przy „Start ręczny (demo)”.
2. Brak zapowiedzi? W „Pobierz najbliższe mecze” tymczasowo `CURRENT_DATE + 3` → `CURRENT_DATE + 7` (i ew. `LIMIT 1`). Po teście przywróć `+ 3`.
3. Sprawdź, czy zapowiedź przyszła na Telegram i trafiła do bazy (Git Bash, folder `pl-preview-bot`):
   ```bash
   set -a; . ./.env; set +a
   "/c/Program Files/PostgreSQL/17/bin/psql.exe" -d pl_preview -c "SELECT created_at, match_date, home_team, away_team, predicted_result, attempts FROM previews ORDER BY created_at DESC LIMIT 5"
   ```
   Kolumny `match_date`, `home_team`, `away_team` powinny być wypełnione.
4. Działa → włącz przełącznik *Active* (piątki 9:00, n8n musi być uruchomione).

Błąd w węźle → tabela „Najczęstsze problemy” na końcu `URUCHOMIENIE.md`.

### 3. Wysłanie na GitHub
- [x] Zmiany wysłane, instrukcja dla zespołu w `INSTRUKCJA.md`.
- [ ] Dodać kolegów: repo na GitHubie → *Settings* → *Collaborators* → *Add people*.

### 4. Sprzątanie (po udanym teście)
- [ ] Usuń kopię bazy: `C:\Users\it\pl_preview_backup.dump` (zawiera dane z bazy, nie wrzucaj jej nigdzie).

## Opcjonalnie / następne kroki
- [ ] Walidator (`pl-preview-bot/n8n/nodes/validate.js`) przepuszcza: „zawieszenie”, „szkoleniowcowi”,
      „przetransferowany”, „pozawieszony”. Poprawka: rozszerzyć listę `FORBIDDEN`, dopisać testy
      w `tests/js/validate_topics.test.js`, zregenerować JSON (`python build/make_workflow.py`) i ponownie zaimportować do n8n.
- [ ] Zapytanie węzła „Zapisz zapowiedź w bazie” jest wpisane w `build/make_workflow.py` i żaden test nie sprawdza go względem schematu bazy — można wydzielić do `n8n/nodes/save_preview.sql` i dodać test SQL.
- [ ] Import danych (`scripts/import_data.py`) trzeba uruchamiać przed każdą kolejką (np. w czwartek) — można zautomatyzować Harmonogramem zadań Windows.
- [ ] Testy przed każdą zmianą: `cd pl-preview-bot && python run_tests.py`.
- [ ] Nowe zadania dla zespołu agentów: dopisz punkty `[ ]` do `REQUIREMENTS.md` i uruchom pętlę wg `.claude/PROMPT_ORKIESTRATORA.md`.
