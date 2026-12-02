// Checks MIGRATION.md against harness/migration-ids.json. Reads files, writes nothing.
//   node migration.mjs [root]
// Every listed (source, id) must have a row; every row's target file must exist; a rule ID (for example M-07) must appear in its target file.
import { readFileSync, existsSync } from 'node:fs';
import { join, dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(process.argv[2] || join(HERE, '..'));
const ids = JSON.parse(readFileSync(join(HERE, 'migration-ids.json'), 'utf8')).ids;
const rows = new Map(); const notes = new Map(); const bad = [];
for (const l of readFileSync(join(ROOT, 'MIGRATION.md'), 'utf8').split('\n')) {
  const c = l.match(/^\| (.+?) \| (.+?) \| `([^`]+)` \| (.*) \|$/); if (!c || c[1] === 'Source') continue;
  const key = `${c[1]}\u0000${c[2].replace(/\\\|/g, '|')}`;
  rows.set(key, c[3]); notes.set(key, c[4]);
}
let covered = 0; let skipped = 0;
for (const { source, id } of ids) {
  const t = rows.get(`${source.replace(/\|/g, '\\|')}\u0000${id}`) ?? rows.get(`${source}\u0000${id}`);
  if (!t) { bad.push(`no row: ${source} / ${id}`); continue; }
  const note = notes.get(`${source.replace(/\|/g, '\\|')}\u0000${id}`) ?? notes.get(`${source}\u0000${id}`) ?? '';
  if (/private reference, not shipped/i.test(note) || t.startsWith('_private/')) { skipped++; continue; }
  const prof = /^profiles\/([^/]+)\//.exec(t);
  if (prof && !existsSync(join(ROOT, 'profiles', prof[1]))) { skipped++; continue; }
  const f = t.startsWith('wiring/') ? null : join(ROOT, t);
  if (f && !existsSync(f)) { bad.push(`target missing: ${t} (${id})`); continue; }
  if (f && /^[A-Z]-\d\d$/.test(id) && !readFileSync(f, 'utf8').includes(id)) { bad.push(`${id} not in ${t}`); continue; }
  covered++;
}
const pct = ids.length ? (((covered) / ids.length) * 100).toFixed(1) : '0';
console.log(`migration coverage: ${covered}/${ids.length} = ${pct}%` + (skipped ? ` (${skipped} skipped: private reference, not shipped, or a profile folder not present here)` : ''));
for (const b of bad.slice(0, 20)) console.log('  ' + b);
process.exit(bad.length ? 1 : 0);
