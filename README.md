# Premier League Match Preview Bot

Bot, który sam pisze zapowiedzi meczów Premier League i wysyła je na Telegram.

> 📖 **Instrukcja obsługi: [INSTRUKCJA.md](INSTRUKCJA.md)** (w katalogu głównym repo).
> Szczegółowa instalacja na Windows, z komendami: [URUCHOMIENIE.md](URUCHOMIENIE.md).

## Na czym polega rozwiązanie
**Problem:** AI dobrze pisze teksty, ale potrafi zmyślać wyniki, kontuzje czy składy.

**Pomysł:** fakty liczy baza danych, AI tylko układa z nich tekst, a bot sprawdza odpowiedź przed wysłaniem.

1. **Dane:** skrypt pobiera wyniki i terminarz z football-data.org do bazy PostgreSQL.
2. **Start:** w każdy piątek o 9:00 (albo ręcznie) n8n wybiera mecze z najbliższych 3 dni.
3. **Fakty:** baza liczy formę obu drużyn z 5 ostatnich meczów i bilans do 10 ostatnich bezpośrednich spotkań.
4. **Tekst:** model `gpt-oss-120b` (darmowe API Groq) pisze zapowiedź i typuje wynik na podstawie tych danych.
5. **Kontrola:** bot sprawdza format i długość tekstu, nazwy drużyn, zakazane tematy oraz to, czy kontrolne liczby podane przez AI zgadzają się z bazą.
6. **Wynik:** poprawna zapowiedź trafia do bazy i na Telegram. Błędną AI poprawia maksymalnie 2 razy, a jeśli to nie pomoże, przychodzi alert.

**Technologie:** n8n, PostgreSQL, Groq, Telegram, Python, JavaScript.

## Zawartość repo
Ścieżki w tym pliku są podane względem katalogu głównego repo. Komendy uruchamiamy z katalogu `pl-preview-bot/`.

| Plik | Opis |
|---|---|
| `pl-preview-bot/n8n/premier_league_preview_bot.json` | Eksport workflow n8n (18 węzłów) – importuj przez *Import from file* |
| `pl-preview-bot/n8n/nodes/` | Kod węzłów (SQL i JS) w osobnych plikach, żeby dało się je czytać i testować |
| `pl-preview-bot/sql/schema.sql` | Schemat bazy (tabele matches, fixtures, previews) z migracją istniejącej bazy |
| `pl-preview-bot/scripts/import_data.py` | Import wyników i terminarza z API football-data.org do bazy |
| `pl-preview-bot/build/make_workflow.py` | Generator JSON-a workflow z plików w n8n/nodes/ (wynik deterministyczny) |
| `pl-preview-bot/tests/js/` | Testy węzłów Code (node --test) |
| `pl-preview-bot/tests/py/` | Testy pytest: import danych, zapytania SQL na bazie testowej, migracja, spójność eksportu |
| `pl-preview-bot/run_tests.py` | Uruchamia wszystkie testy (JS i Python) |
| `pl-preview-bot/requirements-dev.txt` | Zależności do testów (pytest, psycopg2-binary, requests) |

### Historia zapowiedzi w `previews`
Tabela `previews` przechowuje też `match_date`, `home_team` i `away_team`, a klucz `fixture_id` ma `ON DELETE SET NULL`.
Import usuwa rozegrane mecze z `fixtures`, ale zapowiedzi zostają (z `fixture_id` = NULL i danymi meczu).
Istniejącą bazę aktualizuje się jednorazowo – patrz [URUCHOMIENIE.md](URUCHOMIENIE.md), sekcja „Migracja istniejącej bazy pl_preview”.

## Uruchomienie
Szczegółowa instrukcja dla wersji lokalnej (Windows, PostgreSQL 17, n8n 1.x): [URUCHOMIENIE.md](URUCHOMIENIE.md).

1. Utwórz projekt Supabase (albo zwykły Postgres) i wykonaj `pl-preview-bot/sql/schema.sql`.
2. Załóż darmowy token na football-data.org (plan Free obejmuje Premier League, 10 zapytań/min).  
   `pip install psycopg2-binary requests`, potem z katalogu `pl-preview-bot/`:  
   `FOOTBALL_DATA_TOKEN="..." DATABASE_URL="postgresql://..." python scripts/import_data.py`  
   Skrypt pobiera bieżący sezon i 4 poprzednie (`--seasons N`); sezony niedostępne w Twoim planie pomija. Uruchamiaj go cyklicznie (np. cron albo GitHub Actions co tydzień przed piątkiem), żeby baza i terminarz były aktualne.
3. W n8n: *Import from file* → `pl-preview-bot/n8n/premier_league_preview_bot.json`.
4. Podmień credentials (węzły z `REPLACE_ME`): Postgres, klucz Groq
   (Header Auth: Name `Authorization`, Value = `Bearer <klucz>`), Telegram Bot; wpisz `chatId` w trzech węzłach Telegram.
5. W *Settings → Error workflow* wskaż ten sam workflow (aktywuje ścieżkę „Błąd workflow”).
6. Kliknij *Execute workflow* przy „Start ręczny (demo)”.

Uwaga: `fixtures` zawiera tylko mecze z 3 najbliższych dni. Jeśli w terminarzu nic nie ma, workflow kończy się bez zapowiedzi.

## Testy
Wymagania: Node.js 22, Python 3.11+, uruchomiony PostgreSQL 17. Testy SQL korzystają z osobnej bazy `pl_preview_test`
(dane połączenia z `pl-preview-bot/.env`). Rola z `.env` musi mieć prawo `CREATE DATABASE` albo baza `pl_preview_test`
musi być wcześniej utworzona. Testy nigdy nie działają na bazie `pl_preview`.

Git Bash, z katalogu `pl-preview-bot/`:
```bash
pip install -r requirements-dev.txt
python run_tests.py
```
Skrypt uruchamia testy JS i Python, wypisuje podsumowanie i zwraca kod 0 tylko wtedy, gdy wszystko przeszło.
Szczegóły: [URUCHOMIENIE.md](URUCHOMIENIE.md), sekcja „Testy”.

## Scenariusz (kroki)
1. Wyzwalacz: harmonogram (piątek 9:00) lub ręczny start
2. Postgres: najbliższe mecze bez zapowiedzi
3. Pętla po meczach
4. Postgres: forma 5 ostatnich meczów obu drużyn + bilans 10 ostatnich H2H
5. Code: budowa promptu z faktami
6. Wait 20 s (limit darmowego planu Groq), potem HTTP Request: Groq (retry ×3, timeout 30 s)
7. Code: walidacja odpowiedzi (JSON, długość, nazwy drużyn, zakazane słowa, liczby „echo” vs baza)
8. IF: odpowiedź poprawna?
9. Postgres: zapis do `previews`
10. Telegram: wysyłka zapowiedzi

### Obsługa błędów
- HTTP Request: ponowienie ×3, a po porażce osobne wyjście błędu → alert
- Walidacja nieudana → „Ile prób zostało?” → ponowny prompt z listą błędów (2 ponowienia) → alert
- Brak danych o drużynie / błąd SQL → wyjście błędu → alert, pętla idzie do następnego meczu
- Error Trigger → alert globalny

## Scenariusz filmu (2–3 min)
| Czas | Ujęcie | Mówisz |
|---|---|---|
| 0:00–0:20 | Slajd 1 | Problem i idea: AI pisze tylko na faktach z bazy |
| 0:20–0:45 | Supabase, tabela `matches` | Skąd dane: 380 meczów na sezon z kilku sezonów, tabele fixtures i previews |
| 0:45–1:15 | n8n, widok całego workflow | Przejście po krokach 1–10 |
| 1:15–1:45 | Ręczny start, zapowiedź na Telegramie, nowy wiersz w `previews` | Działanie od początku do końca |
| 1:45–2:30 | **Demo błędu** (patrz niżej) | Walidacja odrzuca odpowiedź, ponowienie, alert |
| 2:30–2:50 | Slajd 2 | Gdzie AI się myli i wąskie gardła |

### Demo błędu – dwie opcje (pokaż co najmniej jedną)
- **Ponowienie po walidacji:** w węźle „Zbuduj prompt” zmień `DEMO_BREAK = false` na `true`. Pierwsza odpowiedź AI
  będzie miała błędną liczbę w polu `echo`, walidacja ją odrzuci, a druga próba przejdzie (w Telegramie „prób AI: 2”,
  w `previews.attempts` = 2). Po filmie przywróć `false`.
- **Alert po błędzie API:** w credentials Groq wpisz zły klucz. Po 3 próbach zobaczysz alert na Telegramie.

## Co zostało sprawdzone
- **Na żywo (grudzień 2026):** import z football-data.org (4 sezony, 1280 meczów), zapowiedzi przez API Groq,
  zapis do `previews` i wysyłka na Telegram, przy ręcznym uruchomieniu workflow.
- **Testami automatycznymi:** zapytania SQL, węzły Code, skrypt importu i spójność eksportu workflow (`python run_tests.py`).
- **Jeszcze nie na żywo:** automatyczny start w piątek o 9:00 oraz alerty o błędach (ponowienia po walidacji, błąd API, Error workflow).
