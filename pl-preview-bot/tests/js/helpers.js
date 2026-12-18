// Pomocnicze funkcje do uruchamiania kodu węzłów n8n (Code node) poza n8n.
const fs = require('fs');
const path = require('path');

const NODES_DIR = path.join(__dirname, '..', '..', 'n8n', 'nodes');

const load = f => fs.readFileSync(path.join(NODES_DIR, f), 'utf8');

const run = (code, nodes, input) => {
  const $ = name => ({ first: () => ({ json: nodes[name] }) });
  const fn = new Function('$', '$input', code.replace(/^const DEMO_BREAK/m, 'var DEMO_BREAK'));
  return fn($, { first: () => ({ json: input }) })[0].json;
};

module.exports = { load, run, NODES_DIR };
