# Uruchomienie lokalne (Windows)

Instrukcja krok po kroku dla wersji lokalnej: PostgreSQL 17 i n8n na tym samym komputerze.
Ogólny opis projektu jest w [README.md](README.md).

## Wymagania
| Co | Wersja | Uwagi |
|---|---|---|
| PostgreSQL | 17 | serwis Windows `postgresql-x64-17`, port 5432 |
| Python | 3.11+ | `pip install psycopg2-binary requests` |
| Node.js | 22.x | n8n 2.x wymaga Node 24, dlatego używamy n8n 1.x |
| n8n | 1.123.104 | `npm install -g n8n@1.123.104` |
| Token football-data.org | plan Free | https://www.football-data.org/client/register |
| Klucz API Anthropic | — | https://console.anthropic.com |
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
| Pobierz najbliższe mecze, Pobierz statystyki z bazy, Zapisz zapowiedź w bazie | Postgres | Host `localhost`, Database `pl_preview`, User `postgres`, hasło z `.env`, Port `5432`, SSL: disable |
| Wywołaj Claude (AI) | Header Auth | Name `x-api-key`, Value = klucz API Anthropic |
| Wyślij zapowiedź na Telegram, Alert na Telegram, Alert globalny | Telegram API | token bota |

Credentials zakłada się raz, a w kolejnych węzłach wybiera z listy.

### `chatId` w węzłach Telegram
1. Napisz dowolną wiadomość do swojego bota.
2. Otwórz `https://api.telegram.org/bot<TOKEN>/getUpdates`.
3. Wartość z `"chat":{"id": ...}` wpisz jako `chatId` w trzech węzłach Telegram.

### Error workflow
*Settings → Error workflow* → wskaż ten sam workflow (uruchamia ścieżkę „Błąd workflow”).

## 5. Uruchomienie
Kliknij *Execute workflow* przy węźle „Start ręczny (demo)”.

Węzeł „Pobierz najbliższe mecze” bierze tylko mecze z **najbliższych 3 dni**. Jeśli najbliższa kolejka jest dalej,
workflow kończy się bez zapowiedzi. Do testów zmień w tym węźle `CURRENT_DATE + 3` na np. `CURRENT_DATE + 7`,
a na pierwszy przebieg możesz dopisać `LIMIT 1` przed średnikiem. Po testach przywróć `+ 3`.

Automatyczne uruchamianie w piątki o 9:00: przełącznik *Active* w prawym górnym rogu.
Działa tylko wtedy, gdy n8n jest uruchomione, a komputer włączony.

## 6. Sprawdzenie wyniku
```bash
"$PSQL" -c "SELECT p.created_at, f.home_team, f.away_team, p.predicted_result, p.attempts, left(p.preview, 80)
            FROM previews p JOIN fixtures f ON f.id = p.fixture_id ORDER BY p.created_at DESC"
```

Mecz z wpisem w `previews` jest przy kolejnym uruchomieniu pomijany. Żeby wygenerować zapowiedź ponownie,
usuń jego wiersz: `DELETE FROM previews WHERE fixture_id = <id>;`

## Najczęstsze problemy
| Objaw | Przyczyna / rozwiązanie |
|---|---|
| Workflow kończy się bez zapowiedzi | brak meczów w oknie 3 dni (patrz punkt 5) albo wszystkie mają już wpis w `previews` |
| `connection refused` w węźle Postgres | serwis nie działa: `Start-Service postgresql-x64-17` (PowerShell jako administrator) |
| `password authentication failed` | złe hasło w credentials Postgres, porównaj z `.env` |
| HTTP 401 w „Wywołaj Claude (AI)” | zły klucz API albo Name nagłówka inny niż `x-api-key` |
| Telegram `chat not found` | zły `chatId` albo do bota nie wysłano jeszcze żadnej wiadomości |
| `n8n` wymaga nowszego Node | zainstalowano n8n 2.x, potrzebna jest wersja `n8n@1.123.104` |
| Brak danych o drużynie | nazwa w `fixtures` nie pasuje do `matches`; ponów import |
