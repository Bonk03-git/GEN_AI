# Wymagania projektu

Premier League Match Preview Bot (`pl-preview-bot/`): n8n + PostgreSQL + Claude generuje zapowiedzi meczów
wyłącznie na podstawie faktów z bazy i weryfikuje odpowiedź AI. Cel tej rundy prac: pokryć projekt
automatycznymi testami, naprawić znalezione błędy i utrzymać spójność kodu węzłów z eksportem workflow.

## Ustalenia techniczne
- Stack: Node.js 22 (kod węzłów n8n), Python 3.11 (import danych, generator workflow), PostgreSQL 17 lokalnie (serwis `postgresql-x64-17`).
- Dane dostępowe do bazy: `pl-preview-bot/.env` (w `.gitignore`, nie commitować, nie wypisywać haseł w raportach).
- Testy JS: wbudowany `node --test` (bez npm i bez zależności). Testy Python: `pytest`.
- Jedna komenda do wszystkich testów (z katalogu `pl-preview-bot`): `python run_tests.py`.
- Testy bazodanowe działają na osobnej bazie `pl_preview_test`, nigdy na `pl_preview`.
- Bez prawdziwych wywołań sieciowych w testach (football-data.org, Anthropic, Telegram są mockowane albo pomijane).
- Nie zmieniamy wersji n8n (1.x) ani nazw węzłów w workflow (kod węzłów odwołuje się do nich przez `$('Nazwa')`).

## Lista zadań
(Product Owner bierze pierwszy punkt `[ ]` od góry.)

- [x] 1. Infrastruktura testów: przenieść `build/test_nodes.js` do testów `node --test` (np. `tests/js/*.test.js`) bez utraty żadnej istniejącej asercji; dodać `requirements-dev.txt` (pytest, psycopg2-binary, requests); dodać `run_tests.py`, który uruchamia testy JS i pytest i zwraca kod wyjścia ≠ 0, gdy cokolwiek padnie; uzupełnić `.gitignore` o `__pycache__/` i `.pytest_cache/`.
- [x] 2. Testy jednostkowe `scripts/import_data.py` bez sieci i bazy: `team`, `finished_rows` (pomijanie meczów niezakończonych / bez wyniku), `fixture_rows` (tylko SCHEDULED/TIMED, format godziny), `api_get` z zamockowanym `requests.get` (200, 429 z czekaniem, 403 → None, wyczerpanie prób → None; `time.sleep` zamockowany).
- [x] 3. Testy SQL na prawdziwym Postgresie: pytest zakłada bazę `pl_preview_test`, wykonuje `sql/schema.sql`, wstawia dane syntetyczne i sprawdza `n8n/nodes/stats_query.sql` (forma z 5 ostatnich meczów, W/R/P i bramki, H2H z 10 ostatnich, drużyna z <5 meczami, brak H2H → zera) oraz `fixtures_query.sql` (okno dziś..+3 dni, pomijanie meczów z wpisem w `previews`). Gdy baza jest niedostępna, testy kończą się czytelnym komunikatem (nie cichym PASS).
- [x] 4. Błąd: `import_data.py` usuwa przeszłe `fixtures`, a `previews.fixture_id` ma `ON DELETE CASCADE`, więc historia zapowiedzi znika. Naprawić tak, by zapowiedzi zostawały w bazie (np. `previews` przechowuje `match_date`, `home_team`, `away_team`, a FK ma `ON DELETE SET NULL`); `schema.sql` ma działać idempotentnie także na istniejącej bazie (migracja `ALTER ... IF NOT EXISTS`); zaktualizować węzeł zapisu w `make_workflow.py`; test regresyjny w Postgresie.
- [x] 5. Walidator (`n8n/nodes/validate.js`): filtr zakazanych tematów daje fałszywe alarmy na zwykłych słowach (np. „składa się”, „rozkład”, „przetrenowany” nie powinny przechodzić jako błąd tylko przez podciąg). Zastąpić dopasowaniem całych wyrazów/rdzeni z listą, która nadal łapie „kontuzja”, „kontuzjowany”, „zawieszony”, „transfer”, „trener”, „szkoleniowiec”, „skład”, „składzie”. Testy na obie grupy słów. Pozostałe reguły walidacji bez zmian.
- [x] 6. Spójność eksportu workflow: `make_workflow.py` ma generować deterministyczny JSON (stałe ID węzłów, np. `uuid5` z nazwy), a test ma sprawdzać, że (a) zapisany `n8n/premier_league_preview_bot.json` jest identyczny z wygenerowanym, (b) kod w węzłach Code/Postgres jest identyczny z plikami w `n8n/nodes/`, (c) każde `$('Nazwa')` w kodzie węzłów wskazuje istniejący węzeł. Duplikat `premier_league_preview_bot.json` w katalogu głównym repo usunąć (README wskazuje wersję w `n8n/`).
- [x] 7. Dokumentacja: w `README.md` i `URUCHOMIENIE.md` dodać sekcję „Testy” (instalacja `requirements-dev.txt`, `python run_tests.py`, wymagania bazy testowej), zaktualizować tabelę „Zawartość repo” i opis zmiany z zadania 4. Wszystkie komendy z sekcji muszą faktycznie działać.
