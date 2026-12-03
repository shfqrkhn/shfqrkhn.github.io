// Lints a shopping record against Shop ("Recording", "Where to look"). Reads files as data only; writes nothing.
//
//   node shoplint.mjs <record file> [--catalogue <Catalogue.md> --sections "<label>|<label>"] [--fixture <fixtures.json> <case id>]
//
// The record file: one record per line, eleven fields separated by "; " in the order of Shop ("Recording"):
//   stage and layer; need; sources looked at; host items and leads named; candidates; chosen and pin;
//   licence read, by whom; gates not passed or NOT_RUN; rejected and why; fallback; date
// plus one line starting "not applicable:" that names every layer with no need, each with its reason.
// Blank lines and lines starting with "#" are skipped. A field must not contain "; ".
// --sections names the Catalogue bullets in play (the bold label, without the full stop), separated by "|".
// Exit 0 only when every check passes.
import { readFileSync } from 'node:fs';

const LAYERS = ['product', 'engine', 'interface', 'data', 'models', 'assets', 'test', 'sandbox', 'skills', 'documentation', 'release', 'legal'];
const FIELDS = ['stage and layer', 'need', 'sources looked at', 'host items and leads named', 'candidates', 'chosen and pin', 'licence read, by whom', 'gates not passed or NOT_RUN', 'rejected and why', 'fallback', 'date'];
const args = process.argv.slice(2);
if (!args[0]) { console.error('usage: node shoplint.mjs <record file> [--catalogue <file> --sections "a|b"] [--fixture <file> <case id>]'); process.exit(2); }
const opt = (name, n = 1) => { const i = args.indexOf(name); return i < 0 ? null : args.slice(i + 1, i + 1 + n); };
const body = readFileSync(args[0], 'utf8').replace(/\r/g, '');
const lines = body.split('\n').map((l) => l.trim()).filter((l) => l && !l.startsWith('#'));
const faults = [];
const fault = (m) => faults.push(m);

const na = lines.filter((l) => /^not applicable:/i.test(l));
const records = lines.filter((l) => !/^not applicable:/i.test(l)).map((l) => l.replace(/^`|`$/g, '').split('; ').map((s) => s.trim()));
if (records.length === 0) fault('no record line found');
records.forEach((r, i) => {
  const id = `record ${i + 1} (${(r[0] || '').slice(0, 40)})`;
  if (r.length !== FIELDS.length) { fault(`${id}: ${r.length} fields, expected ${FIELDS.length}`); return; }
  r.forEach((v, k) => { if (!v) fault(`${id}: "${FIELDS[k]}" is empty; write "none" with the reason`); });
  if (!LAYERS.some((l) => r[0].toLowerCase().includes(l))) fault(`${id}: "stage and layer" names no layer of Shop ("When to shop")`);
  const pin = !/^none\b/i.test(r[5]) && /\S@\S/.test(r[5]);
  if (/^none\b/i.test(r[6]) && pin) fault(`${id}: "licence read, by whom" reads "none" but the chosen field carries a pin: a line that adopts something says who read the licence, or "not read"`);
  else if (!/^none\b|none adopted|not read/i.test(r[6]) && !/\b(self|agent|helper)\b/i.test(r[6])) fault(`${id}: "licence read, by whom" does not say who read it (self or another agent)`);
  if (!/^\d{4}-\d\d-\d\d$/.test(r[10])) fault(`${id}: date is not YYYY-MM-DD`);
});

// Every layer is shopped or named as not applicable.
const naText = na.join(' ').toLowerCase();
if (na.length !== 1) fault(`expected one "not applicable:" line, found ${na.length} (write "not applicable: none" when every layer was shopped)`);
const shopped = records.map((r) => (r[0] || '').toLowerCase()).join(' | ');
for (const l of LAYERS) if (!shopped.includes(l) && !naText.includes(l)) fault(`layer "${l}" is neither shopped nor named as not applicable`);

// Every Catalogue lead of the sections in play appears somewhere in the record.
const seen = (name) => body.toLowerCase().includes(name.toLowerCase());
// A lead also counts when the record names it by the part after the slash, as a whole word that is not a layer's own word.
const words = body.toLowerCase().split(/[^a-z0-9._-]+/).map((w) => w.replace(/^\.+|\.+$/g, ''));
const named = (lead) => { const short = lead.split('/')[1].toLowerCase(); return seen(lead) || (!LAYERS.includes(short) && words.includes(short)); };
const cat = opt('--catalogue'), sec = opt('--sections');
const PRODUCT = JSON.parse(readFileSync(new URL('./shop-leads.json', import.meta.url), 'utf8')).leads;
if (cat) {
  if (!sec) fault('--catalogue needs --sections');
  else {
    const text = readFileSync(cat[0], 'utf8');
    for (const label of sec[0].split('|').map((s) => s.trim()).filter(Boolean)) {
      const line = text.split('\n').find((l) => l.startsWith(`- **${label}.**`));
      if (!line) { fault(`Catalogue has no bullet "${label}"`); continue; }
      for (const m of line.matchAll(/`([\w.-]+\/[\w.-]+)`/g)) if (!named(m[1])) fault(`Catalogue lead ${m[1]} (${label}) is not in the record: gate it or drop it with the reason`);
      for (const p of PRODUCT[label] || []) { if (!line.toLowerCase().includes(p.toLowerCase())) fault(`shop-leads.json names ${p} under "${label}" but the Catalogue bullet does not`); else if (!seen(p)) fault(`Catalogue lead ${p} (${label}) is not in the record: gate it or drop it with the reason`); }
    }
  }
}

// A benchmark case: names that must appear for a known prompt.
const fx = opt('--fixture', 2);
if (fx) {
  const c = JSON.parse(readFileSync(fx[0], 'utf8')).cases.find((x) => x.id === fx[1]);
  if (!c) fault(`fixture has no case "${fx[1]}"`);
  else for (const name of c.must_appear) if (!seen(name)) fault(`benchmark "${c.id}": ${name} must appear in the record`);
}

for (const f of faults) console.log(`FAIL ${f}`);
console.log(faults.length ? `${faults.length} fault(s) in ${records.length} record line(s)` : `shop record clean: ${records.length} record line(s), ${LAYERS.length} layers accounted for`);
process.exit(faults.length ? 1 : 0);
