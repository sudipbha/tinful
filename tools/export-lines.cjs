// Writes voice/lines.json: what each starter card says, line by line, taken from index.html itself.
const fs = require('fs'), path = require('path'), root = path.join(__dirname, '..');
const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
const list = new Function('return ' + html.match(/const STARTER = (\[[\s\S]*?\n\]);/)[1])(), split = new Function('return ' + html.match(/const sentences = (.*);/)[1])();
const out = {}; for (const [id, , cards] of list) cards.forEach(([h, t], i) => { out[`s-${id}-${i + 1}`] = [h, ...split(t).map(x => x.trim())].filter(Boolean); });
const text = JSON.stringify(out, null, 1) + '\n';
if (process.argv[2] === '--check') { const ok = fs.readFileSync(path.join(root, 'voice/lines.json'), 'utf8') === text; console.log(ok ? 'voice/lines.json matches the cards' : 'voice/lines.json is out of date: run node tools/export-lines.cjs'); process.exit(ok ? 0 : 1); }
fs.writeFileSync(path.join(root, 'voice/lines.json'), text); console.log(Object.keys(out).length, 'cards written');
