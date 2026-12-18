# Wspólny kontekst zespołu (czytaj ZAMIAST przeszukiwania repo)

Repo: `C:\Users\it\Desktop\projekty_programowanie\GEN_AI`. `REQUIREMENTS.md`, `STATUS.md` w katalogu głównym, kod w `pl-preview-bot/`.

## Mapa kodu (`pl-preview-bot/`)
- `n8n/nodes/build_prompt.js`, `validate.js`, `alert.js` – kod węzłów Code n8n (używają `$('Nazwa węzła')`, `$input`).
- `n8n/nodes/fixtures_query.sql`, `stats_query.sql` – zapytania węzłów Postgres (`$1`, `$2` = home/away team).
- `n8n/premier_league_preview_bot.json` – eksport workflow, generowany przez `build/make_workflow.py` (wczytuje pliki z `n8n/nodes/`).
- `scripts/import_data.py` – import z football-data.org do Postgresa (`requests`, `psycopg2`).
- `sql/schema.sql` – tabele `matches`, `fixtures`, `previews` (`previews.fixture_id` FK `ON DELETE CASCADE`).
- `tests/js/` – testy `node:test` (`helpers.js` z `load`/`run`, `nodes.test.js`, `index.js` ładujący `*.test.js`).
- `tests/py/` – testy pytest (`conftest.py`).
- `run_tests.py` – uruchamia JS + pytest, kod ≠0 gdy coś padnie. `requirements-dev.txt` – pytest, psycopg2-binary, requests.

## Środowisko i pułapki
- Windows, Git Bash. Node 22.21, Python 3.11, PostgreSQL 17 (serwis działa, `psql`: `/c/Program Files/PostgreSQL/17/bin/psql.exe`).
- Dane do bazy w `pl-preview-bot/.env` (ładuj: `set -a; . ./.env; set +a`). Nigdy nie wypisuj zawartości ani haseł.
- Testy DB tylko na bazie `pl_preview_test`, nigdy `pl_preview`.
- Node 22.21: `node --test tests/js/` nie rozwija katalogu – dlatego istnieje `tests/js/index.js`.
- Bez commitów git. Bez połączeń sieciowych w testach.

## Zasada oszczędności
Nie czytaj plików, których zadanie nie dotyczy. Raporty krótkie: bez wklejania pełnych wyjść komend.
Po zakończeniu zadania dopisz tu (sekcja niżej) maks. 2 linijki faktów przydatnych dla kolejnych zadań.

## Notatki z wykonanych zadań
- Zad. 1: infrastruktura testów gotowa (patrz mapa wyżej).
- Zad. 2: `tests/py/test_import_data.py` (24 testy, mocki requests/sleep, autouse blokada socket+psycopg2). `api_get` = 4 próby, 429 → sleep(Reset+1).
- Zad. 3: fixture `db` w `tests/py/conftest.py` (baza pl_preview_test, czysty schemat; `PL_TEST_PGPORT` nadpisuje port); `$1/$2` w SQL podmieniane na `%(home)s/%(away)s`.
- Git Bash: Python pisze do potoku w cp1250 – conftest wymusza UTF-8 na `sys.__stdout__`, inaczej grep polskich znaków nie działa.
- Zad. 4: `previews` ma `match_date/home_team/away_team`, FK `ON DELETE SET NULL` (migracja idempotentna na końcu `schema.sql`). `make_workflow.py` używa uuid5 z nazwy → eksport deterministyczny.
- Zad. 5: filtr tematów w `validate.js` = lista `FORBIDDEN` + regex `(?<!\p{L})…(?!\p{L})` flagi `iu`; testy w `tests/js/validate_topics.test.js` (JS razem 20 testów).
- Zad. 6: `make_workflow.py` ma `NODE_FILES` i `main(out_path)` (import bez skutków ubocznych); `tests/py/test_workflow_consistency.py` pilnuje JSON == generator. Duplikat JSON w katalogu głównym usunięty.
- Zad. 7: README.md/URUCHOMIENIE.md są w katalogu głównym repo (ścieżki w README z prefiksem `pl-preview-bot/`); opisane testy i ręczna migracja pl_preview.
