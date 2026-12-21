# Uruchomienie lokalne (Windows)

Instrukcja krok po kroku dla wersji lokalnej: PostgreSQL 17 i n8n na tym samym komputerze.
Ogólny opis projektu jest w [README.md](README.md).

## Wymagania
| Co | Wersja | Uwagi |
|---|---|---|
| PostgreSQL | 17 | serwis Windows `postgresql-x64-17`, port 5432 |
| Python | 3.11+ | `pip install psycopg2-binary requests` (do testów: `requirements-dev.txt`) |
| Node.js | 22.x | n8n 2.x wymaga Node 24, dlatego używamy n8n 1.x |
| n8n | 1.123.104 | `npm install -g n8n@1.123.104` |
| Token football-data.org | plan Free | https://www.football-data.org/client/register |
| Klucz API Groq | plan Free | https://console.groq.com |
| Bot Telegram | — | token od @BotFather |

## 1. Plik `.env`
Dane dostępowe są w `pl-preview-bot/.env`. Plik jest w `.gitignore` i **nie trafia do repozytorium**.
Na nowym komputerze trzeba go założyć ręcznie:

```
PGHOST=localhost
PGPORT=5432
PGDATABASE=pl_preview
PGUSER=postgres
PGPASSWORD=<hasło użytkownika postgres>
DATABASE_URL=postgresql://postgres:<hasło>@localhost:5432/pl_preview
FOOTBALL_DATA_TOKEN=<token z football-data.org>
```

## 2. Baza danych
Instalacja PostgreSQL (jeśli go nie ma):
```powershell
winget install --id PostgreSQL.PostgreSQL.17
```

Założenie bazy i tabel (Git Bash, z folderu `pl-preview-bot`):
```bash
set -a; . ./.env; set +a
PSQL="/c/Program Files/PostgreSQL/17/bin/psql.exe"
"$PSQL" -d postgres -c "CREATE DATABASE pl_preview"
"$PSQL" -f sql/schema.sql
```
`schema.sql` używa `IF NOT EXISTS`, więc można go uruchamiać wielokrotnie.

### Migracja istniejącej bazy pl_preview
Bazy założone przed zmianą tabeli `previews` (kolumny `match_date`, `home_team`, `away_team`, klucz `fixture_id`
z `ON DELETE SET NULL` zamiast `ON DELETE CASCADE`) trzeba zaktualizować **ręcznie, jednorazowo** (nowa baza założona powyżej ma już aktualny schemat).
`schema.sql` zawiera migrację idempotentną: dodaje brakujące kolumny, podmienia klucz obcy i uzupełnia dane meczu
w istniejących zapowiedziach. Ponowne uruchomienie niczego nie psuje.

Git Bash, z folderu `pl-preview-bot`. Najpierw kopia zapasowa (zapisywana poza repozytorium, w katalogu domowym):
```bash
set -a; . ./.env; set +a
PSQL="/c/Program Files/PostgreSQL/17/bin/psql.exe"
"/c/Program Files/PostgreSQL/17/bin/pg_dump.exe" -d pl_preview -F c -f ~/pl_preview_backup.dump
"/c/Program Files/PostgreSQL/17/bin/psql.exe" -d pl_preview -f sql/schema.sql   # ręcznie, jednorazowo
```
Kontrola: `"$PSQL" -d pl_preview -c "\d previews"` powinno pokazać nowe kolumny i `ON DELETE SET NULL`.
Przywrócenie z kopii w razie problemów:
```bash
"/c/Program Files/PostgreSQL/17/bin/pg_restore.exe" -d pl_preview --clean ~/pl_preview_backup.dump
```

## 3. Import danych z football-data.org
Git Bash, z folderu `pl-preview-bot`:
```bash
set -a; . ./.env; set +a
PYTHONIOENCODING=utf-8 python scripts/import_data.py
```

PowerShell, z folderu `pl-preview-bot`:
```powershell
Get-Content .env | Where-Object { $_ -match '^\w+=' } | ForEach-Object { $k, $v = $_ -split '=', 2; Set-Item "env:$k" $v }
python scripts/import_data.py
```

Skrypt pobiera bieżący sezon i 4 poprzednie oraz terminarz na 14 dni do przodu. Trwa około minuty,
bo między zapytaniami czeka 7 s (limit planu Free). Plan Free daje dostęp tylko do kilku ostatnich sezonów,
więc starsze są pomijane z komunikatem `HTTP 403`. To normalne.

**Import trzeba powtarzać przed każdą kolejką** (np. w czwartek), żeby w `matches` były najnowsze wyniki,
a w `fixtures` aktualny terminarz. Ponowne uruchomienie nie tworzy duplikatów.

Szybka kontrola:
```bash
"$PSQL" -c "SELECT season, count(*) FROM matches GROUP BY 1 ORDER BY 1"
"$PSQL" -c "SELECT match_date, kickoff, home_team, away_team FROM fixtures ORDER BY 1, 2"
```

## 4. n8n
Start (w osobnym terminalu, okno musi zostać otwarte):
```powershell
n8n start
```
Panel: http://localhost:5678. Przy pierwszym uruchomieniu zakłada się lokalne konto właściciela.

### Import workflow
*Workflows → Create Workflow → menu „…” → Import from File* → `pl-preview-bot/n8n/premier_league_preview_bot.json`.

### Credentials
| Węzły | Typ credentials | Wartości |
|---|---|---|
| Sprawdź terminarz, Pobierz najbliższe mecze, Pobierz statystyki z bazy, Zapisz zapowiedź w bazie | Postgres | Host `localhost`, Database `pl_preview`, User `postgres`, hasło z `.env`, Port `5432`, SSL: disable |
| Wywołaj AI (Groq) | Header Auth | Name `Authorization`, Value = `Bearer <klucz Groq>` (słowo Bearer, spacja, klucz) |
| Wyślij zapowiedź na Telegram, Alert na Telegram, Raport na Telegram, Alert globalny | Telegram API | token bota |

Credentials zakłada się raz, a w kolejnych węzłach wybiera z listy.

### `chatId` w węzłach Telegram
1. Napisz dowolną wiadomość do swojego bota.
2. Otwórz `https://api.telegram.org/bot<TOKEN>/getUpdates`.
3. Wartość z `"chat":{"id": ...}` wpisz jako `chatId` w czterech węzłach Telegram.

### Error workflow
*Settings → Error workflow* → wskaż ten sam workflow (uruchamia ścieżkę „Błąd workflow”).

## 5. Uruchomienie
Kliknij *Execute workflow* przy węźle „Start ręczny (demo)”.

Węzeł „Pobierz najbliższe mecze” bierze tylko mecze z **7 dni** (dzień uruchomienia + 6). Jeśli najbliższa kolejka jest dalej,
zapowiedzi nie będzie, a na Telegram przyjdzie alert. Na pierwszy przebieg możesz dopisać `LIMIT 1` przed średnikiem
(po teście usuń).

Na początku przebiegu przychodzi raport, jeśli jakiś mecz nie dostanie nowej zapowiedzi: ma ją już w bazie
albo drużyna nie ma meczu w terminarzu (nie gra w tym tygodniu lub trzeba odświeżyć dane, punkt 3).

Automatyczne uruchamianie w piątki o 9:00: przełącznik *Active* w prawym górnym rogu.
Działa tylko wtedy, gdy n8n jest uruchomione, a komputer włączony.

## 6. Sprawdzenie wyniku
Zapytanie korzysta z kolumn `match_date`, `home_team`, `away_team` w `previews`. Baza założona przed tą zmianą
wymaga wcześniej migracji (punkt 2, „Migracja istniejącej bazy pl_preview”).
```bash
"$PSQL" -c "SELECT p.created_at, p.match_date, p.home_team, p.away_team, p.predicted_result, p.attempts, left(p.preview, 80)
            FROM previews p ORDER BY p.created_at DESC"
```

Mecz z wpisem w `previews` jest przy kolejnym uruchomieniu pomijany. Żeby wygenerować zapowiedź ponownie,
usuń jego wiersz: `DELETE FROM previews WHERE fixture_id = <id>;`

## Testy
Testy działają lokalnie, bez sieci. Testy SQL używają osobnej bazy `pl_preview_test`, nigdy `pl_preview`.
Wymagania:
- uruchomiony PostgreSQL 17 (serwis `postgresql-x64-17`),
- plik `.env` z danymi połączenia (używane są `PGHOST`, `PGPORT`, `PGUSER`, `PGPASSWORD`; nazwa bazy jest stała),
- rola z `.env` z prawem `CREATE DATABASE` (baza `pl_preview_test` zakłada się sama) albo wcześniej utworzona baza:
  `"$PSQL" -d postgres -c "CREATE DATABASE pl_preview_test"`.

Git Bash, z folderu `pl-preview-bot`:
```bash
pip install -r requirements-dev.txt
python run_tests.py
```
Wynik: podsumowanie `JS: OK/FAIL`, `Python: OK/FAIL` i kod wyjścia 0 tylko wtedy, gdy oba zestawy przeszły.
Pojedyncze zestawy: `node --test tests/js/` oraz `python -m pytest tests/py -q`.
Gdy baza jest niedostępna, testy SQL kończą się błędem „baza testowa niedostępna” (inny port do testów: zmienna `PL_TEST_PGPORT`).

Po zmianie plików w `n8n/nodes/` trzeba zregenerować eksport: `python build/make_workflow.py`
(test spójności wykryje nieaktualny JSON).

## Najczęstsze problemy
| Objaw | Przyczyna / rozwiązanie |
|---|---|
| Workflow kończy się bez zapowiedzi | brak meczów w oknie 7 dni (patrz punkt 5) albo wszystkie mają już wpis w `previews` |
| `connection refused` w węźle Postgres | serwis nie działa: `Start-Service postgresql-x64-17` (PowerShell jako administrator) |
| `password authentication failed` | złe hasło w credentials Postgres, porównaj z `.env` |
| HTTP 401 w „Wywołaj AI (Groq)” | zły klucz, brak `Bearer ` przed kluczem albo Name inny niż `Authorization` |
| HTTP 429 w „Wywołaj AI (Groq)” | limit darmowego planu; sprawdź https://console.groq.com/settings/limits, ew. wydłuż „Odczekaj (limit Groq)” |
| Telegram `chat not found` | zły `chatId` albo do bota nie wysłano jeszcze żadnej wiadomości |
| `n8n` wymaga nowszego Node | zainstalowano n8n 2.x, potrzebna jest wersja `n8n@1.123.104` |
| Brak danych o drużynie | nazwa w `fixtures` nie pasuje do `matches`; ponów import |
