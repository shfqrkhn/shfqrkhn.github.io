const test = require('node:test');
const assert = require('node:assert/strict');
const L = require('../../src/logic.js');

// people: [tmdb, name, profile, credits]; titles: [kind,tmdb,name,year,lang,imdb,rank,rating,poster,kept,status]
const D = {
  meta: {built: '2026-12-18'},
  roles: ['', 'Lead', 'Side', 'Guest A', 'Guest B'],
  people: [[1,'Ann','/a',10],[2,'Bob','/b',5],[3,'Cy',0,0],[4,'Di','/d',2]],
  titles: [
    [0,10,'Alpha',1999,'en','ttA',2,8,'/p',3,1],
    [1,20,'Beta Show',2005,'en','ttB',1,9,'/q',3,1],
    [0,30,'Gamma',2010,'fr','ttC',0,7,'/r',2,2],
  ],
  credits: [[0,0,1,0],[0,1,2,1],[1,0,1,0],[1,2,2,1],[2,0,1,0],[2,3,2,1]],
  seasons: [[1,1,[[0,1]],[[1,'Pilot',[[1,3],[2,4]]],[2,'Two',[[1,3]]]]]],
};
const idx = L.buildIndexes(D);

test('norm and match', () => {
  assert.equal(L.norm('  Café – Noir! '), 'café noir');
  assert.ok(L.match('The Wire 2002', 'wire 2002'));
  assert.ok(!L.match('The Wire', 'sopranos'));
  assert.ok(L.match('anything', ''));
});

test('indexes sort cast by billing order', () => {
  assert.deepEqual(idx.byTitle[0].map(ci => D.credits[ci][1]), [0,1]);
  assert.equal(idx.byPerson[0].length, 3);
  assert.equal(idx.seasonsByTitle.get(1)[0].n, 1);
});

test('scopeCast: whole show, season, episode', () => {
  const whole = L.scopeCast(D, idx, 1, null);
  assert.equal(whole.level, 'show');
  assert.deepEqual(whole.rows.map(r => r.pi), [0,2]);
  const s1 = L.scopeCast(D, idx, 1, {season:1});
  assert.equal(s1.level, 'season');
  assert.deepEqual(s1.rows.map(r => [r.pi, r.tier, r.n]), [[0,'regular',0],[1,'guest',2],[2,'guest',1]]);
  const e1 = L.scopeCast(D, idx, 1, {season:1, episode:1});
  assert.equal(e1.level, 'episode');
  assert.equal(e1.episodeName, 'Pilot');
  assert.deepEqual(e1.rows.map(r => r.pi), [0,1,2]);
  const e2 = L.scopeCast(D, idx, 1, {season:1, episode:2});
  assert.deepEqual(e2.rows.map(r => r.pi), [0,1]);
  assert.equal(L.scopeCast(D, idx, 1, {season:9}).level, 'show');
});

test('alsoSeenIn excludes self, ranks, unranked last', () => {
  assert.deepEqual(L.alsoSeenIn(D, idx, 0, 0), [1, 2]);
  assert.deepEqual(L.alsoSeenIn(D, idx, 0, 1, 1), [0]);
  assert.deepEqual(L.alsoSeenIn(D, idx, 1, 0), []);
});

test('searchTitles and recents', () => {
  assert.deepEqual(L.searchTitles(D, ''), [1,0,2]);
  assert.deepEqual(L.searchTitles(D, 'gam'), [2]);
  assert.deepEqual(L.pushRecent([1,2,3], 2, 3), [2,1,3]);
  assert.deepEqual(L.pushRecent([1,2,3], 9, 3), [9,1,2]);
});

test('bfsDegrees respects cap and hubs-only', () => {
  const r = L.bfsDegrees(D, idx, 0, 6, 10, true);
  assert.deepEqual(r.nodes.map(n => n.id).sort(), []); // Bob/Cy/Di have one title each: not hubs
  const all = L.bfsDegrees(D, idx, 0, 6, 10, false);
  assert.equal(all.nodes.length, 3);
  assert.ok(all.nodes.every(n => n.dist === 1));
  assert.equal(L.bfsDegrees(D, idx, 0, 6, 2, false).nodes.length, 2);
  assert.equal(L.defaultGraphFocus(idx), 0);
});

test('guideSeed carries scope and tiers', () => {
  const whole = L.guideSeed(D, idx, 1, null);
  assert.deepEqual(whole.scope, {level:'show'});
  assert.equal(whole.cast[0].tier, undefined);
  const s = L.guideSeed(D, idx, 1, {season:1});
  assert.deepEqual(s.scope, {level:'season', season:1});
  assert.deepEqual(s.cast.map(c => [c.name, c.tier, c.episodes_in_scope]), [['Ann','regular',undefined],['Bob','guest',2],['Cy','guest',1]]);
  assert.equal(s.cast[2].profile_path, null);
  const e = L.guideSeed(D, idx, 1, {season:1, episode:2});
  assert.deepEqual(e.scope, {level:'episode', season:1, episode:2, episode_name:'Two'});
  assert.match(L.formatGuideRequest(e), /Beta Show \(2005\), season 1, episode 2 \(Two\)/);
  assert.match(L.formatGuideRequest(whole), /CastCrumbs Atlas cast note/);
});

test('b64decode checks the decoded length', () => {
  assert.deepEqual(Array.from(L.b64decode('AAEC//7/', 6)), [0,1,2,255,254,255]);
  assert.deepEqual(Array.from(L.b64decode('', 0)), []);
  assert.throws(() => L.b64decode('AAEC', 4));
});

test('addEpisodes appends people and roles without moving core indexes', () => {
  const core = {meta:{people:2}, roles:['','Lead'], people:[[1,'A',0,0],[2,'B',0,0]], titles:[[1,5,'S',2000,'en','x',1,8,0,2,1]], credits:[[0,0,1,0],[0,1,1,1]]};
  const ix = L.buildIndexes(core);
  assert.equal(ix.byPerson.length, 2);
  assert.equal(ix.seasonsByTitle.size, 0);
  L.addEpisodes(core, ix, {roles:['Cop'], people:[[9,'G',0,0]], seasons:[[0,1,[[0,1]],[[1,'Pilot',[[2,2]]]]]]});
  assert.equal(ix.byPerson.length, 3); assert.equal(ix.byPerson[2].length, 0);
  assert.equal(core.people.length, 3); assert.equal(core.roles[2], 'Cop');
  assert.equal(ix.seasonsByTitle.get(0)[0].eps[0][1], 'Pilot');
  const sc = L.scopeCast(core, ix, 0, {season:1, episode:1});
  assert.ok(sc.rows.some(r => r.pi === 2 && r.role === 'Cop'));
});

test('parseRoute: valid routes, strict digits, range, fallback', () => {
  assert.deepEqual(L.parseRoute('#/title/2', 3, 4), {v:'watch', title:2, person:null, oA:null, oB:null});
  assert.equal(L.parseRoute('#/title/3', 3, 4).title, null);
  assert.equal(L.parseRoute('#/title/0x1', 3, 4).title, null);
  assert.equal(L.parseRoute('#/title/1e0', 3, 4).title, null);
  assert.deepEqual(L.parseRoute('#/person/3', 3, 4), {v:'people', title:null, person:3, oA:null, oB:null});
  assert.equal(L.parseRoute('#/person/4', 3, 4).v, 'watch');
  assert.equal(L.parseRoute('#/graph/1', 3, 4).person, 1);
  assert.equal(L.parseRoute('#/overlap/_/2', 3, 4).oB, 2);
  assert.equal(L.parseRoute('#/overlap/1/2', 3, 4).oA, 1);
  assert.equal(L.parseRoute('#/data', 3, 4).v, 'data');
  for (const bad of ['', '#', '#/bogus', '#/title', '#/title/-1', null, undefined]) assert.equal(L.parseRoute(bad, 3, 4).v, 'watch');
});

test('routeOf round-trips parseRoute', () => {
  for (const h of ['#/watch', '#/title/2', '#/people', '#/person/3', '#/graph', '#/graph/1', '#/overlap', '#/overlap/1', '#/overlap/1/2', '#/overlap/_/2', '#/data']) {
    assert.equal(L.routeOf(L.parseRoute(h, 3, 4)), h);
  }
});

test('guideSeed names Wikidata items', () => {
  const seed = L.guideSeed(D, idx, 0, null);
  assert.equal(seed.production.wikidata_id, 'Q10');
  assert.equal(seed.cast[0].wikidata_id, 'Q1');
  assert.doesNotMatch(JSON.stringify(seed), /tmdb|billing/);
});

test('recent titles are kept by Wikidata id, so they survive a data refresh', () => {
  assert.equal(L.titleKey(D.titles[0]), 'movie:10');
  assert.deepEqual(L.recentIndexes(D, ['movie:10', 'movie:999999', 0, null]), [0]);
  assert.deepEqual(L.recentIndexes(D, 'junk'), []);
});
