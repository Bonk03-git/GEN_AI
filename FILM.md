# Film: scenariusz i instrukcja

Cel: 2–3 minuty, system pokazany od początku do końca i jeden obsłużony błąd.
Jedno uruchomienie bota pokazuje oba wymagania: AI celowo się myli, kontrola to wykrywa, druga próba przechodzi,
a zapowiedź trafia do bazy i na Telegram.

## 1. Przygotowanie (ok. 15 min przed nagraniem)

1. **Odśwież dane:** `scripts/import_data.py` (`URUCHOMIENIE.md`, punkt 3).
   Zapisz sobie liczbę meczów. Jeśli jest inna niż 1299, popraw ją na slajdzie 1.
2. **n8n**, w aktualnym workflow:
   - „Pobierz najbliższe mecze”: ostatnia linia `ORDER BY f.match_date, f.kickoff LIMIT 1;`
   - „Zbuduj prompt”: `const DEMO_BREAK = true;`
   - zapisz (`Ctrl+S`) i zamknij panel węzła, żeby było widać cały schemat.
3. **pgAdmin**, baza `pl_preview`, *Query Tool* w dwóch kartach:
   ```sql
   -- karta 1: dane
   SELECT season, count(*) AS mecze FROM matches GROUP BY season ORDER BY season;
   ```
   ```sql
   -- karta 2: wynik (uruchom dopiero na filmie)
   SELECT home_team, away_team, predicted_result, confidence, attempts, created_at
   FROM previews ORDER BY created_at DESC LIMIT 3;
   ```
4. **Otwórz okna w tej kolejności:** slajdy (pełny ekran), pgAdmin, n8n, Telegram (web.telegram.org, czat z botem).
5. **Zrób jedną próbę na sucho.** Zużywa jeden mecz: następne uruchomienie weźmie kolejny.

### Czego nie może być widać
- pliku `.env`, okna credentials w n8n, tokenów i kluczy,
- wnętrza węzłów Telegram (jest tam `chatId`),
- prywatnych czatów i powiadomień: włącz tryb „Nie przeszkadzać” w Windows.

## 2. Scenariusz

Tekst ma ok. 250 słów, czyli około 2 minuty czytania. Czasy są orientacyjne.

### 0:00–0:25 · Slajd 1
**Ekran:** slajd 1; kursorem przejdź po krokach 1–8.

> „To Premier League Match Preview Bot. Zapowiedź meczu wymaga zebrania formy drużyn i historii ich spotkań, a samo AI
> bez danych potrafi zmyślać wyniki i kontuzje. Dlatego u nas fakty liczy baza danych, AI tylko układa z nich tekst,
> a bot sprawdza odpowiedź, zanim ją wyśle.”

### 0:25–0:45 · pgAdmin, karta 1
**Ekran:** uruchom zapytanie, pokaż liczbę meczów w sezonach.

> „Źródłem danych jest PostgreSQL. Mamy tu około tysiąca trzystu meczów z czterech sezonów, pobranych z serwisu
> football-data.org. W osobnych tabelach są terminarz i gotowe zapowiedzi.”

### 0:45–1:10 · n8n, cały schemat
**Ekran:** przesuwaj kursor po węzłach od lewej, bez otwierania ich.

> „Scenariusz działa w n8n. Startuje w piątek o dziewiątej i bierze mecze z całego tygodnia. Dla każdego liczy formę
> z pięciu ostatnich spotkań i bilans bezpośredni, buduje polecenie, pyta model AI przez Groq i sprawdza odpowiedź.
> Dolna ścieżka obsługuje błędy.”

### 1:10–1:35 · Uruchomienie
**Ekran:** *Execute workflow* przy „Start ręczny (demo)”. Pokaż raport na Telegramie i wróć do n8n.

> „Na potrzeby filmu uruchamiam bota ręcznie, dla jednego meczu, i celowo każę AI podać złą liczbę. Najpierw przychodzi
> raport: bot informuje, które mecze pomija i dlaczego. Teraz czeka dwadzieścia sekund, żeby zmieścić się w darmowym
> limicie Groq.”

*Czekanie wytnij w montażu.*

### 1:35–2:05 · Błąd i ponowienie
**Ekran:** po zakończeniu otwórz „Waliduj odpowiedź AI”, wybierz pierwsze uruchomienie (*1 of 2*) i pokaż
`valid: false` oraz `errors`. Potem przełącz na drugie (*2 of 2*), gdzie jest `valid: true`.

> „Pierwsza odpowiedź została odrzucona: liczba wygranych podana przez AI nie zgadza się z bazą. Bot odesłał modelowi
> opis błędu i poprosił o poprawkę. Druga odpowiedź przeszła kontrolę. Gdyby zawiodły trzy próby, na Telegram
> przyszedłby alert z powodem.”

### 2:05–2:25 · Wynik
**Ekran:** Telegram: zapowiedź i dopisek „prób AI: 2”. Potem pgAdmin, karta 2, uruchom zapytanie: `attempts` = 2.

> „Gotowa zapowiedź jest na Telegramie, z typem wyniku i informacją, że potrzebne były dwie próby. Ten sam wynik
> zapisał się w bazie, więc bot nie opisze tego meczu drugi raz.”

### 2:25–2:50 · Slajd 2
**Ekran:** slajd 2.

> „Bot ma też ograniczenia. Porównuje z bazą trzy liczby kontrolne, ale nie każdą liczbę w tekście, a filtr zakazanych
> tematów nie zna wszystkich odmian słów. Dane trzeba odświeżać przed każdą kolejką, a limit API wydłuża działanie.
> Dziękujemy za uwagę.”

## 3. Nagranie

1. Nagrywaj cały ekran: *Narzędzie Wycinanie* (`Win + Shift + R`) z włączonym mikrofonem albo OBS Studio.
2. Powiększ widok: n8n i pgAdmin na ok. 125% (`Ctrl` + `+`), żeby tekst był czytelny.
3. Nagraj fragmenty osobno, np. slajdy, bazę i przebieg bota. Łatwiej powtórzyć jeden fragment niż całość.
4. Przebieg bota (1:10–2:25) nagraj jednym ciągiem, żeby widać było, że to jedno uruchomienie.

**Montaż (np. Clipchamp w Windows 11):** wytnij oba 20-sekundowe czekania, dodaj napis „przyspieszone” w miejscu cięcia
i sprawdź, czy całość ma 2:00–3:00.

### Gdy coś pójdzie nie tak
| Objaw | Co zrobić |
|---|---|
| „prób AI: 1”, brak odrzucenia | AI nie wykonało polecenia z błędem; uruchom ponownie, bot weźmie kolejny mecz |
| przyszedł alert zamiast zapowiedzi | trzy próby zawiodły; to też poprawna obsługa błędu, ale do filmu uruchom ponownie |
| „nie wykryto żadnego meczu” | brak meczów w ciągu 7 dni albo nieaktualny terminarz, odśwież dane |
| sam raport, bez zapowiedzi | wszystkie mecze z okna są już opisane |

## 4. Po nagraniu

1. W n8n usuń `LIMIT 1`, ustaw `DEMO_BREAK = false` i zapisz.
2. Obejrzyj film pod kątem kluczy, haseł i prywatnych danych.
3. Wrzuć na YouTube jako **Niepubliczny** (działa z linkiem) albo Publiczny. **Prywatnego** prowadzący nie otworzy.
4. Sprawdź link w oknie incognito i wpisz go w `README.md`.

## Lista kontrolna
- [ ] długość 2–3 minuty
- [ ] widać bazę z danymi, przebieg w n8n i wiadomość na Telegramie
- [ ] widać odrzuconą odpowiedź AI i udaną drugą próbę
- [ ] nie widać kluczy, haseł, `.env` ani `chatId`
- [ ] link działa w oknie incognito
