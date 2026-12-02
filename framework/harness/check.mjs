// Checks the Omni framework folder. Reads files, writes nothing.
//   node check.mjs [root]            structure, versions, router, neutrality, CF ids, links, conflict markers, privacy patterns
//   node check.mjs key [root]        prints the sha256 key over every .md under core/ and companions/ (the convergence key)
//   options: --names <file>          also match a private name list (one per line); matches are never printed
// Exit 0 only when every check passes.
import { readFileSync, readdirSync, statSync, existsSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { join, dirname, resolve, relative, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const args = process.argv.slice(2);
const ni = args.indexOf('--names'); const namesFile = ni >= 0 ? args.splice(ni, 2)[1] : null;
const mode = args[0] === 'key' ? args.shift() : 'check';
const ROOT = resolve(args[0] || join(HERE, '..'));
const rel = (p) => relative(ROOT, p).split(sep).join('/');
const walk = (d) => readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.name === '.git' || e.name === 'node_modules' ? [] : e.isDirectory() ? walk(join(d, e.name)) : [join(d, e.name)]));
const all = walk(ROOT);
const text = (p) => readFileSync(p, 'utf8');
const mds = (sub) => all.filter((p) => p.endsWith('.md') && rel(p).startsWith(sub)).sort((a, b) => (rel(a) < rel(b) ? -1 : rel(a) > rel(b) ? 1 : 0));

if (mode === 'key') {
  const h = createHash('sha256');
  for (const p of [...mds('core/'), ...mds('companions/')]) {
    let t = text(p).replace(/\r\n/g, '\n');
    if (rel(p) === 'core/README.md') t = t.replace(/^convergence: ".*"$/m, 'convergence: "PENDING"');
    h.update(rel(p)); h.update(t);
  }
  console.log(h.digest('hex')); process.exit(0);
}

const fails = []; const note = (name, bad) => { console.log(`${bad.length ? 'FAIL' : 'PASS'} ${name}${bad.length ? ` (${bad.length})` : ''}`); for (const b of bad.slice(0, 12)) console.log(`     ${b}`); if (bad.length > 12) console.log(`     ... ${bad.length - 12} more`); fails.push(...bad); };

// 1 structure
const REQUIRED = ['README.md', 'LICENSE', 'VERSION', 'CHANGELOG.md', 'MIGRATION.md', 'core/README.md', 'core/RULES.md', 'core/AUTHORITY.md', 'core/EVIDENCE.md', 'core/CHANGE-FLOW.md', 'core/COMMANDS.md', 'core/CHANGING.md', 'companions/Shop.md', 'companions/Lifecycle.md', 'companions/Web-Apps.md', 'companions/Knowledge.md', 'companions/Local-AI.md', 'companions/Prompt-Kits.md', 'companions/Catalogue.md', 'profiles/_template/PROFILE.md', 'profiles/_template/ROUTER.md'];
note('structure: required files', REQUIRED.filter((f) => !existsSync(join(ROOT, f))).map((f) => `missing ${f}`));

// 2 versions
const VERSION = existsSync(join(ROOT, 'VERSION')) ? text(join(ROOT, 'VERSION')).trim() : '?';
const bad2 = [];
for (const p of [...mds('core/'), ...mds('companions/')]) { const m = /^version: (\S+)$/m.exec(text(p)); if (!m || m[1] !== VERSION) bad2.push(`${rel(p)}: version ${m ? m[1] : 'absent'} != ${VERSION}`); }
note(`versions agree with VERSION (${VERSION})`, bad2);

// 3 router table paths
const readme = existsSync(join(ROOT, 'core/README.md')) ? text(join(ROOT, 'core/README.md')) : '';
const bad3 = [];
for (const m of readme.matchAll(/^\| [^|]+ \| `([^`]+)` \|/gm)) if (!m[1].includes('<') && !existsSync(join(ROOT, m[1]))) bad3.push(`router names missing file ${m[1]}`);
for (const p of [...mds('core/'), ...mds('companions/')]) { const own = rel(p); for (const m of text(p).matchAll(/`((?:core|companions)\/[A-Za-z-]+\.md)`/g)) if (!existsSync(join(ROOT, m[1]))) bad3.push(`${own}: names missing ${m[1]}`); }
note('router and file references resolve', bad3);

// 4 neutrality
const terms = JSON.parse(text(join(HERE, 'neutral-terms.json'))).terms.map((t) => t.toLowerCase());
const bad4 = [];
for (const p of [...mds('core/'), ...mds('companions/')]) { if (!existsSync(p)) continue; const t = text(p).toLowerCase(); for (const w of terms) if (t.includes(w)) bad4.push(`${rel(p)}: project term "${w}"`); }
note('neutrality: core and companions name no project', bad4);

// 5 CF ids
const cf = existsSync(join(ROOT, 'core/CHANGE-FLOW.md')) ? text(join(ROOT, 'core/CHANGE-FLOW.md')) : '';
const defs = [...cf.matchAll(/^\| (CF-\d\d) \|/gm)].map((m) => m[1]); const bad5 = [];
for (const d of defs) if (defs.indexOf(d) !== defs.lastIndexOf(d)) bad5.push(`${d} defined twice`);
const known = new Set(defs);
for (const p of all.filter((x) => x.endsWith('.md'))) for (const m of text(p).matchAll(/\bCF-(\d\d)\b/g)) if (!known.has(m[0])) bad5.push(`${rel(p)}: unknown ${m[0]}`);
note(`change-flow ids: ${defs.length} defined once, all references resolve`, [...new Set(bad5)]);

// 6 markdown links
const bad6 = [];
for (const p of all.filter((x) => x.endsWith('.md'))) for (const m of text(p).matchAll(/\]\((?!https?:|mailto:|#)([^)#\s,]+)(?:#[^)]*)?\)/g)) if (!existsSync(join(dirname(p), m[1]))) bad6.push(`${rel(p)}: dead link ${m[1]}`);
note('relative links resolve', bad6);

// 7 conflict markers
const bad7 = [];
for (const p of all.filter((x) => /\.(md|json|mjs|txt)$/.test(x))) { const t = text(p); if (/^<{7}( |$)/m.test(t) && /^>{7}( |$)/m.test(t)) bad7.push(`${rel(p)}: conflict markers`); }
note('no conflict markers', bad7);

// 8 profiles
const bad8 = [];
for (const d of readdirSync(join(ROOT, 'profiles'), { withFileTypes: true }).filter((e) => e.isDirectory())) { const f = join(ROOT, 'profiles', d.name, 'PROFILE.md'); if (!existsSync(f)) { bad8.push(`profiles/${d.name}: no PROFILE.md`); continue; } if (!/^framework: "Omni [\d.]+"$/m.test(text(f))) bad8.push(`profiles/${d.name}/PROFILE.md: no framework: line`); }
note('profiles: each has PROFILE.md naming its framework version', bad8);

// 9 privacy patterns
const P = JSON.parse(text(join(HERE, 'privacy-patterns.json'))); const rx = P.patterns.map(([n, s]) => [n, new RegExp(s)]);
const names = namesFile ? text(namesFile).split('\n').map((s) => s.trim().toLowerCase()).filter((s) => s.length > 2) : [];
const bad9 = [];
for (const p of all.filter((x) => /\.(md|json|mjs|txt|html)$/.test(x) && !x.endsWith('privacy-patterns.json'))) {
  const lines = text(p).split('\n');
  lines.forEach((l, i) => {
    if (P.allow_lines.some((a) => l.includes(a))) return;
    for (const [n, r] of rx) if (r.test(l)) bad9.push(`${rel(p)}:${i + 1} ${n}`);
    const low = l.toLowerCase(); if (names.some((nm) => low.includes(nm))) bad9.push(`${rel(p)}:${i + 1} private-name`);
  });
}
note(`privacy patterns${namesFile ? ' + name list' : ' (no name list given: pattern pass only)'}`, bad9);

console.log(fails.length ? `FAILED: ${fails.length} problem(s)` : 'OK');
process.exit(fails.length ? 1 : 0);
