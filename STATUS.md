# Status pracy zespołu

## Aktualne zadanie

### Punkt 7. Dokumentacja: sekcja „Testy”, tabela „Zawartość repo”, migracja pl_preview

**Opis (pliki: `pl-preview-bot/README.md` i `pl-preview-bot/URUCHOMIENIE.md`; ścieżki względem `pl-preview-bot/`, chyba że zaznaczono):**
1. Naprawa wierszy 10 i 24 w `README.md`: ścieżka `n8n/premier_league_preview_bot.json` ma prefiks `pl-preview-bot/` tam, gdzie tabela/tekst wskazuje ścieżkę od katalogu głównego repo GEN_AI (ustalić konwencję i trzymać się jej w całym pliku).
2. Sekcja „Testy” w `README.md` i `URUCHOMIENIE.md`: instalacja `pip install -r requirements-dev.txt`, uruchomienie `python run_tests.py`, wymagania bazy testowej (PostgreSQL 17 uruchomiony; rola z `.env` z prawem `CREATE DATABASE` albo wcześniej utworzona baza `pl_preview_test`; testy NIGDY nie działają na `pl_preview`). Bez wartości haseł.
3. Tabela „Zawartość repo” w `README.md`: zaktualizowana o `tests/js/`, `tests/py/`, `run_tests.py`, `requirements-dev.txt`, `build/make_workflow.py`; zmiana z zad. 4 (`previews` przechowuje `match_date`, `home_team`, `away_team`; FK `fixture_id` z `ON DELETE SET NULL`) opisana w README.
4. `URUCHOMIENIE.md`: sekcja „Migracja istniejącej bazy pl_preview” — ręczne, jednorazowe `psql -d pl_preview -f sql/schema.sql` (z katalogu `pl-preview-bot/`), idempotentne, z zaleceniem wcześniejszego backupu (`pg_dump`), bez wykonywania przez autora dokumentacji.
5. Dokumentacja NIE wspomina `build/test_nodes.js` ani duplikatu `premier_league_preview_bot.json` w katalogu głównym repo (usunięte w zad. 6).

**ZAŁOŻENIA (PO, do weryfikacji przez Developera):**
- Z1: Konwencja ścieżek w tabeli „Zawartość repo”: względem katalogu `pl-preview-bot/` (spójnie z resztą pliku). Jeśli `README.md` jest w katalogu głównym repo — ścieżki w tabeli mają prefiks `pl-preview-bot/`; Developer ustala i odnotowuje.
- Z2: Komendy w sekcji „Testy” są kopiowalne dosłownie (Git Bash, z katalogu `pl-preview-bot`).
- Z3: Brak wykonania migracji na produkcyjnej `pl_preview` — to decyzja użytkownika (punkt 4, Z3); dokumentacja tylko ją opisuje.

**Kryteria akceptacji (komendy z katalogu `pl-preview-bot`, Git Bash):**
1. Sekcja „Testy”: `grep -n "^## .*Test" README.md URUCHOMIENIE.md` → po jednym trafieniu w każdym pliku; w obu sekcjach `grep -c "pip install -r requirements-dev.txt"` ≥ 1 i `grep -c "python run_tests.py"` ≥ 1; `grep -ci "pl_preview_test" README.md` ≥ 1.
2. Ścieżki w tabeli: skrypt (Python) wyciąga z tabeli „Zawartość repo” wszystkie ścieżki w backtickach i sprawdza `Path(...).exists()` względem właściwego katalogu (zgodnie z konwencją z Z1); liczba brakujących = 0. Wiersze 10 i 24 (wymienione w zadaniu): `grep -n "premier_league_preview_bot.json" README.md` — każda linia zawiera `pl-preview-bot/n8n/` (albo konwencję z Z1), zero linii z gołym `n8n/premier_league_preview_bot.json`.
3. Migracja: `grep -n "psql" URUCHOMIENIE.md` zawiera `-f sql/schema.sql` i słowo „jednorazowo” (lub „ręcznie”); `grep -n "SET NULL" README.md` ≥ 1 (opis zmiany z zad. 4); `grep -n "pg_dump" URUCHOMIENIE.md` ≥ 1.
4. Usunięte wzmianki: `grep -n "test_nodes.js" README.md URUCHOMIENIE.md` → puste; `grep -n "premier_league_preview_bot.json" README.md URUCHOMIENIE.md | grep -v "pl-preview-bot/n8n/"` → puste.
5. Komendy działają: `pip install -r requirements-dev.txt; echo $?` → `0`; `python run_tests.py; echo $?` → `0`; na bazie testowej (`PGDATABASE`/`-d` wskazujące `pl_preview_test`, dane z `.env` bez wypisywania) `psql -d pl_preview_test -f sql/schema.sql; echo $?` → `0` dwukrotnie; `git log --oneline | wc -l` = `3`; `git status --porcelain -- README.md URUCHOMIENIE.md` pokazuje tylko te dwa pliki (plus oczekiwane zmiany z poprzednich zadań).

**Czego NIE robić:**
- Nie zmieniać kodu (`n8n/nodes/*`, `build/*`, `scripts/*`, `sql/*`, `tests/*`) ani treści `n8n/premier_league_preview_bot.json`.
- Nie uruchamiać `sql/schema.sql` ani żadnego SQL na `pl_preview` (tylko `pl_preview_test`).
- Nie wypisywać wartości z `.env`/haseł w dokumentacji ani raporcie.
- Nie wspominać `build/test_nodes.js` ani duplikatu JSON w katalogu głównym.
- Nie commitować; nie dodawać zależności.

## Raport developera
**Punkt 7, runda 2 (poprawki po FAIL, tylko `URUCHOMIENIE.md`).**
1. Przywracanie ma teraz pełną ścieżkę: `"/c/Program Files/PostgreSQL/17/bin/pg_restore.exe" -d pl_preview --clean ~/pl_preview_backup.dump` (w bloku bash).
2. Sekcja „Migracja istniejącej bazy pl_preview” przeniesiona jako podsekcja `###` punktu „2. Baza danych”, czyli przed import i przed sekcję 6. Dopisek: nowa baza ma już aktualny schemat. W „6. Sprawdzenie wyniku” jest informacja, że zapytanie wymaga kolumn z migracji, z odnośnikiem do niej. Nazwa sekcji bez zmian, więc odnośnik z README nadal pasuje.
3. Zrzut zapisywany poza repo: `pg_dump … -f ~/pl_preview_backup.dump`. Przywracanie korzysta z tej samej ścieżki. `.gitignore` bez zmian.
- Sprawdzenie 1:1 na `pl_preview_test` (zmieniona tylko nazwa bazy i nazwa pliku zrzutu `~/pl_preview_test_backup.dump`, usunięty po teście):
  - `pg_dump` → 0, migracja `psql -f sql/schema.sql` → 0, `pg_restore --clean` → 0,
  - zapytanie z sekcji 6 → 0,
  - `python run_tests.py` → 0, 3 commity.
- Na `pl_preview` nic nie uruchamiałem.

## Raport testera
**Punkt 7, runda 2 — WERDYKT: PASS**

Poprawki sprawdzone 1:1 na `pl_preview_test` (podmieniona tylko nazwa bazy; wcześniej założony stary schemat z CASCADE i wierszem):
- P1 PASS — `pg_restore.exe` z pełną ścieżką i `--clean ~/pl_preview_backup.dump` → rc 0; baza wraca do stanu sprzed migracji (FK `c`, brak nowych kolumn, 1 wiersz).
- P2 PASS — migracja jest teraz w pkt 2 (przed importem i sekcją 6); sekcja 6 ostrzega i odsyła do migracji. Zapytanie z sekcji 6: przed migracją rc 1 (zgodnie z ostrzeżeniem), po migracji rc 0. Odnośnik z README do „Migracja istniejącej bazy pl_preview” nadal pasuje.
- P3 PASS — `pg_dump … -f ~/pl_preview_backup.dump` zapisuje do HOME (poza repo), rc 0; w repo nie zostaje żaden `.dump`; zrzut usunięty po teście.
- K1–K5 PASS (ponownie): sekcje „Testy”, 9/9 ścieżek z tabeli istnieje, brak gołych ścieżek JSON i `test_nodes.js`, psql/`jednorazowo`/`SET NULL`/`pg_dump` obecne; `pip install -r` → 0, `run_tests.py` → 0, `schema.sql` na `pl_preview_test` 2× → 0, 3 commity, brak cache.
- Produkcja `pl_preview` przed i po: 1280/20/0, FK `c`, licznik zapisów bez zmian.
