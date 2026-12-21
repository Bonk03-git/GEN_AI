# TODO

## Zrobione
- [x] Testy automatyczne, poprawka historii zapowiedzi, walidator, dokumentacja (commit `b25086e`)
- [x] Migracja bazy `pl_preview` (kolumny `match_date`, `home_team`, `away_team`, FK `ON DELETE SET NULL`)
- [x] Kopia bazy sprzed migracji: `C:\Users\it\pl_preview_backup.dump`
- [x] AI przez Groq zamiast Claude, workflow zaimportowany do n8n, credentials podpięte
- [x] Telegram: konto, bot, token i chat id w n8n
- [x] Test na żywo: zapowiedź przychodzi na Telegram
- [x] Instrukcja dla zespołu (`INSTRUKCJA.md`), opis rozwiązania w `README.md`, zmiany na GitHubie

## Do zrobienia

### 1. Dokończenie w n8n
- [x] Zaimportować nowy workflow (cały tydzień + raport o pominiętych meczach), wybrać credentials i wpisać chat id.
- [x] Usunąć testowe `LIMIT 1` z „Pobierz najbliższe mecze” (nowy import workflow robi to sam).
- [x] *Settings* → *Error workflow* → wskazać ten sam workflow → zapisać.
- [ ] Włączyć przełącznik *Active* (piątki 9:00, n8n musi być uruchomione, a komputer włączony).

### 2. Dane
- [ ] Odświeżyć wyniki i terminarz: `scripts/import_data.py` (`URUCHOMIENIE.md`, punkt 3). Powtarzać przed każdą kolejką.

### 3. Zespół
- [ ] Dodać kolegów: repo na GitHubie → *Settings* → *Collaborators* → *Add people*.

### 4. Sprzątanie
- [ ] Usunąć kopię bazy: `C:\Users\it\pl_preview_backup.dump` (zawiera dane z bazy, nie wrzucać jej nigdzie).

Po ponownym imporcie workflow trzeba znów wybrać credentials i wpisać chat id (`INSTRUKCJA.md`, „Podpięcie kluczy w n8n”).
Błąd w węźle → tabela „Najczęstsze problemy” na końcu `URUCHOMIENIE.md`.

## Opcjonalnie / następne kroki
- [ ] Walidator (`pl-preview-bot/n8n/nodes/validate.js`) przepuszcza: „zawieszenie”, „szkoleniowcowi”,
      „przetransferowany”, „pozawieszony”. Poprawka: rozszerzyć listę `FORBIDDEN`, dopisać testy
      w `tests/js/validate_topics.test.js`, zregenerować JSON (`python build/make_workflow.py`) i ponownie zaimportować do n8n.
- [ ] Zapytanie węzła „Zapisz zapowiedź w bazie” jest wpisane w `build/make_workflow.py` i żaden test nie sprawdza go względem schematu bazy — można wydzielić do `n8n/nodes/save_preview.sql` i dodać test SQL.
- [ ] Import danych (`scripts/import_data.py`) trzeba uruchamiać przed każdą kolejką (np. w czwartek) — można zautomatyzować Harmonogramem zadań Windows.
- [ ] Testy przed każdą zmianą: `cd pl-preview-bot && python run_tests.py`.
- [ ] Nowe zadania dla zespołu agentów: dopisz punkty `[ ]` do `REQUIREMENTS.md` i uruchom pętlę wg `.claude/PROMPT_ORKIESTRATORA.md`.
