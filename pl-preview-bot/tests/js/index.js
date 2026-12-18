// Punkt wejścia dla `node --test tests/js/`.
// Node 22 nie rozwija katalogu podanego jako argument `--test` (traktuje go jak
// moduł CommonJS i ładuje index.js). Ten plik ładuje wszystkie tests/js/*.test.js,
// dzięki czemu komenda z katalogiem działa. run_tests.py przekazuje pliki *.test.js
// jawnie i z tego pliku nie korzysta.
const fs = require('fs');
const path = require('path');

for (const f of fs.readdirSync(__dirname).sort()) {
  if (f.endsWith('.test.js')) require(path.join(__dirname, f));
}
