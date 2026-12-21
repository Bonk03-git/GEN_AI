# Instrukcja dla zespołu

Bot co piątek o 9:00 bierze mecze Premier League z całego tygodnia (7 dni), prosi AI o zapowiedź każdego z nich,
sprawdza odpowiedź z danymi w bazie i wysyła ją na Telegram.

```
baza danych → prompt → AI (Groq) → kontrola odpowiedzi → zapis w bazie → Telegram
                  ↑                        │
                  └── błąd: do 2 powtórek ─┘ → nadal źle: alert na Telegram
```

Każdy uruchamia bota **u siebie**, na własnej bazie i własnych kluczach. Przez GitHub dzielimy się tylko kodem.

## Co się ostatnio zmieniło

| Zmiana | Co to oznacza dla Ciebie |
|---|---|
| AI: **Groq** zamiast Claude (model `openai/gpt-oss-120b`) | wystarczy darmowe konto, potrzebny jest klucz Groq |
| Węzeł „Wywołaj Claude (AI)” nazywa się teraz **„Wywołaj AI (Groq)”** | w n8n trzeba zaimportować workflow od nowa |
| Nowy węzeł **„Odczekaj (limit Groq)”** | bot czeka 20 s przed każdym zapytaniem, żeby zmieścić się w darmowym limicie |
| Zapowiedzi pamiętają datę i drużyny | starą bazę trzeba zaktualizować (patrz `URUCHOMIENIE.md`, punkt 2) |
| Dokładniejszy filtr zakazanych tematów | AI nie może pisać o kontuzjach, składach, trenerach i transferach, bo nie ma ich w bazie |
| Zapowiedzi na **cały tydzień** zamiast 3 dni | w piątek dostajesz mecze od piątku do czwartku |
| Nowe węzły **„Sprawdź terminarz”, „Raport terminarza”, „Raport na Telegram”** | bot pisze, których meczów nie opisze i dlaczego; trzeba zaimportować workflow od nowa |
| Testy automatyczne | jedna komenda sprawdza, czy zmiana niczego nie zepsuła |

## Pierwsze uruchomienie

Pełne komendy są w [URUCHOMIENIE.md](URUCHOMIENIE.md). W skrócie:

1. **Pobierz projekt:** `git clone https://github.com/Bonk03-git/GEN_AI.git`
2. **Zainstaluj:** PostgreSQL 17, Python 3.11+, Node.js 22 i n8n (`npm install -g n8n@1.123.104`).
3. **Załóż darmowe konta i skopiuj klucze:**
   - https://www.football-data.org/client/register (wyniki i terminarz)
   - https://console.groq.com → *API Keys* → *Create API Key* (AI)
   - Telegram: czat z `@BotFather` → `/newbot` (token bota)
4. **Utwórz plik `pl-preview-bot/.env`** według wzoru z `URUCHOMIENIE.md`, punkt 1.
5. **Załóż bazę i zaimportuj dane** (punkty 2 i 3).
6. **Uruchom n8n:** `n8n start`, potem otwórz http://localhost:5678 i zaimportuj
   `pl-preview-bot/n8n/premier_league_preview_bot.json` (*Create Workflow* → „…” → *Import from File*).

### Podpięcie kluczy w n8n
Po imporcie klucze są puste. W każdym węźle z tabeli wybierz z listy swój credential albo utwórz nowy:

| Węzły | Typ | Co wpisać |
|---|---|---|
| Sprawdź terminarz<br>Pobierz najbliższe mecze<br>Pobierz statystyki z bazy<br>Zapisz zapowiedź w bazie | Postgres | Host `localhost`, Database **`pl_preview`**, User `postgres`, Port `5432`, hasło z `.env` |
| Wywołaj AI (Groq) | Header Auth | Name `Authorization`, Value `Bearer <klucz Groq>` |
| Wyślij zapowiedź na Telegram<br>Alert na Telegram<br>Raport na Telegram<br>Alert globalny | Telegram | token bota, a w samym węźle `chatId` |

## Codzienne używanie

1. **Przed każdą kolejką** (np. w czwartek) odśwież dane: `scripts/import_data.py` (`URUCHOMIENIE.md`, punkt 3).
2. Uruchom `n8n start` i zostaw okno otwarte.
3. Kliknij *Execute workflow* przy „Start ręczny (demo)” albo włącz *Active*, żeby bot działał sam w piątki o 9:00.

- **Nie masz Telegrama?** Wyłącz 4 węzły Telegram (kliknij węzeł i naciśnij `D`). Wynik zobaczysz w węźle „Waliduj odpowiedź AI”.
- **Test na jednym meczu:** w „Pobierz najbliższe mecze” dopisz `LIMIT 1` przed średnikiem, a po teście usuń.
- **Mecz opisany raz jest potem pomijany**, a bot informuje o tym na Telegramie. Żeby powtórzyć zapowiedź, usuń jej wiersz z tabeli `previews`.

## Jak wprowadzać zmiany

> **Zmiany zrobione w oknie n8n nie trafiają do repozytorium.** Plik workflow tworzy skrypt, więc zmieniamy kod, a nie JSON.

| Chcę zmienić | Plik w `pl-preview-bot/` |
|---|---|
| treść polecenia dla AI | `n8n/nodes/build_prompt.js` |
| zasady kontroli odpowiedzi | `n8n/nodes/validate.js` |
| tekst alertu | `n8n/nodes/alert.js` |
| tekst raportu o pominiętych meczach | `n8n/nodes/schedule_report.js` |
| zapytania do bazy | `n8n/nodes/*.sql` |
| model AI, węzły i połączenia | `build/make_workflow.py` |

1. Pobierz najnowszą wersję i utwórz własną gałąź:
   ```bash
   git checkout main
   git pull
   git checkout -b moja-zmiana
   ```
2. Zmień kod, a potem w folderze `pl-preview-bot` wygeneruj workflow i uruchom testy:
   ```bash
   pip install -r requirements-dev.txt   # tylko za pierwszym razem
   python build/make_workflow.py
   python run_tests.py
   ```
   Na końcu ma być `JS: OK` i `Python: OK`.
3. Zaimportuj nowy plik do n8n i sprawdź, czy działa.
4. Wyślij zmianę:
   ```bash
   git add <zmienione pliki>
   git commit -m "Krótki opis zmiany"
   git push -u origin moja-zmiana
   ```
5. Na GitHubie otwórz *Pull request* i poproś kogoś o sprawdzenie przed połączeniem z `main`.

Do wysyłania gałęzi potrzebne jest zaproszenie do repozytorium. Poproś o nie właściciela.

## Bezpieczeństwo

**Repozytorium jest publiczne.** Haseł, kluczy i tokenów nie wpisuj do kodu, opisów ani zrzutów ekranu.
Ich miejsce jest tylko w `.env` (git go pomija) i w credentials n8n.
Jeśli klucz wycieknie, od razu go unieważnij i utwórz nowy. Samo usunięcie z repo nie wystarczy, bo zostaje w historii.

## Gdy coś nie działa

| Objaw | Rozwiązanie |
|---|---|
| `Credentials not found` | w węźle nie wybrano credential, wskaż swój z listy |
| `relacja "fixtures" nie istnieje` | w credential Postgres zmień Database z `postgres` na `pl_preview` |
| błąd 401 w „Wywołaj AI (Groq)” | Value musi mieć postać `Bearer`, spacja, klucz |
| błąd 429 w „Wywołaj AI (Groq)” | przekroczony limit Groq, odczekaj chwilę i spróbuj ponownie |
| workflow kończy się od razu, bez zapowiedzi | brak meczów w ciągu 7 dni, nieaktualny terminarz albo mecze są już opisane; powód jest w raporcie na Telegramie |

Więcej: „Najczęstsze problemy” w [URUCHOMIENIE.md](URUCHOMIENIE.md).
