(function(root){"use strict";
/* Pure logic: no DOM, no globals. Runs in the page and under `node --test`. */
const L = {};
const KIND = ['movie','tv'];
L.KIND = KIND;
/* A title's position changes with every data refresh; its Wikidata id does not. */
L.titleKey = function(t){ return KIND[t[0]] + ':' + t[1]; };
L.recentIndexes = function(D, stored){
  if (!Array.isArray(stored)) return [];
  const at = new Map(D.titles.map((t, i) => [L.titleKey(t), i]));
  return stored.map(k => at.get(k)).filter(i => i !== undefined);
};

L.norm = s => (s||'').toString().normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim();
L.match = (text, q) => !q || q.split(/\s+/).filter(Boolean).every(t => L.norm(text).includes(t));

/* Data blocks are base64 text (nBytes is the decoded length, checked). */
L.b64decode = function(text, nBytes){
  const bin = atob(text.replace(/\s+/g, ''));
  if (bin.length !== nBytes) throw new Error('bad data');
  const out = new Uint8Array(nBytes);
  for (let i=0;i<nBytes;i++) out[i] = bin.charCodeAt(i);
  return out;
};

const B62 = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz';
const OFF25 = 1n;
const OFF26 = OFF25 + 62n ** 25n;
const OFF27 = OFF26 + 62n ** 26n;
const B62_5 = 62n ** 5n;
const MASK161 = (1n << 161n) - 1n;

function unpackPaths161(bytes, count){
  const out = new Array(count);
  let acc = 0n, bits = 0, bi = 0;
  for (let i=0;i<count;i++){
    while (bits < 161){ acc = (acc << 8n) | BigInt(bytes[bi++] || 0); bits += 8; }
    bits -= 161;
    const v = (acc >> BigInt(bits)) & MASK161;
    acc &= (1n << BigInt(bits)) - 1n;
    if (v === 0n){ out[i] = 0; continue; }
    let len, x;
    if (v >= OFF27){ len = 27; x = v - OFF27; }
    else if (v >= OFF26){ len = 26; x = v - OFF26; }
    else { len = 25; x = v - OFF25; }
    const chars = new Array(len);
    let pos = len;
    while (pos > 0){
      const take = Math.min(5, pos);
      let rem = Number(x % B62_5);
      x /= B62_5;
      for (let k=0;k<take;k++){ chars[--pos] = B62[rem % 62]; rem = (rem / 62) | 0; }
    }
    out[i] = '/' + chars.join('') + '.jpg';
  }
  return out;
}

function unescLine(s){
  if (!s.includes('\\')) return s;
  return s.replace(/\\([\\nr0])/g, (_, c) => c === 'n' ? '\n' : c === 'r' ? '\r' : c === '0' ? '\0' : '\\');
}
function splitLines(s, count){
  if (!count) return [];
  const raw = s.split('\n');
  const out = new Array(count);
  for (let i=0;i<count;i++) out[i] = unescLine(raw[i] || '');
  return out;
}
function readUvarint(bytes, st){
  let v = 0, shift = 0;
  while (true){
    const b = bytes[st.p++];
    v += (b & 127) * (2 ** shift);
    if (b < 128) return v;
    shift += 7;
  }
}
function readStream(bytes, st){
  const len = readUvarint(bytes, st);
  const sub = bytes.subarray(st.p, st.p + len);
  st.p += len;
  return sub;
}
function readVarintArray(sub){
  const out = [];
  let p = 0;
  while (p < sub.length){
    let v = 0, shift = 0;
    while (true){
      const b = sub[p++];
      v += (b & 127) * (2 ** shift);
      if (b < 128) break;
      shift += 7;
    }
    out.push(v);
  }
  return out;
}
function readZigzagArray(sub){
  const a = readVarintArray(sub);
  for (let i=0;i<a.length;i++){ const u = a[i]; a[i] = (u & 1) ? -((u + 1) / 2) : (u / 2); }
  return a;
}
function readByteSplitU24(sub, count){
  const out = new Array(count);
  const c2 = count * 2;
  for (let i=0;i<count;i++) out[i] = sub[i] | (sub[count + i] << 8) | (sub[c2 + i] << 16);
  return out;
}

L.splitV5Container = function(bytes){
  const dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const lenT = dv.getUint32(0, true);
  const lenI = dv.getUint32(4, true);
  const offI = 8 + lenT;
  const offP = offI + lenI;
  return { brText: bytes.subarray(8, offI), brInts: bytes.subarray(offI, offP), rawPaths: bytes.subarray(offP) };
};

L.unpackV5Core = function(textBytes, intsBytes, rawPaths){
  const sec = new TextDecoder('utf-8', {fatal:true}).decode(textBytes).split('\0');
  const meta = JSON.parse(sec[0]);
  const st = {p: 0};
  const pids = readVarintArray(readStream(intsBytes, st));
  const pcred = readVarintArray(readStream(intsBytes, st));
  const tKind = readVarintArray(readStream(intsBytes, st));
  const tTmdb = readVarintArray(readStream(intsBytes, st));
  const tYear = readVarintArray(readStream(intsBytes, st));
  const tRank = readVarintArray(readStream(intsBytes, st));
  const tRat10 = readVarintArray(readStream(intsBytes, st));
  const tKept = readVarintArray(readStream(intsBytes, st));
  const tStat = readVarintArray(readStream(intsBytes, st));
  const tImdb = readVarintArray(readStream(intsBytes, st));
  const exImdbIdx = readVarintArray(readStream(intsBytes, st));
  const exPathIdx = readVarintArray(readStream(intsBytes, st));
  const cLen = readVarintArray(readStream(intsBytes, st));
  const totalCredits = cLen.reduce((a,b)=>a+b, 0);
  const cPi = readByteSplitU24(readStream(intsBytes, st), totalCredits);
  const cRiTok = readVarintArray(readStream(intsBytes, st));
  const cOrdD = readZigzagArray(readStream(intsBytes, st));

  const P = pids.length, T = tKind.length;
  const roles = splitLines(sec[1] || '', meta.nRoles);
  const pnames = splitLines(sec[2] || '', P);
  const tnames = splitLines(sec[3] || '', T);
  const tlangs = splitLines(sec[4] || '', T);
  const exImdb = splitLines(sec[5] || '', exImdbIdx.length);
  const exPaths = splitLines(sec[6] || '', exPathIdx.length);

  const allPaths = unpackPaths161(rawPaths, P + T);
  for (let i=0;i<exPathIdx.length;i++) allPaths[exPathIdx[i]] = exPaths[i] || 0;

  const people = new Array(P);
  let pidAcc = 0;
  for (let i=0;i<P;i++){
    pidAcc += pids[i];
    people[i] = [pidAcc, pnames[i], allPaths[i], pcred[i]];
  }

  const imdbExMap = new Map();
  for (let i=0;i<exImdbIdx.length;i++) imdbExMap.set(exImdbIdx[i], exImdb[i]);

  const titles = new Array(T);
  for (let i=0;i<T;i++){
    const imdb = imdbExMap.has(i) ? imdbExMap.get(i) : (tImdb[i] ? 'tt' + String(tImdb[i]).padStart(7, '0') : 0);
    titles[i] = [tKind[i], tTmdb[i], tnames[i], tYear[i], tlangs[i] || 0, imdb, tRank[i], tRat10[i] ? tRat10[i] / 10 : 0, allPaths[P + i], tKept[i], tStat[i]];
  }

  const credits = new Array(totalCredits);
  let ci = 0, maxRi = 0;
  for (let ti=0;ti<T;ti++){
    let prevOrd = -1;
    const cnt = cLen[ti];
    for (let k=0;k<cnt;k++){
      const tok = cRiTok[ci];
      const ri = tok === 0 ? 0 : (tok === 1 ? ++maxRi : tok - 1);
      const ord = prevOrd + 1 + cOrdD[ci];
      prevOrd = ord;
      credits[ci] = [ti, cPi[ci], ri, ord];
      ci++;
    }
  }
  return { meta, roles, people, titles, credits };
};

L.unpackV5Ep = function(textBytes, intsBytes, rawPaths, nCoreRoles){
  const sec = new TextDecoder('utf-8', {fatal:true}).decode(textBytes).split('\0');
  const st = {p: 0};
  const epPids = readVarintArray(readStream(intsBytes, st));
  const epPcred = readVarintArray(readStream(intsBytes, st));
  const exPathIdx = readVarintArray(readStream(intsBytes, st));
  const sTiD = readVarintArray(readStream(intsBytes, st));
  const sNums = readVarintArray(readStream(intsBytes, st));
  const regCnt = readVarintArray(readStream(intsBytes, st));
  const totalReg = regCnt.reduce((a,b)=>a+b, 0);
  const regPi = readByteSplitU24(readStream(intsBytes, st), totalReg);
  const regRiTok = readVarintArray(readStream(intsBytes, st));
  const epCnt = readVarintArray(readStream(intsBytes, st));
  const totalEps = epCnt.reduce((a,b)=>a+b, 0);
  const epNumD = readZigzagArray(readStream(intsBytes, st));
  const gCnt = readVarintArray(readStream(intsBytes, st));
  const totalG = gCnt.reduce((a,b)=>a+b, 0);
  const gPi = readByteSplitU24(readStream(intsBytes, st), totalG);
  const gRiTok = readVarintArray(readStream(intsBytes, st));
  const nEpRoles = readUvarint(readStream(intsBytes, st), {p:0});

  const P = epPids.length, S = sNums.length;
  const roles = splitLines(sec[0] || '', nEpRoles);
  const pnames = splitLines(sec[1] || '', P);
  const epNames = splitLines(sec[2] || '', totalEps);
  const exPaths = splitLines(sec[3] || '', exPathIdx.length);

  const paths = unpackPaths161(rawPaths, P);
  for (let i=0;i<exPathIdx.length;i++) paths[exPathIdx[i]] = exPaths[i] || 0;

  const people = new Array(P);
  let pidAcc = 0;
  for (let i=0;i<P;i++){
    pidAcc += epPids[i];
    people[i] = [pidAcc, pnames[i], paths[i], epPcred[i]];
  }

  let maxRi = nCoreRoles - 1;
  const decRi = tok => tok === 0 ? 0 : (tok === 1 ? ++maxRi : tok - 1);

  const seasons = new Array(S);
  let tiAcc = 0, rIdx = 0, eIdx = 0, gIdx = 0;
  for (let si=0;si<S;si++){
    tiAcc += sTiD[si];
    const rc = regCnt[si];
    const regs = new Array(rc);
    for (let k=0;k<rc;k++){ regs[k] = [regPi[rIdx], decRi(regRiTok[rIdx])]; rIdx++; }
    const ec = epCnt[si];
    const eps = new Array(ec);
    let epNumAcc = 0;
    for (let k=0;k<ec;k++){
      epNumAcc += epNumD[eIdx];
      const gc = gCnt[eIdx];
      const gs = new Array(gc);
      for (let m=0;m<gc;m++){ gs[m] = [gPi[gIdx], decRi(gRiTok[gIdx])]; gIdx++; }
      eps[k] = [epNumAcc, epNames[eIdx], gs];
      eIdx++;
    }
    seasons[si] = [tiAcc, sNums[si], regs, eps];
  }
  return { roles, people, seasons };
};

/** Indexes over the packed corpus D. */
L.buildIndexes = function(D){
  const seasonsByTitle = new Map();
  const byTitle = Array.from({length:D.titles.length}, () => []);
  // Core people only: episode-only guests are appended later and have no atlas credits.
  const byPerson = Array.from({length:(D.meta && D.meta.people) || D.people.length}, () => []);
  for (let i=0;i<D.credits.length;i++){
    const [ti,pi] = D.credits[i];
    byTitle[ti].push(i);
    byPerson[pi].push(i);
  }
  for (const arr of byTitle) arr.sort((a,b)=> D.credits[a][3]-D.credits[b][3]);
  const idx = {byTitle, byPerson, seasonsByTitle};
  if (D.seasons) L.indexSeasons(D, idx);
  return idx;
};

L.indexSeasons = function(D, idx){
  idx.seasonsByTitle.clear();
  for (const s of D.seasons){
    if (!idx.seasonsByTitle.has(s[0])) idx.seasonsByTitle.set(s[0], []);
    idx.seasonsByTitle.get(s[0]).push({n:s[1], regulars:s[2], eps:s[3]});
  }
};

/** Append the lazy episode blob {roles, people, seasons} to D in place; core indexes do not move. */
L.addEpisodes = function(D, idx, X){
  for (const r of X.roles) D.roles.push(r);
  for (const p of X.people) D.people.push(p);
  D.seasons = X.seasons;
  while (idx.byPerson.length < D.people.length) idx.byPerson.push([]); // guests: no atlas credits
  L.indexSeasons(D, idx);
};

/**
 * Cast rows for a scope. scope: null/{} = whole show, {season}, {season, episode}.
 * Returns {level, season, episode, episodeName, rows:[{pi, role, tier, n}]}.
 * tier: 'cast' (whole show), 'regular' (season cast), 'guest'. n = guest episode count in a season scope.
 */
L.scopeCast = function(D, idx, ti, scope){
  scope = scope || {};
  const seasons = idx.seasonsByTitle.get(ti) || [];
  const s = scope.season != null ? seasons.find(x => x.n === scope.season) : null;
  if (!s){
    return {level:'show', season:null, episode:null, episodeName:'', rows: idx.byTitle[ti].map(ci => {
      const [, pi, ri] = D.credits[ci];
      return {pi, role: D.roles[ri] || '', tier:'cast', n:0};
    })};
  }
  const rows = s.regulars.map(([pi,ri]) => ({pi, role: D.roles[ri] || '', tier:'regular', n:0}));
  const seen = new Set(rows.map(r => r.pi));
  if (scope.episode != null){
    const e = s.eps.find(x => x[0] === scope.episode);
    if (e){
      for (const [pi,ri] of e[2]){
        if (seen.has(pi)) continue;
        seen.add(pi);
        rows.push({pi, role: D.roles[ri] || '', tier:'guest', n:1});
      }
      return {level:'episode', season:s.n, episode:e[0], episodeName:e[1]||'', rows};
    }
  }
  const guestN = new Map(), guestRole = new Map();
  for (const e of s.eps) for (const [pi,ri] of e[2]){
    if (seen.has(pi)) continue;
    guestN.set(pi, (guestN.get(pi)||0)+1);
    if (!guestRole.has(pi)) guestRole.set(pi, ri);
  }
  const guests = [...guestN.entries()]
    .map(([pi,n],k) => ({pi, role: D.roles[guestRole.get(pi)] || '', tier:'guest', n, k}))
    .sort((a,b)=> b.n-a.n || a.k-b.k)
    .map(({k, ...r}) => r);
  return {level:'season', season:s.n, episode:null, episodeName:'', rows: rows.concat(guests)};
};

/** Other atlas titles a person appears in, most-linked title first (rank 0 = unranked, last). */
L.alsoSeenIn = function(D, idx, pi, excludeTi, n){
  const out = [];
  const seen = new Set();
  for (const ci of idx.byPerson[pi] || []){
    const ti = D.credits[ci][0];
    if (ti === excludeTi || seen.has(ti)) continue;
    seen.add(ti); out.push(ti);
  }
  const rk = ti => D.titles[ti][6] || 1e9;
  out.sort((a,b)=> rk(a)-rk(b) || a-b);
  return n ? out.slice(0, n) : out;
};

/** Search titles for the Watching landing; empty query returns the top ranked. */
L.searchTitles = function(D, q, limit){
  const nq = L.norm(q);
  const out = [];
  for (let i=0;i<D.titles.length;i++){
    const t = D.titles[i];
    if (L.match(`${t[2]} ${t[3]||''}`, nq)) out.push(i);
  }
  const rk = ti => D.titles[ti][6] || 1e9;
  out.sort((a,b)=> rk(a)-rk(b) || a-b);
  return limit ? out.slice(0, limit) : out;
};

/** Recents list: newest first, unique, capped. */
L.pushRecent = function(list, ti, max){
  const out = [ti].concat((list||[]).filter(x => x !== ti));
  return out.slice(0, max || 8);
};

L.actorNeighbors = function(D, idx, pi, hubsOnly){
  const out = new Map();
  for (const ci of idx.byPerson[pi]){
    const ti = D.credits[ci][0];
    for (const cj of idx.byTitle[ti]){
      const pj = D.credits[cj][1];
      if (pj === pi) continue;
      if (hubsOnly && idx.byPerson[pj].length < 2) continue;
      out.set(pj, (out.get(pj)||0)+1);
    }
  }
  return out;
};

L.defaultGraphFocus = function(idx){
  let best = 0, bestN = -1;
  for (let i=0;i<idx.byPerson.length;i++){
    const n = idx.byPerson[i].length;
    if (n > bestN){ bestN = n; best = i; }
  }
  return best;
};

/** Layered BFS on person-person edges, capped to `cap` nodes (mobile-safe). */
L.bfsDegrees = function(D, idx, focus, maxDepth, cap, hubsOnly){
  const parent = new Map();
  let frontier = [focus];
  const seen = new Set([focus]);
  const picked = [];
  let totalSeen = 0;
  for (let d=1; d<=maxDepth && picked.length<cap; d++){
    const cand = [];
    for (const u of frontier){
      const nbrs = [...L.actorNeighbors(D, idx, u, hubsOnly).entries()].sort((a,b)=>b[1]-a[1]);
      for (const [v, sh] of nbrs){
        if (seen.has(v)) continue;
        seen.add(v);
        parent.set(v, u);
        cand.push({id:v, dist:d, shared:sh});
      }
    }
    cand.sort((a,b)=>b.shared-a.shared || D.people[a.id][1].localeCompare(D.people[b.id][1], undefined, {sensitivity:'base'}));
    totalSeen += cand.length;
    const next = [];
    for (const node of cand){
      if (picked.length>=cap) break;
      picked.push(node);
      next.push(node.id);
    }
    frontier = next;
    if (!frontier.length) break;
  }
  return {nodes: picked, parent, total: totalSeen};
};

L.GUIDE_DISCLAIMER = 'Cast is corpus membership from public film and TV data. It is a hint, not a verified credit list: check eligibility, spoilers and evidence yourself.';

/** Cast note data for a title and optional scope.  */
L.guideSeed = function(D, idx, ti, scope){
  const t = D.titles[ti];
  const sc = L.scopeCast(D, idx, ti, scope);
  const scoped = sc.level !== 'show';
  const cast = sc.rows.map((r, k) => {
    const p = D.people[r.pi];
    const o = {
      wikidata_id: 'Q' + p[0],
      name: p[1],
      character: r.role,
      cast_order: scoped ? k : D.credits[idx.byTitle[ti][k]][3],
      profile_path: p[2] && p[2] !== 0 ? p[2] : null
    };
    if (scoped){
      o.tier = r.tier;
      if (sc.level === 'season' && r.tier === 'guest') o.episodes_in_scope = r.n;
    }
    return o;
  });
  const scopeObj = sc.level === 'show' ? {level:'show'}
    : sc.level === 'season' ? {level:'season', season:sc.season}
    : {level:'episode', season:sc.season, episode:sc.episode, episode_name:sc.episodeName || null};
  return {
    v: 1,
    kind: 'castcrumbs-cast-note',
    built: D.meta.built,
    source: 'CastCrumbs Atlas',
    production: {
      name: t[2],
      year: t[3] || null,
      kind: KIND[t[0]],
      wikidata_id: 'Q' + t[1],
      imdb_id: t[5] || null,
      original_language: t[4] || null,
      collection_status: t[10]===2 ? 'short_cast' : 'complete'
    },
    scope: scopeObj,
    disclaimer: L.GUIDE_DISCLAIMER,
    cast
  };
};

L.scopeLabel = function(seedScope){
  if (!seedScope || seedScope.level === 'show') return 'whole show';
  if (seedScope.level === 'season') return `season ${seedScope.season}`;
  return `season ${seedScope.season}, episode ${seedScope.episode}${seedScope.episode_name ? ` (${seedScope.episode_name})` : ''}`;
};

L.formatGuideRequest = function(seed){
  const year = seed.production.year ? ` (${seed.production.year})` : '';
  const scope = L.scopeLabel(seed.scope);
  const lines = seed.cast.map((c, k) => `${k + 1}. ${c.name}${c.character ? ' as ' + c.character : ''}`);
  return `CastCrumbs Atlas cast note
${seed.production.name}${year}, ${scope}

${lines.join('\n')}

${seed.disclaimer}
`;
};

L.addExportMetadata = function(data){
  return {
    ...data,
    exportMetadata: {
      schema: 1,
      built: data && data.meta ? data.meta.built : null,
      sources: [
        { name: 'Wikidata structured data', url: 'https://www.wikidata.org/wiki/Wikidata:Licensing', license: 'CC0' },
        { name: 'TVmaze public API', url: 'https://www.tvmaze.com/api', license: 'CC BY-SA 4.0', licenseUrl: 'https://creativecommons.org/licenses/by-sa/4.0/' },
        { name: 'Wikimedia Commons media', url: 'https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia', license: 'varies by file; see each Commons file page' },
      ],
      changes: 'Selected recent TVmaze show and cast records were filtered, matched, merged with Wikidata data, and repacked into this snapshot.',
    },
  };
};

/* Hash routes. parseRoute is pure: numbers must be plain digits and inside the corpus, else the route falls back to Watch. */
L.parseRoute = (h, nTitles, nPeople) => {
  const [v, x, y] = String(h||'').replace(/^#\/?/, '').split('/');
  const num = (s, len) => s!=null && /^\d+$/.test(s) && +s < len ? +s : null;
  const r = {v:'watch', title:null, person:null, oA:null, oB:null};
  if (v==='title' && num(x,nTitles)!=null){ r.title = num(x,nTitles); }
  else if (v==='person' && num(x,nPeople)!=null){ r.v='people'; r.person = num(x,nPeople); }
  else if (v==='people') r.v='people';
  else if (v==='graph'){ r.v='graph'; r.person = num(x,nPeople); }
  else if (v==='overlap'){ r.v='overlap'; r.oA = num(x,nTitles); r.oB = num(y,nTitles); }
  else if (v==='data') r.v='data';
  return r;
};
L.routeOf = st => {
  if (st.v==='watch') return st.title!=null ? '#/title/'+st.title : '#/watch';
  if (st.v==='people') return st.person!=null ? '#/person/'+st.person : '#/people';
  if (st.v==='graph') return st.person!=null ? '#/graph/'+st.person : '#/graph';
  if (st.v==='overlap') return st.oA!=null ? '#/overlap/'+st.oA+(st.oB!=null ? '/'+st.oB : '') : (st.oB!=null ? '#/overlap/_/'+st.oB : '#/overlap');
  return '#/data';
};
if (typeof module !== "undefined" && module.exports) module.exports = L; else root.CCLogic = L;
})(typeof globalThis !== "undefined" ? globalThis : this);;
