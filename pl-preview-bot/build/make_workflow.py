import json, uuid, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
N = root / "n8n" / "nodes"
rd = lambda f: (N / f).read_text(encoding="utf-8")
OUT = root / "n8n" / "premier_league_preview_bot.json"

# Węzeł -> plik źródłowy w n8n/nodes/ (jsCode dla Code, query dla Postgres). Używane też w testach.
NODE_FILES = {
    "Sprawdź terminarz": "schedule_check.sql",
    "Raport terminarza": "schedule_report.js",
    "Pobierz najbliższe mecze": "fixtures_query.sql",
    "Pobierz statystyki z bazy": "stats_query.sql",
    "Zbuduj prompt": "build_prompt.js",
    "Waliduj odpowiedź AI": "validate.js",
    "Przygotuj alert": "alert.js",
}

PG = {"postgres": {"id": "REPLACE_ME", "name": "Supabase Postgres"}}
TG = {"telegramApi": {"id": "REPLACE_ME", "name": "Telegram Bot"}}
GROQ = {"httpHeaderAuth": {"id": "REPLACE_ME", "name": "Groq API key (Authorization)"}}
MODEL = "openai/gpt-oss-120b"
# n8n domyślnie wysyła Markdown, a Telegram odrzuca wtedy tekst z niesparowanym "_" lub "*" (np. predicted_result).
# Dlatego wszędzie HTML, a znaki & i < w treści są zamieniane na encje (ESC).
TG_FIELDS = {"appendAttribution": False, "parse_mode": "HTML"}
ESC = ".replace(/&/g, '&amp;').replace(/</g, '&lt;')"

# Stałe ID (uuid5 z nazwy) -> deterministyczny eksport przy każdym uruchomieniu.
NS = uuid.uuid5(uuid.NAMESPACE_URL, "pl-preview-bot/n8n")
nodes = []
def add(name, type_, ver, params, pos, creds=None, **extra):
    n = {"parameters": params, "id": str(uuid.uuid5(NS, name)), "name": name, "type": type_,
         "typeVersion": ver, "position": pos}
    if creds: n["credentials"] = creds
    n.update(extra); nodes.append(n)

L = "Pętla po meczach"
add("Co piątek 9:00", "n8n-nodes-base.scheduleTrigger", 1.2,
    {"rule": {"interval": [{"field": "weeks", "triggerAtDay": [5], "triggerAtHour": 9}]}}, [0, 0])
add("Start ręczny (demo)", "n8n-nodes-base.manualTrigger", 1, {}, [0, 180])
# Raport o meczach, których bot nie opisze (pominięte / niewykryte). Zapytanie działa przed pętlą, więc widzi
# stan sprzed tego przebiegu; gałąź raportu leży wyżej, więc n8n (executionOrder v1) wykonuje ją pierwszą.
add("Sprawdź terminarz", "n8n-nodes-base.postgres", 2.5,
    {"operation": "executeQuery", "query": rd(NODE_FILES["Sprawdź terminarz"]), "options": {}}, [120, 90], PG)
add("Raport terminarza", "n8n-nodes-base.code", 2, {"jsCode": rd(NODE_FILES["Raport terminarza"])}, [480, -120])
add("Raport na Telegram", "n8n-nodes-base.telegram", 1.2, {
    "chatId": "REPLACE_WITH_CHAT_ID", "text": "={{ $json.text" + ESC + " }}",
    "additionalFields": TG_FIELDS}, [720, -180], TG,
    onError="continueRegularOutput")
add("Pobierz najbliższe mecze", "n8n-nodes-base.postgres", 2.5,
    {"operation": "executeQuery", "query": rd(NODE_FILES["Pobierz najbliższe mecze"]), "options": {}}, [300, 90], PG)
add(L, "n8n-nodes-base.splitInBatches", 3, {"batchSize": 1, "options": {}}, [480, 90])
add("Pobierz statystyki z bazy", "n8n-nodes-base.postgres", 2.5,
    {"operation": "executeQuery", "query": rd(NODE_FILES["Pobierz statystyki z bazy"]),
     "options": {"queryReplacement": "={{ [ $json.home_team, $json.away_team ] }}"}},
    [720, 0], PG, onError="continueErrorOutput")
add("Zbuduj prompt", "n8n-nodes-base.code", 2, {"jsCode": rd(NODE_FILES["Zbuduj prompt"])}, [960, 0],
    onError="continueErrorOutput")
# Darmowy plan Groq: 8 tys. tokenów/min, jedno zapytanie to do ok. 2,6 tys. -> maks. 3 na minutę.
add("Odczekaj (limit Groq)", "n8n-nodes-base.wait", 1.1, {"amount": 20, "unit": "seconds"}, [1080, 180],
    webhookId=str(uuid.uuid5(NS, "webhook:Odczekaj (limit Groq)")))
add("Wywołaj AI (Groq)", "n8n-nodes-base.httpRequest", 4.2, {
    "method": "POST", "url": "https://api.groq.com/openai/v1/chat/completions",
    "authentication": "genericCredentialType", "genericAuthType": "httpHeaderAuth",
    "sendHeaders": True,
    "headerParameters": {"parameters": [
        {"name": "content-type", "value": "application/json"}]},
    "sendBody": True, "specifyBody": "json",
    "jsonBody": "={{ JSON.stringify({ model: '" + MODEL + "', max_completion_tokens: 2000, reasoning_effort: 'low', response_format: { type: 'json_object' }, messages: [{ role: 'user', content: $json.prompt }] }) }}",
    "options": {"timeout": 30000}},
    [1200, 0], GROQ, retryOnFail=True, maxTries=3, waitBetweenTries=5000, onError="continueErrorOutput")
add("Waliduj odpowiedź AI", "n8n-nodes-base.code", 2, {"jsCode": rd(NODE_FILES["Waliduj odpowiedź AI"])}, [1440, 0])

def cond(left, right, typ, op, single=False, key=""):
    o = {"type": typ, "operation": op}
    if single: o["singleValue"] = True
    return {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict", "version": 2},
            "conditions": [{"id": str(uuid.uuid5(NS, "cond:" + key)), "leftValue": left, "rightValue": right, "operator": o}],
            "combinator": "and"}
add("Odpowiedź poprawna?", "n8n-nodes-base.if", 2.2,
    {"conditions": cond("={{ $json.valid }}", "", "boolean", "true", True, key="Odpowiedź poprawna?"), "options": {}}, [1680, 0])
add("Zapisz zapowiedź w bazie", "n8n-nodes-base.postgres", 2.5, {
    "operation": "executeQuery",
    "query": "INSERT INTO previews (fixture_id, preview, predicted_result, confidence, attempts, model, match_date, home_team, away_team)\nVALUES ($1, $2, $3, $4, $5, $6, $7::date, $8, $9) RETURNING id;",
    "options": {"queryReplacement": "={{ [ $json.fixture_id, $json.preview, $json.predicted_result, $json.confidence, $json.attempt + 1, '" + MODEL + "', $json.facts.date, $json.facts.home_team, $json.facts.away_team ] }}"}},
    [1920, -90], PG)
RES = {"H": "gospodarze", "D": "remis", "A": "goście"}
add("Wyślij zapowiedź na Telegram", "n8n-nodes-base.telegram", 1.2, {
    "chatId": "REPLACE_WITH_CHAT_ID",
    "text": "={{ (() => { const v = $('Waliduj odpowiedź AI').first().json; const r = {H:'gospodarze', D:'remis', A:'goście'}; return '⚽ ' + v.facts.home_team + ' - ' + v.facts.away_team + ' (' + v.facts.date + ')\\n\\n' + v.preview + '\\n\\nTyp: ' + r[v.predicted_result] + ' (pewność: ' + v.confidence + ', prób AI: ' + (v.attempt + 1) + ')'; })()" + ESC + " }}",
    "additionalFields": TG_FIELDS},
    [2160, -90], TG)
add("Ile prób zostało?", "n8n-nodes-base.if", 2.2,
    {"conditions": cond("={{ $json.attempt }}", 2, "number", "lt", key="Ile prób zostało?"), "options": {}}, [1920, 120])
add("Przygotuj alert", "n8n-nodes-base.code", 2, {"jsCode": rd(NODE_FILES["Przygotuj alert"])}, [1920, 340])
add("Alert na Telegram", "n8n-nodes-base.telegram", 1.2, {
    "chatId": "REPLACE_WITH_CHAT_ID", "text": "={{ $json.text" + ESC + " }}",
    "additionalFields": TG_FIELDS}, [2160, 340], TG)
# globalna ścieżka błędu (po wskazaniu tego workflow jako Error Workflow w Settings)
add("Błąd workflow (Error Trigger)", "n8n-nodes-base.errorTrigger", 1, {}, [0, 560])
add("Alert globalny", "n8n-nodes-base.telegram", 1.2, {
    "chatId": "REPLACE_WITH_CHAT_ID",
    "text": "={{ ('🚨 Workflow \"' + $json.workflow.name + '\" zakończył się błędem w węźle ' + ($json.execution.lastNodeExecuted || '?') + ': ' + $json.execution.error.message)" + ESC + " }}",
    "additionalFields": TG_FIELDS}, [240, 560], TG)
add("Notatka", "n8n-nodes-base.stickyNote", 1, {
    "content": "## Premier League Match Preview Bot\nBaza: PostgreSQL/Supabase (tabele matches (wyniki z API football-data.org), fixtures, previews).\nAI: Groq, model gpt-oss-120b (HTTP Request, retry x3).\nKontrola: walidacja odpowiedzi AI względem danych z bazy, 2 ponowienia z informacją zwrotną, alert na Telegram.\nPrzed startem podmień credentials (REPLACE_ME) i chatId.",
    "height": 200, "width": 480}, [-20, -260])

def link(a, b, out=0, idx=0):
    conns.setdefault(a, {"main": []})
    m = conns[a]["main"]
    while len(m) <= out: m.append([])
    m[out].append({"node": b, "type": "main", "index": idx})
conns = {}
link("Co piątek 9:00", "Sprawdź terminarz")
link("Start ręczny (demo)", "Sprawdź terminarz")
link("Sprawdź terminarz", "Raport terminarza")
link("Raport terminarza", "Raport na Telegram")
link("Sprawdź terminarz", "Pobierz najbliższe mecze")
link("Pobierz najbliższe mecze", L)
link(L, "Pobierz statystyki z bazy", out=1)          # wyjście 1 = "loop"
link("Pobierz statystyki z bazy", "Zbuduj prompt", out=0)
link("Pobierz statystyki z bazy", "Przygotuj alert", out=1)
link("Zbuduj prompt", "Odczekaj (limit Groq)", out=0)
link("Odczekaj (limit Groq)", "Wywołaj AI (Groq)")
link("Zbuduj prompt", "Przygotuj alert", out=1)
link("Wywołaj AI (Groq)", "Waliduj odpowiedź AI", out=0)
link("Wywołaj AI (Groq)", "Przygotuj alert", out=1)
link("Waliduj odpowiedź AI", "Odpowiedź poprawna?")
link("Odpowiedź poprawna?", "Zapisz zapowiedź w bazie", out=0)
link("Odpowiedź poprawna?", "Ile prób zostało?", out=1)
link("Zapisz zapowiedź w bazie", "Wyślij zapowiedź na Telegram")
link("Wyślij zapowiedź na Telegram", L)
link("Ile prób zostało?", "Zbuduj prompt", out=0)    # ponowienie z feedbackiem
link("Ile prób zostało?", "Przygotuj alert", out=1)  # wyczerpane próby
link("Przygotuj alert", "Alert na Telegram")
link("Alert na Telegram", L)
link("Błąd workflow (Error Trigger)", "Alert globalny")

wf = {"name": "Premier League Match Preview Bot", "nodes": nodes, "connections": conns,
      "active": False, "settings": {"executionOrder": "v1"}, "pinData": {},
      "meta": {"templateCredsSetupCompleted": False}}


def main(out_path=OUT):
    """Zapisuje workflow do out_path (domyślnie n8n/premier_league_preview_bot.json)."""
    out = pathlib.Path(out_path)
    out.write_text(json.dumps(wf, ensure_ascii=False, indent=2), encoding="utf-8")
    print("zapisano", out, "węzłów:", len(nodes))
    return out


if __name__ == "__main__":
    main()
