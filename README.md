# Premier League Match Preview Bot

Automatyczne zapowiedzi meczów Premier League. Bot liczy formę drużyn i bilans bezpośrednich spotkań
w bazie PostgreSQL/Supabase, prosi Claude o napisanie zapowiedzi wyłącznie na podstawie tych faktów,
**sprawdza odpowiedź AI z danymi z bazy** i wysyła wynik na Telegram.

## Zawartość repo
| Plik | Opis |
|---|---|
| `n8n/premier_league_preview_bot.json` | Eksport workflow n8n (17 węzłów) – importuj przez *Import from file* |
| `n8n/nodes/*` | Kod węzłów (SQL i JS) w osobnych plikach, żeby dało się je czytać i testować |
| `sql/schema.sql` | Schemat bazy: `matches`, `fixtures`, `previews` |
| `scripts/import_data.py` | Import wyników i terminarza z API football-data.org do bazy |
| `build/` | Generator JSON-a i testy węzłów (`node build/test_nodes.js`) |

## Uruchomienie
Szczegółowa instrukcja dla wersji lokalnej (Windows, PostgreSQL 17, n8n 1.x): [URUCHOMIENIE.md](URUCHOMIENIE.md).

1. Utwórz projekt Supabase (albo zwykły Postgres) i wykonaj `sql/schema.sql`.
2. Załóż darmowy token na football-data.org (plan Free obejmuje Premier League, 10 zapytań/min).  
   `pip install psycopg2-binary requests`, potem  
   `FOOTBALL_DATA_TOKEN="..." DATABASE_URL="postgresql://..." python scripts/import_data.py`  
   Skrypt pobiera bieżący sezon i 4 poprzednie (`--seasons N`); sezony niedostępne w Twoim planie pomija. Uruchamiaj go cyklicznie (np. cron albo GitHub Actions co tydzień przed piątkiem), żeby baza i terminarz były aktualne.
3. W n8n: *Import from file* → `n8n/premier_league_preview_bot.json`.
4. Podmień credentials (węzły z `REPLACE_ME`): Postgres, nagłówek `x-api-key` dla Anthropic
   (Header Auth: Name `x-api-key`, Value = klucz), Telegram Bot; wpisz `chatId` w trzech węzłach Telegram.
5. W *Settings → Error workflow* wskaż ten sam workflow (aktywuje ścieżkę „Błąd workflow”).
6. Kliknij *Execute workflow* przy „Start ręczny (demo)”.

Uwaga: `fixtures` zawiera tylko mecze z 3 najbliższych dni. Jeśli w terminarzu nic nie ma, workflow kończy się bez zapowiedzi.

## Scenariusz (kroki)
1. Wyzwalacz: harmonogram (piątek 9:00) lub ręczny start
2. Postgres: najbliższe mecze bez zapowiedzi
3. Pętla po meczach
4. Postgres: forma 5 ostatnich meczów obu drużyn + bilans 10 ostatnich H2H
5. Code: budowa promptu z faktami
6. HTTP Request: Claude (retry ×3, timeout 30 s)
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
- **Alert po błędzie API:** w credentials Anthropic wpisz zły klucz. Po 3 próbach zobaczysz alert na Telegramie.

## Nie testowane na żywo
Kod SQL i węzły Code przetestowałem lokalnie na Postgresie z danymi syntetycznymi. Import z API football-data.org (przetestowany na atrapie odpowiedzi zgodnej z dokumentacją v4),
węzły Telegram i wywołanie API Claude trzeba sprawdzić u siebie przy pierwszym uruchomieniu.
