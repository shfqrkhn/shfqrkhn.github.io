#!/usr/bin/env node
'use strict';
/* Builds the CastCrumbs corpus from Wikidata (CC0, via QLever), enriched with selected TVmaze
   API data (CC BY-SA 4.0) for Neuromancer and newer 2025-2027 TV shows, and writes data/*.b64.txt and *.n.

     node sources/castcrumbs/scripts/collect.js [cache-folder]

   Thirteen bulk QLever queries plus rate-limited, cached TVmaze lookups.
   Delete the cache folder to fetch fresh data. No dependencies. */
const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const crypto = require('node:crypto');
const { pack } = require('./pack.js');

const UA = 'castcrumbs-collector/1.1 (Wikidata + TVmaze corpus for a static page; node)';
const FILMS = ['Q11424', 'Q202866', 'Q29168811', 'Q506240', 'Q93204', 'Q24862', 'Q20650540', 'Q24869'];
const SERIES = ['Q5398426', 'Q581714', 'Q1259759', 'Q63952888', 'Q15416', 'Q526877', 'Q117467246'];
const EN_COUNTRIES = ['Q30', 'Q145', 'Q16', 'Q408', 'Q664', 'Q27'];
const RECENT_CUTOFF = '2024-01-01T00:00:00Z';
const TARGET_CAST = 5;
const ENDPOINT = 'https://qlever.dev/api/wikidata';

const TVMAZE_API = 'https://api.tvmaze.com';
const TVMAZE_QID_OFFSET = 900_000_000;
const TVMAZE_MAX_REQ_PER_10S = 17;
const TVMAZE_WINDOW_MS = 10_200;
const TVMAZE_CAST_LIMIT = Number(process.env.CASTCRUMBS_TVMAZE_CAST_LIMIT) || 450;
const NEUROMANCER_IMDB = 'tt31512174';
const NEUROMANCER_TVMAZE_ID = 75029;

const IMAGE_EXT_RE = /\.(jpe?g|png|webp|gif|svg|tiff?)$/i;
const VALID_IMDB_RE = /^tt\d+$/;
const TVMAZE_TYPES = new Set(['Scripted', 'Animation']);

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
  if (!lines.length) return [];
  const head = lines[0].split('\t').map(h => h.replace(/^\?/, ''));
  return lines.slice(1).map(line => {
    const cells = line.replace(/\r$/, '').split('\t');
    return Object.fromEntries(head.map((h, i) => [h, term(cells[i] || '')]));
  });
}

const id = iri => iri.slice(iri.lastIndexOf('/') + 1);
const num = iri => Number(id(iri).slice(1));
const whole = s => /^\d+$/.test(s) ? Number(s) : null;
const yearOf = date => Number(/^(\d{4})-/.exec(date || '')?.[1] || 0);
const normKey = s => String(s || '').normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
const foldKey = s => String(s || '').normalize('NFKD').replace(/\p{M}+/gu, '').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
const sparqlLit = s => '"' + String(s).replace(/\\/g, '\\\\').replace(/"/g, '\\"') + '"';

function commonsFile(iri) {
  if (!iri) return '';
  const raw = iri.slice(iri.lastIndexOf('/') + 1);
  let decoded = raw;
  try { decoded = decodeURIComponent(raw); } catch (_) {}
  if (!decoded || !IMAGE_EXT_RE.test(decoded)) return '';
  return decoded;
}

function tvmazeImagePath(url) {
  if (!url || typeof url !== 'string') return '';
  const m = /^https?:\/\/static\.tvmaze\.com\/uploads\/images\/([^\s\x00-\x1f]+)$/i.exec(url);
  return m ? 'tm:' + m[1] : '';
}

function pickTitleImages(imageRows) {
  const best = new Map();
  for (const r of imageRows || []) {
    const t = num(r.t);
    if (!Number.isFinite(t) || !t) continue;
    const file = commonsFile(r.img);
    if (!file) continue;
    const prop = id(r.p || '');
    const isSvg = /\.svg$/i.test(file);
    let rank, value;
    if (prop === 'P3383') {
      rank = isSvg ? 2 : 1;
      value = isSvg ? 'logo:' + file : file;
    } else if (prop === 'P18') {
      rank = isSvg ? 4 : 3;
      value = isSvg ? 'logo:' + file : file;
    } else if (prop === 'P154') {
      rank = 5;
      value = 'logo:' + file;
    } else {
      continue;
    }
    const cur = best.get(t);
    if (!cur || rank < cur.rank || (rank === cur.rank && value < cur.value)) {
      best.set(t, { rank, value });
    }
  }
  const out = new Map();
  for (const [t, entry] of best) out.set(t, entry.value);
  return out;
}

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
    out.set(t, [...m].map(([q, role]) => ({ q, role })).sort((a, b) => named(b) - named(a) || (fame.get(b.q) || 0) - (fame.get(a.q) || 0) || a.q - b.q));
  }
  return out;
}

function assemble(sets) {
  const people = {}, fame = new Map();
  for (const r of sets.people) {
    const name = r.en || r.mul, q = num(r.a);
    if (!name || !Number.isFinite(q) || !q) continue;
    const img = commonsFile(r.img);
    const links = Number(r.links) || 0;
    if (!people[q]) {
      people[q] = img ? { name, image: img } : { name };
      fame.set(q, links);
    } else {
      if (links > fame.get(q)) fame.set(q, links);
      if (img && (!people[q].image || img < people[q].image)) people[q].image = img;
    }
  }

  const titles = new Map(), series = new Set(SERIES);
  for (const r of sets.titles) {
    const name = r.en || r.mul, q = num(r.t);
    if (!name || !Number.isFinite(q) || !q) continue;
    const imdb = VALID_IMDB_RE.test(r.imdb || '') ? r.imdb : '';
    const links = Number(r.links) || 0;
    if (!titles.has(q)) titles.set(q, { kind: 0, q, name, lang: 'en', year: 0, imdb, links, cast: [] });
    const t = titles.get(q);
    if (series.has(id(r.c))) t.kind = 1;
    if (imdb && (!t.imdb || imdb < t.imdb)) t.imdb = imdb;
    if (links > t.links) t.links = links;
    for (const date of [r.d, r.s]) {
      const year = yearOf(date);
      if (year > 0 && year <= 2035 && (!t.year || year < t.year)) t.year = year;
    }
  }

  const titleImgs = pickTitleImages(sets.titleImages || []);
  for (const [q, image] of titleImgs) {
    if (titles.has(q)) titles.get(q).image = image;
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

/* ---------- TVmaze matching, targeting, and merge (pure, tested) ---------- */

function buildTitleIndexes(titles) {
  const byImdb = new Map();
  const showsByName = new Map();
  for (const t of titles) {
    if (t.imdb && VALID_IMDB_RE.test(t.imdb)) {
      const prev = byImdb.get(t.imdb);
      if (!prev || (t.kind === 1 && prev.kind !== 1) || (t.kind === prev.kind && t.q < prev.q)) {
        byImdb.set(t.imdb, t);
      }
    }
    if (t.kind === 1) {
      const k = normKey(t.name);
      if (k) {
        if (!showsByName.has(k)) showsByName.set(k, []);
        showsByName.get(k).push(t);
      }
    }
  }
  return { byImdb, showsByName };
}

function matchShowTitle(show, indexes) {
  const imdb = show.externals?.imdb && VALID_IMDB_RE.test(show.externals.imdb) ? show.externals.imdb : '';
  if (imdb && indexes.byImdb.has(imdb)) {
    const hit = indexes.byImdb.get(imdb);
    return hit.kind === 1 ? { title: hit, movieConflict: false } : { title: null, movieConflict: true };
  }
  const sYear = yearOf(show.premiered);
  const k = normKey(show.name);
  if (k && sYear && indexes.showsByName.has(k)) {
    const cands = indexes.showsByName.get(k).filter(t => {
      if (!t.year || Math.abs(t.year - sYear) > 1) return false;
      if (imdb && t.imdb && t.imdb !== imdb) return false;
      return true;
    });
    if (cands.length === 1) return { title: cands[0], movieConflict: false };
  }
  return { title: null, movieConflict: false };
}

function selectTvmazeCastTargets(shows, titles, limit = TVMAZE_CAST_LIMIT) {
  const indexes = buildTitleIndexes(titles);
  const scored = [];
  for (const s of shows || []) {
    if (!s || !s.id || !s.name) continue;
    const imdb = s.externals?.imdb && VALID_IMDB_RE.test(s.externals.imdb) ? s.externals.imdb : '';
    const sYear = yearOf(s.premiered);
    const weight = Number(s.weight) || 0;
    const { title: matched, movieConflict } = matchShowTitle(s, indexes);
    if (movieConflict) continue;

    let tier = null;
    if (imdb === NEUROMANCER_IMDB || s.id === NEUROMANCER_TVMAZE_ID) {
      tier = 0;
    } else if (matched && (matched.year >= 2025 || sYear >= 2025) && (matched.cast?.length || 0) < TARGET_CAST) {
      tier = 1;
    } else if (!matched && s.language === 'English' && TVMAZE_TYPES.has(s.type) && sYear >= 2025 && sYear <= 2028 && weight >= 80) {
      tier = 2;
    } else if (matched && (matched.year >= 2025 || sYear >= 2025) && weight >= 85) {
      tier = 3;
    } else if (s.language === 'English' && TVMAZE_TYPES.has(s.type)) {
      if (sYear >= 2025 && sYear <= 2027 && weight >= 65 && (!matched || (matched.cast?.length || 0) < TARGET_CAST)) {
        tier = 4;
      } else if (sYear === 2024 && weight >= 92 && (!matched || (matched.cast?.length || 0) < TARGET_CAST)) {
        tier = 4;
      }
    }
    if (tier !== null) {
      scored.push({ show: s, tier, weight, matchedLinks: matched?.links || 0, id: s.id });
    }
  }
  scored.sort((a, b) => a.tier - b.tier || b.weight - a.weight || b.matchedLinks - a.matchedLinks || a.id - b.id);
  return scored.slice(0, limit).map(x => x.show);
}

function mergeTvmaze(corpus, tvmazeData) {
  const people = {};
  for (const [k, v] of Object.entries(corpus.people || {})) people[k] = { ...v };
  const titlesByQ = new Map();
  for (const t of corpus.titles || []) {
    titlesByQ.set(t.q, { ...t, cast: (t.cast || []).map(c => ({ ...c })) });
  }

  const fame = new Map();
  if (tvmazeData?.fame) {
    for (const [q, n] of tvmazeData.fame) fame.set(Number(q), Number(n) || 0);
  }
  const credCount = new Map();
  for (const t of titlesByQ.values()) {
    for (const c of t.cast) credCount.set(c.q, (credCount.get(c.q) || 0) + 1);
  }

  const betterPerson = (a, b) => {
    const df = (fame.get(a) || 0) - (fame.get(b) || 0);
    if (df !== 0) return df > 0;
    const dc = (credCount.get(a) || 0) - (credCount.get(b) || 0);
    if (dc !== 0) return dc > 0;
    return a < b;
  };
  const peopleByExact = new Map();
  const peopleByFold = new Map();
  const indexPerson = q => {
    const p = people[q];
    if (!p) return;
    const ek = normKey(p.name);
    if (ek && (!peopleByExact.has(ek) || betterPerson(q, peopleByExact.get(ek)))) peopleByExact.set(ek, q);
    const fk = foldKey(p.name);
    if (fk && (!peopleByFold.has(fk) || betterPerson(q, peopleByFold.get(fk)))) peopleByFold.set(fk, q);
  };
  for (const k of Object.keys(people)) indexPerson(Number(k));

  const wdShowsByImdb = tvmazeData?.wdShowsByImdb instanceof Map
    ? tvmazeData.wdShowsByImdb
    : new Map(Object.entries(tvmazeData?.wdShowsByImdb || {}));
  const wdPeopleByName = tvmazeData?.wdPeopleByName instanceof Map
    ? tvmazeData.wdPeopleByName
    : new Map(Object.entries(tvmazeData?.wdPeopleByName || {}));
  const castById = tvmazeData?.castById instanceof Map
    ? tvmazeData.castById
    : new Map(Object.entries(tvmazeData?.castById || {}).map(([k, v]) => [Number(k), v]));

  const shows = [...(tvmazeData?.shows || [])].filter(s => s && s.id && s.name).sort((a, b) => a.id - b.id);
  const indexes = buildTitleIndexes([...titlesByQ.values()]);

  /* Pass 1: fill missing posters/years/imdb on existing Wikidata shows without overwriting Wikimedia images. */
  for (const s of shows) {
    const { title: matched, movieConflict } = matchShowTitle(s, indexes);
    if (movieConflict || !matched) continue;
    const tmImg = tvmazeImagePath(s.image?.medium);
    if (tmImg && !matched.image) matched.image = tmImg;
    const sYear = yearOf(s.premiered);
    if (!matched.year && sYear > 0 && sYear <= 2035) matched.year = sYear;
    const imdb = s.externals?.imdb && VALID_IMDB_RE.test(s.externals.imdb) ? s.externals.imdb : '';
    if (!matched.imdb && imdb) {
      matched.imdb = imdb;
      if (!indexes.byImdb.has(imdb)) indexes.byImdb.set(imdb, matched);
    }
  }

  /* Pass 2: enrich casts and add missing newer shows. */
  const tvmazePersonQ = new Map();
  const findOrCreatePerson = tp => {
    if (!tp || !tp.id || !tp.name) return null;
    if (tvmazePersonQ.has(tp.id)) {
      const q = tvmazePersonQ.get(tp.id);
      const tmImg = tvmazeImagePath(tp.image?.medium);
      if (tmImg && people[q] && !people[q].image) people[q].image = tmImg;
      return q;
    }
    const ek = normKey(tp.name);
    const fk = foldKey(tp.name);
    let q = (ek && peopleByExact.get(ek)) || (fk && peopleByFold.get(fk)) || null;
    if (q !== null) {
      const tmImg = tvmazeImagePath(tp.image?.medium);
      if (tmImg && !people[q].image) people[q].image = tmImg;
      tvmazePersonQ.set(tp.id, q);
      return q;
    }
    const wd = (ek && wdPeopleByName.get(ek)) || (fk && wdPeopleByName.get(fk)) || wdPeopleByName.get(tp.name) || null;
    if (wd && wd.q) {
      q = Number(wd.q);
      if (!people[q]) {
        people[q] = { name: wd.name || tp.name };
        if (wd.image) people[q].image = wd.image;
        fame.set(q, Number(wd.links) || 0);
      }
      const tmImg = tvmazeImagePath(tp.image?.medium);
      if (tmImg && !people[q].image) people[q].image = tmImg;
      indexPerson(q);
      tvmazePersonQ.set(tp.id, q);
      return q;
    }
    q = TVMAZE_QID_OFFSET + Number(tp.id);
    if (!people[q]) {
      people[q] = { name: tp.name };
      fame.set(q, 0);
    }
    const tmImg = tvmazeImagePath(tp.image?.medium);
    if (tmImg && !people[q].image) people[q].image = tmImg;
    tvmazePersonQ.set(tp.id, q);
    return q;
  };

  for (const s of shows) {
    const rawCast = castById.get(s.id);
    if (!Array.isArray(rawCast) || !rawCast.length) continue;
    const imdb = s.externals?.imdb && VALID_IMDB_RE.test(s.externals.imdb) ? s.externals.imdb : '';
    const sYear = yearOf(s.premiered);
    let { title: t, movieConflict } = matchShowTitle(s, indexes);
    if (movieConflict) continue;

    if (!t) {
      const wd = imdb ? wdShowsByImdb.get(imdb) : null;
      if (wd && wd.q && titlesByQ.has(Number(wd.q))) {
        const existing = titlesByQ.get(Number(wd.q));
        if (existing.kind !== 1) continue;
        t = existing;
      } else {
        const q = wd && wd.q ? Number(wd.q) : TVMAZE_QID_OFFSET + Number(s.id);
        t = {
          kind: 1,
          q,
          name: (wd && wd.name) || s.name,
          lang: 'en',
          year: (wd && wd.year) || (sYear > 0 && sYear <= 2035 ? sYear : 0),
          imdb: imdb || (wd && VALID_IMDB_RE.test(wd.imdb || '') ? wd.imdb : ''),
          links: (wd && Number(wd.links)) || 0,
          cast: [],
        };
        if (wd && wd.image) t.image = wd.image;
        titlesByQ.set(q, t);
        if (t.imdb && !indexes.byImdb.has(t.imdb)) indexes.byImdb.set(t.imdb, t);
        const nk = normKey(t.name);
        if (nk) {
          if (!indexes.showsByName.has(nk)) indexes.showsByName.set(nk, []);
          indexes.showsByName.get(nk).push(t);
        }
      }
    }

    const tmImg = tvmazeImagePath(s.image?.medium);
    if (tmImg && !t.image) t.image = tmImg;
    if (!t.year && sYear > 0 && sYear <= 2035) t.year = sYear;
    if (!t.imdb && imdb) t.imdb = imdb;

    const byActor = new Map();
    for (const c of t.cast) byActor.set(c.q, c.role || '');
    for (const entry of rawCast) {
      const q = findOrCreatePerson(entry?.person);
      if (q === null) continue;
      const role = String(entry?.character?.name || '').trim();
      if (!byActor.has(q)) {
        byActor.set(q, role);
      } else if (!byActor.get(q) && role) {
        byActor.set(q, role);
      }
    }
    t.cast = [...byActor]
      .map(([q, role]) => ({ q, role }))
      .sort((a, b) => named(b) - named(a) || (fame.get(b.q) || 0) - (fame.get(a.q) || 0) || a.q - b.q);
  }

  return { people, titles: [...titlesByQ.values()] };
}

/* ---------- queries ---------- */

const PREFIX = ['wd: <http://www.wikidata.org/entity/>', 'wdt: <http://www.wikidata.org/prop/direct/>',
  'p: <http://www.wikidata.org/prop/>', 'ps: <http://www.wikidata.org/prop/statement/>', 'pq: <http://www.wikidata.org/prop/qualifier/>',
  'wikibase: <http://wikiba.se/ontology#>', 'rdfs: <http://www.w3.org/2000/01/rdf-schema#>',
  'xsd: <http://www.w3.org/2001/XMLSchema#>'].map(x => 'PREFIX ' + x).join(' ');

const names = v => `OPTIONAL { ${v} rdfs:label ?en FILTER(LANG(?en) = 'en') } OPTIONAL { ${v} rdfs:label ?mul FILTER(LANG(?mul) = 'mul') }`;
const TITLE_CLASSES = `VALUES ?c { ${[...FILMS, ...SERIES].map(q => 'wd:' + q).join(' ')} }`;
const TITLE_EN = `${TITLE_CLASSES} ?t wdt:P31 ?c ; wdt:P364 wd:Q1860 .`;
const TITLE_RECENT_FB = `${TITLE_CLASSES} VALUES ?co { ${EN_COUNTRIES.map(q => 'wd:' + q).join(' ')} } ?t wdt:P31 ?c ; wdt:P495 ?co . MINUS { ?t wdt:P364 ?anyLang } { ?t wdt:P577 ?rd } UNION { ?t wdt:P580 ?rd } FILTER(?rd >= "${RECENT_CUTOFF}"^^xsd:dateTime)`;
const EPISODE = '?t wdt:P31 wd:Q21191270 ; wdt:P179 ?show ; wdt:P4908 ?season .';
const SEASON = '?e wdt:P31 wd:Q21191270 ; wdt:P4908 ?t .';
const castQuery = where => `SELECT DISTINCT ?t ?a ?role ?char WHERE { ${where} ?t p:P161 ?st . ?st ps:P161 ?a .
  MINUS { ?st wikibase:rank wikibase:DeprecatedRank } OPTIONAL { ?st pq:P4633 ?role }
  OPTIONAL { ?st pq:P453 ?ch . ?ch rdfs:label ?char FILTER(LANG(?char) = 'en') } }`;
const peopleQuery = where => `SELECT ?a ?en ?mul ?img ?links WHERE { { SELECT DISTINCT ?a WHERE { ${where} ?t wdt:P161 ?a . } }
  ${names('?a')} OPTIONAL { ?a wdt:P18 ?img } OPTIONAL { ?a wikibase:sitelinks ?links } }`;

const QUERIES = {
  titles: `SELECT ?t ?c ?imdb ?en ?mul ?links ?d ?s WHERE { ${TITLE_EN} FILTER EXISTS { ?t wdt:P161 ?x }
    OPTIONAL { ?t wdt:P345 ?imdb } ${names('?t')}
    OPTIONAL { ?t wikibase:sitelinks ?links } OPTIONAL { ?t wdt:P577 ?d } OPTIONAL { ?t wdt:P580 ?s } }`,
  titleImages: `SELECT DISTINCT ?t ?p ?img WHERE { ${TITLE_EN} FILTER EXISTS { ?t wdt:P161 ?x }
    VALUES ?p { wdt:P3383 wdt:P18 wdt:P154 } ?t ?p ?img . }`,
  cast: castQuery(TITLE_EN),
  titlePeople: peopleQuery(TITLE_EN),
  recentTitles: `SELECT DISTINCT ?t ?c ?imdb ?en ?mul ?links ?d ?s WHERE { ${TITLE_RECENT_FB} FILTER EXISTS { ?t wdt:P161 ?x }
    OPTIONAL { ?t wdt:P345 ?imdb } ${names('?t')}
    OPTIONAL { ?t wikibase:sitelinks ?links } OPTIONAL { ?t wdt:P577 ?d } OPTIONAL { ?t wdt:P580 ?s } }`,
  recentTitleImages: `SELECT DISTINCT ?t ?p ?img WHERE { ${TITLE_RECENT_FB} FILTER EXISTS { ?t wdt:P161 ?x }
    VALUES ?p { wdt:P3383 wdt:P18 wdt:P154 } ?t ?p ?img . }`,
  recentCast: castQuery(TITLE_RECENT_FB),
  recentPeople: peopleQuery(TITLE_RECENT_FB),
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

function createRateLimiter(maxReqs = TVMAZE_MAX_REQ_PER_10S, windowMs = TVMAZE_WINDOW_MS, deps = {}) {
  const now = deps.now || (() => Date.now());
  const sleepFn = deps.sleep || sleep;
  const stamps = [];
  let tail = Promise.resolve();
  return {
    wait() {
      const p = tail.then(async () => {
        while (true) {
          const t = now();
          while (stamps.length && t - stamps[0] >= windowMs) stamps.shift();
          if (stamps.length < maxReqs) {
            stamps.push(t);
            return;
          }
          await sleepFn(windowMs - (t - stamps[0]) + 10);
        }
      });
      tail = p.catch(() => {});
      return p;
    },
  };
}

function writeGzAtomic(file, data) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  const buf = typeof data === 'string' ? Buffer.from(data, 'utf8') : data;
  fs.writeFileSync(file + '.tmp', zlib.gzipSync(buf));
  fs.renameSync(file + '.tmp', file);
}

/* QLever (University of Freiburg, Apache-2.0) serves a weekly copy of Wikidata and answers each of these in seconds. */
async function ask(query) {
  for (let attempt = 1; ; attempt++) {
    let problem;
    let waitMs = attempt * 15000;
    try {
      const res = await fetch(ENDPOINT, {
        method: 'POST', body: new URLSearchParams({ query: PREFIX + ' ' + query }),
        headers: { 'User-Agent': UA, Accept: 'text/tab-separated-values' },
        signal: AbortSignal.timeout(300000),
      });
      if (res.ok) return await res.text();
      const body = await res.text();
      problem = 'HTTP ' + res.status + ' ' + body.slice(0, 300);
      if (res.status === 429) {
        const m = /retry in (\d+)s/i.exec(body);
        const hdr = Number(res.headers.get('retry-after') || 0);
        const secs = m ? Number(m[1]) : (Number.isFinite(hdr) && hdr > 0 ? hdr : 30);
        waitMs = Math.min(240, secs + 2) * 1000;
        if (attempt >= 6) throw new Error('giving up: ' + problem);
        console.log(problem, '- waiting', Math.round(waitMs / 1000) + 's');
        await sleep(waitMs);
        continue;
      }
    } catch (err) { problem = err.message; }
    if (attempt >= 5) throw new Error('giving up: ' + problem);
    console.log(problem, '- retrying');
    await sleep(waitMs);
  }
}

async function download(dir, name) {
  const key = crypto.createHash('sha256').update(QUERIES[name]).digest('hex').slice(0, 16);
  const file = path.join(dir, name + '-' + key + '.tsv.gz');
  if (fs.existsSync(file)) return rows(zlib.gunzipSync(fs.readFileSync(file)).toString('utf8'));
  const text = await ask(QUERIES[name]);
  writeGzAtomic(file, text);
  const out = rows(text);
  console.log(name, out.length, 'rows');
  return out;
}

async function downloadQueryCached(dir, prefix, query) {
  const key = crypto.createHash('sha256').update(query).digest('hex').slice(0, 16);
  const file = path.join(dir, prefix + '-' + key + '.tsv.gz');
  if (fs.existsSync(file)) return rows(zlib.gunzipSync(fs.readFileSync(file)).toString('utf8'));
  const text = await ask(query);
  writeGzAtomic(file, text);
  return rows(text);
}

/* ---------- TVmaze network fetcher & Wikidata cross-linker ---------- */

async function fetchTvmazeJson(url, cacheFile, limiter, allowNotFound = true) {
  if (cacheFile && fs.existsSync(cacheFile)) {
    try { return JSON.parse(zlib.gunzipSync(fs.readFileSync(cacheFile)).toString('utf8')); }
    catch (_) { /* corrupt cache entry: re-fetch */ }
  }
  let rateAttempts = 0;
  let errAttempts = 0;
  while (true) {
    try {
      await limiter.wait();
      const res = await fetch(url, {
        headers: { 'User-Agent': UA, Accept: 'application/json' },
        signal: AbortSignal.timeout(30000),
      });
      if (res.status === 404 && allowNotFound) return null;
      if (res.status === 429) {
        rateAttempts++;
        if (rateAttempts > 4) {
          console.warn('tvmaze 429 giving up:', url);
          return null;
        }
        await sleep(rateAttempts * 5000);
        continue;
      }
      if (!res.ok) {
        errAttempts++;
        if (errAttempts > 3) {
          console.warn('tvmaze HTTP', res.status, 'giving up:', url);
          return null;
        }
        await sleep(errAttempts * 3000);
        continue;
      }
      const data = await res.json();
      if (cacheFile) writeGzAtomic(cacheFile, JSON.stringify(data));
      return data;
    } catch (err) {
      errAttempts++;
      if (errAttempts > 3) {
        console.warn('tvmaze error giving up:', url, err.message);
        return null;
      }
      await sleep(errAttempts * 3000);
    }
  }
}

async function runPool(items, concurrency, fn) {
  let i = 0;
  const workers = Array.from({ length: Math.min(concurrency, items.length) }, async () => {
    while (true) {
      const idx = i++;
      if (idx >= items.length) break;
      await fn(items[idx], idx);
    }
  });
  await Promise.all(workers);
}

const stripTvmazeShow = s => ({
  id: s.id,
  name: s.name,
  type: s.type || '',
  language: s.language || '',
  status: s.status || '',
  premiered: s.premiered || '',
  weight: Number(s.weight) || 0,
  externals: { imdb: s.externals?.imdb || null },
  image: { medium: s.image?.medium || null },
});

async function fetchTvmazeIndex(cacheDir, limiter) {
  const tmDir = path.join(cacheDir, 'tvmaze');
  const indexFile = path.join(tmDir, 'show-index.json.gz');
  if (fs.existsSync(indexFile)) {
    const arr = JSON.parse(zlib.gunzipSync(fs.readFileSync(indexFile)).toString('utf8'));
    console.log('tvmaze index cached:', arr.length, 'shows');
    return arr;
  }

  const pagesDir = path.join(tmDir, 'pages');
  const probePage = async p => {
    const f = path.join(pagesDir, `page-${p}.json.gz`);
    const data = await fetchTvmazeJson(`${TVMAZE_API}/shows?page=${p}`, f, limiter, true);
    return Array.isArray(data) && data.length > 0;
  };

  let lo = 0;
  let hi = 250;
  if (await probePage(hi)) {
    lo = hi;
    while (hi < 2000) {
      const next = hi * 2;
      if (await probePage(next)) { lo = next; hi = next; }
      else { hi = next; break; }
    }
  }
  while (lo + 1 < hi) {
    const mid = (lo + hi) >> 1;
    if (await probePage(mid)) lo = mid;
    else hi = mid;
  }
  const maxPage = lo;
  console.log('tvmaze maxPage:', maxPage);

  const pages = Array.from({ length: maxPage + 1 }, (_, i) => i);
  const byId = new Map();
  let failed = 0;
  let fetched = 0;
  await runPool(pages, 4, async p => {
    const f = path.join(pagesDir, `page-${p}.json.gz`);
    const data = await fetchTvmazeJson(`${TVMAZE_API}/shows?page=${p}`, f, limiter, true);
    if (!Array.isArray(data)) { failed++; return; }
    for (const s of data) {
      if (s && s.id && s.name) byId.set(s.id, stripTvmazeShow(s));
    }
    fetched++;
    if (fetched % 50 === 0) console.log(`tvmaze index progress: ${fetched}/${pages.length} pages`);
  });

  const out = [...byId.values()].sort((a, b) => a.id - b.id);
  console.log('tvmaze index loaded:', out.length, 'shows (failed pages:', failed + ')');
  if (failed === 0 && out.length > 0) writeGzAtomic(indexFile, JSON.stringify(out));
  return out;
}

async function lookupWikidataShowsByImdb(cacheDir, imdbs) {
  const uniq = [...new Set(imdbs.filter(x => VALID_IMDB_RE.test(x)))].sort();
  const out = new Map();
  const wdDir = path.join(cacheDir, 'tvmaze');
  fs.mkdirSync(wdDir, { recursive: true });
  for (let i = 0; i < uniq.length; i += 200) {
    const chunk = uniq.slice(i, i + 200);
    const values = chunk.map(sparqlLit).join(' ');
    const q = `SELECT ?t ?imdb ?links ?d ?s ?en ?mul WHERE { VALUES ?imdb { ${values} } ?t wdt:P345 ?imdb .
      OPTIONAL { ?t wikibase:sitelinks ?links } OPTIONAL { ?t wdt:P577 ?d } OPTIONAL { ?t wdt:P580 ?s }
      ${names('?t')} }`;
    let rlist = [];
    try { rlist = await downloadQueryCached(wdDir, 'wd-shows', q); }
    catch (err) { console.warn('wd-shows chunk failed:', err.message); continue; }
    const qids = new Set();
    for (const r of rlist) {
      const qid = num(r.t), imdb = r.imdb;
      if (!Number.isFinite(qid) || !qid || !VALID_IMDB_RE.test(imdb)) continue;
      qids.add(qid);
      const links = Number(r.links) || 0;
      const name = r.en || r.mul || '';
      const yrs = [yearOf(r.d), yearOf(r.s)].filter(y => y > 0 && y <= 2035);
      const year = yrs.length ? Math.min(...yrs) : 0;
      const cur = out.get(imdb);
      if (!cur || links > cur.links || (links === cur.links && qid < cur.q)) {
        out.set(imdb, { q: qid, imdb, name: name || cur?.name || '', links, year: year || cur?.year || 0 });
      } else {
        if (year && (!cur.year || year < cur.year)) cur.year = year;
        if (!cur.name && name) cur.name = name;
      }
    }
    if (qids.size) {
      const tv = [...qids].sort((a, b) => a - b).map(q => 'wd:Q' + q).join(' ');
      const iq = `SELECT DISTINCT ?t ?p ?img WHERE { VALUES ?t { ${tv} } VALUES ?p { wdt:P3383 wdt:P18 wdt:P154 } ?t ?p ?img . }`;
      try {
        const imgs = pickTitleImages(await downloadQueryCached(wdDir, 'wd-show-imgs', iq));
        for (const entry of out.values()) {
          if (imgs.has(entry.q) && !entry.image) entry.image = imgs.get(entry.q);
        }
      } catch (err) { console.warn('wd-show-imgs chunk failed:', err.message); }
    }
  }
  return out;
}

async function lookupWikidataActorsByName(cacheDir, rawNames) {
  const uniq = [...new Set(rawNames.filter(n => n && !/[\x00-\x1f\x7f]/.test(n)))].sort();
  const out = new Map();
  const wdDir = path.join(cacheDir, 'tvmaze');
  fs.mkdirSync(wdDir, { recursive: true });
  for (let i = 0; i < uniq.length; i += 200) {
    const chunk = uniq.slice(i, i + 200);
    const values = chunk.map(n => sparqlLit(n) + '@en').join(' ');
    const q = `SELECT DISTINCT ?a ?en ?img ?links WHERE { VALUES ?en { ${values} }
      VALUES ?occ { wd:Q33999 wd:Q10800557 wd:Q10798782 wd:Q2405480 }
      ?a rdfs:label ?en ; wdt:P31 wd:Q5 ; wdt:P106 ?occ .
      OPTIONAL { ?a wdt:P18 ?img } OPTIONAL { ?a wikibase:sitelinks ?links } }`;
    let rlist = [];
    try { rlist = await downloadQueryCached(wdDir, 'wd-actors', q); }
    catch (err) { console.warn('wd-actors chunk failed:', err.message); continue; }
    for (const r of rlist) {
      const qid = num(r.a), name = r.en;
      if (!Number.isFinite(qid) || !qid || !name) continue;
      const key = normKey(name);
      if (!key) continue;
      const links = Number(r.links) || 0;
      const img = commonsFile(r.img);
      const cur = out.get(key);
      if (!cur || links > cur.links || (links === cur.links && qid < cur.q)) {
        out.set(key, img ? { q: qid, name, links, image: img } : { q: qid, name, links });
      } else if (cur.q === qid && img && !cur.image) {
        cur.image = img;
      }
    }
  }
  return out;
}

async function enrichWithTvmaze(cacheDir, corpus, fame) {
  const limiter = createRateLimiter(TVMAZE_MAX_REQ_PER_10S, TVMAZE_WINDOW_MS);
  const tmDir = path.join(cacheDir, 'tvmaze');
  const shows = await fetchTvmazeIndex(cacheDir, limiter);

  let neuromancer = shows.find(s => s.externals?.imdb === NEUROMANCER_IMDB || s.id === NEUROMANCER_TVMAZE_ID);
  if (!neuromancer) {
    const looked = await fetchTvmazeJson(`${TVMAZE_API}/lookup/shows?imdb=${NEUROMANCER_IMDB}`,
      path.join(tmDir, `lookup-${NEUROMANCER_IMDB}.json.gz`), limiter, true);
    if (looked && looked.id) {
      neuromancer = stripTvmazeShow(looked);
      shows.push(neuromancer);
    }
  }

  const targets = selectTvmazeCastTargets(shows, corpus.titles, TVMAZE_CAST_LIMIT);
  if (neuromancer && !targets.some(t => t.id === neuromancer.id)) targets.unshift(neuromancer);
  console.log('tvmaze cast targets:', targets.length);

  const castById = new Map();
  let done = 0;
  await runPool(targets, 4, async s => {
    const data = await fetchTvmazeJson(`${TVMAZE_API}/shows/${s.id}/cast`, path.join(tmDir, `cast-${s.id}.json.gz`), limiter, true);
    if (Array.isArray(data)) castById.set(s.id, data);
    done++;
    if (done % 100 === 0) console.log(`tvmaze cast progress: ${done}/${targets.length}`);
  });
  console.log('tvmaze casts loaded:', castById.size);

  const indexes = buildTitleIndexes(corpus.titles);
  const unmatchedImdbs = [];
  for (const s of targets) {
    if (!castById.has(s.id)) continue;
    const { title: matched, movieConflict } = matchShowTitle(s, indexes);
    if (matched || movieConflict) continue;
    const imdb = s.externals?.imdb;
    if (imdb && VALID_IMDB_RE.test(imdb)) unmatchedImdbs.push(imdb);
  }
  const wdShowsByImdb = unmatchedImdbs.length ? await lookupWikidataShowsByImdb(cacheDir, unmatchedImdbs) : new Map();
  console.log('wdShowsByImdb matched:', wdShowsByImdb.size, 'of', unmatchedImdbs.length);

  const existingExact = new Set();
  const existingFold = new Set();
  for (const p of Object.values(corpus.people)) {
    const ek = normKey(p.name), fk = foldKey(p.name);
    if (ek) existingExact.add(ek);
    if (fk) existingFold.add(fk);
  }
  const missingActorNames = new Set();
  for (const list of castById.values()) {
    for (const entry of list) {
      const name = entry?.person?.name;
      if (!name) continue;
      if (!existingExact.has(normKey(name)) && !existingFold.has(foldKey(name))) missingActorNames.add(name);
    }
  }
  const wdPeopleByName = missingActorNames.size ? await lookupWikidataActorsByName(cacheDir, [...missingActorNames]) : new Map();
  console.log('wdPeopleByName matched:', wdPeopleByName.size, 'of', missingActorNames.size);

  return mergeTvmaze(corpus, { shows, castById, wdShowsByImdb, wdPeopleByName, fame });
}

/* ---------- main ---------- */

async function main(cache) {
  fs.mkdirSync(cache, { recursive: true });
  const sets = {};
  for (const name of Object.keys(QUERIES)) sets[name] = await download(cache, name);
  sets.titles = [...sets.titles, ...sets.recentTitles];
  sets.titleImages = [...sets.titleImages, ...sets.recentTitleImages];
  sets.cast = [...sets.cast, ...sets.recentCast];
  sets.people = [...sets.titlePeople, ...sets.recentPeople, ...sets.episodePeople, ...sets.seasonPeople];

  const fame = new Map();
  for (const r of sets.people) {
    const q = num(r.a), links = Number(r.links) || 0;
    if (Number.isFinite(q) && q && links > (fame.get(q) || 0)) fame.set(q, links);
  }

  let corpus = assemble(sets);
  try {
    corpus = await enrichWithTvmaze(cache, corpus, fame);
  } catch (err) {
    console.warn('tvmaze enrichment failed; falling back to Wikidata-only corpus:', err.message);
  }
  const { people, titles } = corpus;

  const out = pack({ built: new Date().toISOString().slice(0, 10), targetCast: TARGET_CAST, people, titles });
  const data = path.join(__dirname, '..', 'data');
  fs.mkdirSync(data, { recursive: true });
  for (const [name, part] of Object.entries(out)) {
    fs.writeFileSync(path.join(data, name + '.b64.txt'), part.b64);
    fs.writeFileSync(path.join(data, name + '.n'), String(part.n));
    console.log(name, part.n, 'bytes');
  }
  console.log('titles', titles.length, 'people', Object.keys(people).length,
    'titleImages', titles.filter(t => t.image).length,
    'shows with episodes', titles.filter(t => t.seasons).length);
}

module.exports = {
  rows, assemble, commonsFile, tvmazeImagePath, pickTitleImages,
  normKey, foldKey, selectTvmazeCastTargets, mergeTvmaze, createRateLimiter,
  FILMS, SERIES, EN_COUNTRIES,
};

if (require.main === module) {
  main(path.resolve(process.argv[2] || path.join(__dirname, '..', '.cache'))).catch(err => { console.error(err); process.exit(1); });
}
