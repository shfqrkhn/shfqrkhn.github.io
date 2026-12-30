#!/usr/bin/env node
'use strict';
/* Builds the CastCrumbs corpus from Wikidata (CC0) and writes data/*.b64.txt and *.n.

     node sources/castcrumbs/scripts/collect.js [cache-folder]

   Eight bulk queries. Each result is kept in the cache folder; delete the folder to fetch fresh data.
   No dependencies. */
const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const crypto = require('node:crypto');
const { pack } = require('./pack.js');

const UA = 'castcrumbs-collector/1.0 (Wikidata corpus for a static page; node)';
const FILMS = ['Q11424', 'Q202866', 'Q29168811', 'Q506240', 'Q93204', 'Q24862'];
const SERIES = ['Q5398426', 'Q581714', 'Q1259759', 'Q63952888'];
const TARGET_CAST = 5;
const ENDPOINT = 'https://qlever.dev/api/wikidata';

/* ---------- query results to corpus (pure, tested) ---------- */

const ESC = { t: '\t', n: '\n', r: '\r', b: '\b', f: '\f' };

/* One SPARQL TSV term: <IRI>, "literal" with a language tag or type, a bare number or date, or nothing. */
function term(s) {
  if (s[0] === '<') return s.slice(1, -1);
  if (s[0] !== '"') return s;
  return s.slice(1, s.lastIndexOf('"')).replace(/\\(u[0-9A-Fa-f]{4}|U[0-9A-Fa-f]{8}|.)/g,
    (all, c) => c.length > 1 ? String.fromCodePoint(parseInt(c.slice(1), 16)) : ESC[c] || c);
}

function rows(text) {
  const lines = text.split('\n').filter(Boolean);
  const head = lines[0].split('\t').map(h => h.replace(/^\?/, ''));
  return lines.slice(1).map(line => {
    const cells = line.replace(/\r$/, '').split('\t');
    return Object.fromEntries(head.map((h, i) => [h, term(cells[i] || '')]));
  });
}

const id = iri => iri.slice(iri.lastIndexOf('/') + 1);
const num = iri => Number(id(iri).slice(1));
const whole = s => /^\d+$/.test(s) ? Number(s) : null;

/* RDF keeps no billing order, so: credits naming a character first, then the best-known actor. */
const named = c => c.role && !/^(him|her|them)?(self|selves)\b/i.test(c.role) ? 1 : 0;

/* Map of title, season or episode number to its cast, one entry an actor. */
function casts(list, people, fame) {
  const out = new Map();
  for (const r of list) {
    const t = num(r.t), q = num(r.a);
    if (!people[q]) continue;
    if (!out.has(t)) out.set(t, new Map());
    const role = r.role || r.char || '';
    if (!out.get(t).get(q)) out.get(t).set(q, role);
  }
  for (const [t, m] of out) {
    out.set(t, [...m].map(([q, role]) => ({ q, role })).sort((a, b) => named(b) - named(a) || fame.get(b.q) - fame.get(a.q) || a.q - b.q));
  }
  return out;
}

function assemble(sets) {
  const people = {}, fame = new Map();
  for (const r of sets.people) {
    const name = r.en || r.mul, q = num(r.a);
    if (!name || people[q]) continue;
    people[q] = r.img ? { name, image: decodeURIComponent(r.img.slice(r.img.lastIndexOf('/') + 1)) } : { name };
    fame.set(q, Number(r.links) || 0);
  }

  const titles = new Map(), series = new Set(SERIES);
  for (const r of sets.titles) {
    const name = r.en || r.mul, q = num(r.t);
    if (!name || !/^tt\d+$/.test(r.imdb)) continue;
    if (!titles.has(q)) titles.set(q, { kind: 0, q, name, lang: 'en', year: 0, imdb: r.imdb, links: Number(r.links) || 0, cast: [] });
    const t = titles.get(q);
    if (series.has(id(r.c))) t.kind = 1;
    if (r.imdb < t.imdb) t.imdb = r.imdb;
    for (const date of [r.d, r.s]) {
      const year = Number(/^(\d{4})-/.exec(date)?.[1] || 0);
      if (year && (!t.year || year < t.year)) t.year = year;
    }
  }

  const titleCast = casts(sets.cast, people, fame);
  const seasonCast = casts(sets.seasonCast, people, fame);
  const episodeCast = casts(sets.episodeCast, people, fame);
  const shows = new Map();
  for (const r of sets.episodes) {
    const show = num(r.show), sn = whole(r.sn), en = whole(r.epno || r.sno), cast = episodeCast.get(num(r.e));
    if (sn === null || en === null || !cast || titles.get(show)?.kind !== 1) continue;
    if (!shows.has(show)) shows.set(show, new Map());
    const bySeason = shows.get(show);
    if (!bySeason.has(sn)) bySeason.set(sn, { n: sn, cast: seasonCast.get(num(r.season)) || [], eps: new Map() });
    bySeason.get(sn).eps.set(en, { n: en, name: r.en, cast });
  }

  for (const t of titles.values()) {
    t.cast = titleCast.get(t.q) || [];
    if (shows.has(t.q)) {
      t.seasons = [...shows.get(t.q).values()].sort((a, b) => a.n - b.n)
        .map(s => ({ ...s, eps: [...s.eps.values()].sort((a, b) => a.n - b.n) }));
    }
  }
  return { people, titles: [...titles.values()] };
}

/* ---------- queries ---------- */

const PREFIX = ['wd: <http://www.wikidata.org/entity/>', 'wdt: <http://www.wikidata.org/prop/direct/>',
  'p: <http://www.wikidata.org/prop/>', 'ps: <http://www.wikidata.org/prop/statement/>', 'pq: <http://www.wikidata.org/prop/qualifier/>',
  'wikibase: <http://wikiba.se/ontology#>', 'rdfs: <http://www.w3.org/2000/01/rdf-schema#>'].map(x => 'PREFIX ' + x).join(' ');

const names = v => `OPTIONAL { ${v} rdfs:label ?en FILTER(LANG(?en) = 'en') } OPTIONAL { ${v} rdfs:label ?mul FILTER(LANG(?mul) = 'mul') }`;
const TITLE = `VALUES ?c { ${[...FILMS, ...SERIES].map(q => 'wd:' + q).join(' ')} } ?t wdt:P31 ?c ; wdt:P364 wd:Q1860 ; wdt:P345 ?imdb .`;
const EPISODE = '?t wdt:P31 wd:Q21191270 ; wdt:P179 ?show ; wdt:P4908 ?season .';
const SEASON = '?e wdt:P31 wd:Q21191270 ; wdt:P4908 ?t .';
const castQuery = where => `SELECT DISTINCT ?t ?a ?role ?char WHERE { ${where} ?t p:P161 ?st . ?st ps:P161 ?a .
  MINUS { ?st wikibase:rank wikibase:DeprecatedRank } OPTIONAL { ?st pq:P4633 ?role }
  OPTIONAL { ?st pq:P453 ?ch . ?ch rdfs:label ?char FILTER(LANG(?char) = 'en') } }`;
const peopleQuery = where => `SELECT ?a ?en ?mul ?img ?links WHERE { { SELECT DISTINCT ?a WHERE { ${where} ?t wdt:P161 ?a . } }
  ${names('?a')} OPTIONAL { ?a wdt:P18 ?img } OPTIONAL { ?a wikibase:sitelinks ?links } }`;

const QUERIES = {
  titles: `SELECT ?t ?c ?imdb ?en ?mul ?links ?d ?s WHERE { ${TITLE} FILTER EXISTS { ?t wdt:P161 ?x } ${names('?t')}
    OPTIONAL { ?t wikibase:sitelinks ?links } OPTIONAL { ?t wdt:P577 ?d } OPTIONAL { ?t wdt:P580 ?s } }`,
  cast: castQuery(TITLE),
  titlePeople: peopleQuery(TITLE),
  episodes: `SELECT ?e ?show ?season ?epno ?sno ?sn ?en WHERE { ?e wdt:P31 wd:Q21191270 ; wdt:P179 ?show ; p:P4908 ?st . ?st ps:P4908 ?season .
    OPTIONAL { ?st pq:P1545 ?epno } OPTIONAL { ?e p:P179 ?es . ?es ps:P179 ?show ; pq:P1545 ?sno }
    OPTIONAL { ?season p:P179 ?ss . ?ss ps:P179 ?show ; pq:P1545 ?sn } OPTIONAL { ?e rdfs:label ?en FILTER(LANG(?en) = 'en') }
    FILTER EXISTS { ?e wdt:P161 ?x } }`,
  episodeCast: castQuery(EPISODE),
  episodePeople: peopleQuery(EPISODE),
  seasonCast: castQuery(SEASON),
  seasonPeople: peopleQuery(SEASON),
};

/* ---------- network ---------- */

const sleep = ms => new Promise(r => setTimeout(r, ms));

/* QLever (University of Freiburg, Apache-2.0) serves a weekly copy of Wikidata and answers each of these in seconds. */
async function ask(query) {
  for (let attempt = 1; ; attempt++) {
    let problem;
    try {
      const res = await fetch(ENDPOINT, {
        method: 'POST', body: new URLSearchParams({ query: PREFIX + ' ' + query }),
        headers: { 'User-Agent': UA, Accept: 'text/tab-separated-values' },
        signal: AbortSignal.timeout(300000),
      });
      if (res.ok) return await res.text();
      problem = 'HTTP ' + res.status + ' ' + (await res.text()).slice(0, 300);
    } catch (err) { problem = err.message; }
    if (attempt >= 5) throw new Error('giving up: ' + problem);
    console.log(problem, '- retrying');
    await sleep(attempt * 15000);
  }
}

async function download(dir, name) {
  const key = crypto.createHash('sha256').update(QUERIES[name]).digest('hex').slice(0, 16);
  const file = path.join(dir, name + '-' + key + '.tsv.gz');
  if (fs.existsSync(file)) return rows(zlib.gunzipSync(fs.readFileSync(file)).toString('utf8'));
  const text = await ask(QUERIES[name]);
  fs.writeFileSync(file + '.tmp', zlib.gzipSync(text));
  fs.renameSync(file + '.tmp', file);
  const out = rows(text);
  console.log(name, out.length, 'rows');
  return out;
}

async function main(cache) {
  fs.mkdirSync(cache, { recursive: true });
  const sets = {};
  for (const name of Object.keys(QUERIES)) sets[name] = await download(cache, name);
  sets.people = [...sets.titlePeople, ...sets.episodePeople, ...sets.seasonPeople];
  const { people, titles } = assemble(sets);

  const out = pack({ built: new Date().toISOString().slice(0, 10), targetCast: TARGET_CAST, people, titles });
  const data = path.join(__dirname, '..', 'data');
  for (const [name, part] of Object.entries(out)) {
    fs.writeFileSync(path.join(data, name + '.b64.txt'), part.b64);
    fs.writeFileSync(path.join(data, name + '.n'), String(part.n));
    console.log(name, part.n, 'bytes');
  }
  console.log('titles', titles.length, 'people', Object.keys(people).length, 'shows with episodes', titles.filter(t => t.seasons).length);
}

module.exports = { rows, assemble };

if (require.main === module) {
  main(path.resolve(process.argv[2] || path.join(__dirname, '..', '.cache'))).catch(err => { console.error(err); process.exit(1); });
}
