(function(){
"use strict";
const TVMAZE_IMG_BASE = 'https://static.tvmaze.com/uploads/images/';
const TVMAZE_CREDIT_URL = 'https://www.tvmaze.com/';
const WIKIMEDIA_FILE_BASE = 'https://commons.wikimedia.org/wiki/File:';
const TMDB_PROXY_URL = typeof window !== 'undefined' && typeof window.CCTMDBProxyURL === 'string' ? window.CCTMDBProxyURL.replace(/\/+$/, '') : '';
const TMDB_IMAGE_BASE = 'https://image.tmdb.org/t/p/';

const initials = name => String(name||'').split(/\s+/).filter(Boolean).slice(0,2).map(w=>Array.from(w)[0].toUpperCase()).join('');

function posterTint(id, name){
  const s = `${id == null ? '' : id}:${name == null ? '' : name}`;
  let h = 2166136261 >>> 0;
  for (let i = 0; i < s.length; i++){
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619) >>> 0;
  }
  return h % 12;
}

function parseImgPath(path, meta, kind){
  const empty = { url: null, isLogo: false, isTvmaze: false, creditUrl: null };
  if (!path || path === 0 || typeof path !== 'string') return empty;
  if (path.startsWith('tm:')){
    const rest = path.slice(3).replace(/^\/+/, '');
    if (!rest || /[\\:]/.test(rest) || rest.split('/').some(seg => seg === '..')) return empty;
    return { url: TVMAZE_IMG_BASE + rest, isLogo: false, isTvmaze: true, creditUrl: TVMAZE_CREDIT_URL };
  }
  let isLogo = false;
  let rest = path;
  if (path.startsWith('logo:')){
    isLogo = true;
    rest = path.slice(5);
  }
  if (!rest || /^(?:https?:)?\/\//i.test(rest) || !(meta && meta.img)){
    return { url: null, isLogo, isTvmaze: false, creditUrl: null };
  }
  const prefix = kind === 'poster' ? (meta.post || '') : (meta.prof || '');
  const file = rest.split('?')[0];
  return {
    url: meta.img + prefix + rest,
    isLogo,
    isTvmaze: false,
    creditUrl: file ? WIKIMEDIA_FILE_BASE + file : null,
  };
}
function needsTmdbPoster(pic){
  return !pic || !pic.url || pic.isLogo;
}

if (typeof module !== 'undefined' && module.exports){
  module.exports = { parseImgPath, posterTint, initials, needsTmdbPoster, TVMAZE_IMG_BASE, TVMAZE_CREDIT_URL };
  return;
}
if (typeof document === 'undefined') return;

(async () => {
const main = document.getElementById('main');
const L = window.CCLogic;
/* Payload is V5 columnar Brotli as base64; bootstrap provides window.CCInflate. */
async function loadContainer(id){
  const el = document.getElementById(id);
  const bytes = L.b64decode(el.textContent, +el.dataset.n);
  const { brText, brInts, rawPaths } = L.splitV5Container(bytes);
  const [textBytes, intsBytes] = await Promise.all([window.CCInflate(brText), window.CCInflate(brInts)]);
  return { textBytes, intsBytes, rawPaths };
}
const loadData = async () => {
  const { textBytes, intsBytes, rawPaths } = await loadContainer('cc-data');
  return L.unpackV5Core(textBytes, intsBytes, rawPaths);
};
let D;
try { D = await loadData(); }
catch (err){ const p = document.createElement('p'); p.className = 'empty'; p.textContent = String(err && err.message || err); main.replaceChildren(p); return; }
const M = D.meta;
const PAGE = 60;
const KIND = L.KIND;
const LOCAL_GRAPH_CAP = (window.matchMedia && matchMedia('(min-width:860px)').matches) ? 80 : 48;
const RECENT_KEY = 'cc-recent', RECENT_MAX = 8;
const st = { v:'watch', q:'', kind:'all', lang:'all', pScope:'hubs', page:0, pPage:0, title:null, person:null, oA:null, oB:null, gMode:'degrees', gDepth:6, gHubsOnly:true };
const idx = L.buildIndexes(D);
const { byTitle, byPerson, seasonsByTitle } = idx;
let recents = [];
try { recents = L.recentIndexes(D, JSON.parse(localStorage.getItem(RECENT_KEY)||'[]')); } catch (_) { recents = []; }
const noteRecent = ti => {
  recents = L.pushRecent(recents, ti, RECENT_MAX);
  try { localStorage.setItem(RECENT_KEY, JSON.stringify(recents.map(i => L.titleKey(D.titles[i])))); } catch (_) {}
};
/* Episode data is a second blob, inflated the first time a show that has episodes opens. */
const epTitles = new Set(M.epTitles || []);
let epState = 'idle', epPromise = null;
const ensureEpisodes = () => epPromise || (epPromise = loadContainer('cc-ep').then(({ textBytes, intsBytes, rawPaths }) => {
  L.addEpisodes(D, idx, L.unpackV5Ep(textBytes, intsBytes, rawPaths, M.nRoles));
  epState = 'ready';
}).catch(err => { epState = 'failed'; epPromise = null; throw err; }));
const openTitle = ti => { st.v='watch'; st.title=ti; st.person=null; render(); window.scrollTo(0,0); };

const esc = s => String(s??'').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const norm = L.norm;
const match = L.match;
const restoreSearch = (id, start, end) => {
  const el = document.getElementById(id);
  if (!el) return;
  el.focus();
  try { el.setSelectionRange(start == null ? el.value.length : start, end == null ? el.value.length : end); } catch (_) {}
};
const focusByIdAfter = id => { const n = document.getElementById(id); if (n && n.offsetParent !== null) n.focus({preventScroll: true}); };
const withFocusId = (id, fn) => { fn(); focusByIdAfter(id); };
const focusGraphSelect = () => focusByIdAfter('focus');
const announce = msg => {
  const el = document.getElementById('status');
  el.textContent = msg; el.classList.add('show');
  clearTimeout(announce._t); announce._t = setTimeout(()=>el.classList.remove('show'), 1800);
};
/* Photos and artwork load from Wikimedia Commons or TVmaze when online.
   TMDB is fetched on demand through the configured same-purpose Worker; catalog exports stay static. */
const imgUrl = (path, kind) => parseImgPath(path, M, kind).url;
const faceTile = (alt, decor) => `<div class="face-tile" ${decor?'aria-hidden="true"':`role="img" aria-label="${esc(alt||'')}"`}>${esc(initials(alt)||'?')}</div>`;
const posterTile = (info, decor, slot) => {
  const name = info && info.name != null ? String(info.name) : '';
  const tint = posterTint(info && info.id, name);
  const a11y = decor ? 'aria-hidden="true"' : `role="img" aria-label="${esc(name)}"`;
  if (slot === 'row'){
    return `<div class="poster-tile poster-tile-row" data-tint="${tint}" ${a11y}><span class="poster-bar" aria-hidden="true"></span><span class="poster-init">${esc(initials(name)||'?')}</span></div>`;
  }
  const kindLabel = info && info.kind === 'tv' ? 'TV' : 'Movie';
  const yearText = info && info.year && info.year !== '0' ? String(info.year) : '';
  return `<div class="poster-tile" data-tint="${tint}" ${a11y}><span class="poster-bar" aria-hidden="true"></span><span class="poster-top"><span class="poster-pill">${esc(kindLabel)}</span>${yearText?`<span class="poster-year">${esc(yearText)}</span>`:''}</span><span class="poster-name">${esc(name||'?')}</span></div>`;
};
const fallbackFromDataset = d => d.kind === 'poster'
  ? posterTile({ id: d.tid || '', kind: d.tcat || 'movie', name: d.alt || '', year: d.year || '' }, d.decor === '1', d.slot || 'card')
  : faceTile(d.alt || '', d.decor === '1');
const renderMedia = (pic, opts) => {
  const slot = opts.slot || 'card';
  const kind = opts.kind || 'profile';
  const decor = !!opts.decor;
  if (!pic || !pic.url){
    return kind === 'poster'
      ? posterTile({ id: opts.id, kind: opts.tcat, name: opts.alt, year: opts.year }, decor, slot)
      : faceTile(opts.alt, decor);
  }
  const cls = pic.isLogo ? ' class="poster-logo"' : '';
  const w = slot === 'row' ? 48 : 300;
  const h = slot === 'row' ? 48 : 450;
  const loading = slot === 'hero' ? '' : ' loading="lazy"';
  const extra = kind === 'poster'
    ? ` data-tcat="${esc(opts.tcat||'movie')}" data-year="${esc(opts.year||'')}" data-tid="${esc(opts.id==null?'':String(opts.id))}"`
    : '';
  return `<img${cls} src="${esc(pic.url)}" alt="${decor?'':esc(opts.alt||'')}"${loading} decoding="async" referrerpolicy="no-referrer" width="${w}" height="${h}" data-soft-fail="1" data-kind="${esc(kind)}" data-slot="${esc(slot)}" data-alt="${esc(opts.alt||'')}"${decor?' data-decor="1"':''}${extra}>`;
};
const posterMedia = (t, slot, decor) => renderMedia(parseImgPath(t[8], M, 'poster'), {
  kind: 'poster', slot, decor, alt: t[2], id: t[1], tcat: KIND[t[0]] || 'movie', year: t[3] ? String(t[3]) : '',
});
const personMedia = (p, slot, decor) => renderMedia(parseImgPath(p[2], M, 'profile'), {
  kind: 'profile', slot, decor, alt: p[1],
});
const swapFailedImg = el => {
  if (!el || !el.isConnected) return;
  el.replaceWith(...parseFragment(fallbackFromDataset(el.dataset), false));
};
const bindSoftFailImgs = root => {
  if (!root) return;
  root.querySelectorAll('img[data-soft-fail]').forEach(el => {
    el.removeAttribute('data-soft-fail');
    if (el.complete && el.naturalWidth === 0){
      swapFailedImg(el);
    } else {
      el.addEventListener('error', () => { swapFailedImg(el); }, { once: true });
    }
  });
};
/* HTML templates are escaped at build, then parsed inertly and sanitized before they reach the page. */
/* SANITIZE_DOM off: it silently drops ids such as "lang" that the app looks up; every dynamic value is escaped before it reaches the template, so no data can carry an id. */
const PURIFY = {USE_PROFILES:{html:true,svg:true},ADD_ATTR:['focusable','target','tabindex','role'],SANITIZE_DOM:false};
const parseFragment = (html, svg) => {
  const clean = String(window.DOMPurify.sanitize((svg ? '<svg xmlns="http://www.w3.org/2000/svg">' + html + '</svg>' : html), PURIFY));
  const doc = new DOMParser().parseFromString('<!doctype html><body>' + clean, 'text/html');
  return svg ? Array.from(doc.body.firstElementChild ? doc.body.firstElementChild.childNodes : []) : Array.from(doc.body.childNodes);
};
function setHtml(el, html){ el.replaceChildren(...parseFragment(html, false)); }
function setSvg(el, html){ el.replaceChildren(...parseFragment(html, true)); }
function addHtml(el, html){ el.append(...parseFragment(html, false)); }
/* Look toggle (#look, hub.prefs.v1) is handled by the shared Omnevum look bootstrap in the page head. */

document.getElementById('sub').textContent =
  `${M.movies} movies · ${M.shows} shows · ${M.people} people · ${M.credits} links · target cast ${M.targetCast}`;
document.getElementById('build-meta').textContent =
  `Wikidata titles with selected recent TVmaze show and cast data (CC BY-SA 4.0), merged into this snapshot. Built ${M.built}. Works offline; Wikimedia Commons and TVmaze images load when online. TVmaze episode guides load on demand for TV titles.${TMDB_PROXY_URL ? ' TMDB details load on demand.' : ''}`;

const tmdbImage = (path, size = 'w185') => {
  if (typeof path !== 'string' || !/^\/[A-Za-z0-9_./-]+\.(?:jpe?g|png|webp)$/i.test(path)) return null;
  if (path.split('/').some(part => part === '.' || part === '..')) return null;
  return `${TMDB_IMAGE_BASE}${size}${path}`;
};
const tmdbFetch = async route => {
  if (!TMDB_PROXY_URL) throw new Error('TMDB is not configured for this build.');
  const response = await fetch(`${TMDB_PROXY_URL}${route}`, { method: 'GET', credentials: 'omit', cache: 'no-store', referrerPolicy: 'no-referrer' });
  if (!response.ok) throw new Error(response.status === 429 ? 'TMDB is rate limited right now.' : 'TMDB data is unavailable right now.');
  return response.json();
};
const tmdbErrorMessage = (error, fallback) => error instanceof TypeError ? fallback : (error?.message || fallback);
const tmdbPersonMedia = person => renderMedia({ url: tmdbImage(person.profile_path, 'w185') }, {
  kind: 'profile', slot: 'row', decor: true, alt: person.name,
});
function tmdbCastList(root, cast, emptyText = 'No TMDB cast was returned for this scope.'){
  const ordered = [...(Array.isArray(cast) ? cast : [])].sort((a, b) => (a.order ?? 9999) - (b.order ?? 9999));
  if (!ordered.length){ setHtml(root, `<p class="hint">${esc(emptyText)}</p>`); return; }
  const frag = document.createDocumentFragment();
  for (const person of ordered){
    const row = document.createElement('div'); row.className = 'row tmdb-row';
    setHtml(row, `${tmdbPersonMedia(person)}<div><strong>${esc(person.name)}</strong><div class="muted">${esc(person.character || 'Cast')}</div></div>`);
    frag.appendChild(row);
  }
  root.replaceChildren(frag); bindSoftFailImgs(root);
}
function tmdbPosterChoices(root, posters, choose){
  const choices = (Array.isArray(posters) ? posters : []).filter(p => tmdbImage(p.file_path, 'w92'));
  if (!choices.length){ root.hidden = true; root.replaceChildren(); return; }
  root.hidden = false;
  const frag = document.createDocumentFragment();
  choices.forEach((poster, index) => {
    const button = document.createElement('button'); button.type = 'button'; button.className = 'tmdb-poster-option';
    button.setAttribute('aria-label', `Use TMDB poster ${index + 1}${poster.iso_639_1 ? `, ${poster.iso_639_1}` : ''}`);
    button.append(document.createElement('img'));
    const image = button.firstElementChild;
    image.src = tmdbImage(poster.file_path, 'w185'); image.alt = ''; image.loading = 'lazy'; image.decoding = 'async';
    image.referrerPolicy = 'no-referrer';
    image.addEventListener('error', () => button.remove(), { once: true });
    button.addEventListener('click', () => choose(poster.file_path)); frag.appendChild(button);
  });
  root.replaceChildren(frag);
}
async function loadTmdbPanel(t, box){
  if (!box || !TMDB_PROXY_URL || !/^tt\d{5,12}$/.test(String(t[5] || ''))) return;
  const status = box.querySelector('[data-tmdb-status]');
  const castRoot = box.querySelector('[data-tmdb-cast]');
  const seasonSelect = box.querySelector('[data-tmdb-season]');
  const episodeSelect = box.querySelector('[data-tmdb-episode]');
  const postersRoot = box.querySelector('[data-tmdb-posters]');
  const titleRoute = `/v1/title/${KIND[t[0]]}/${encodeURIComponent(t[5])}`;
  let currentTitle;
  try {
    currentTitle = await tmdbFetch(titleRoute);
    if (!box.isConnected) return;
    const hero = document.querySelector('.hero');
    const posterUrl = tmdbImage(currentTitle.poster_path, 'w500');
    if (hero && posterUrl){
      const selected = { url: posterUrl, isLogo: false };
      hero.replaceChildren(...parseFragment(renderMedia(selected, {
        kind: 'poster', slot: 'hero', decor: false, alt: t[2], id: t[1], tcat: KIND[t[0]], year: t[3] ? String(t[3]) : '',
      }), false));
      bindSoftFailImgs(hero);
    }
    const selectPoster = path => {
      const url = tmdbImage(path, 'w500'); if (!url || !hero) return;
      hero.replaceChildren(...parseFragment(renderMedia({ url, isLogo: false }, {
        kind: 'poster', slot: 'hero', decor: false, alt: t[2], id: t[1], tcat: KIND[t[0]], year: t[3] ? String(t[3]) : '',
      }), false));
      bindSoftFailImgs(hero);
    };
    tmdbPosterChoices(postersRoot, currentTitle.posters, selectPoster);
    tmdbCastList(castRoot, currentTitle.cast, 'No series cast was returned by TMDB.');
    status.textContent = `TMDB cast · ${currentTitle.cast.length} people. These live records are not included in CastCrumbs exports.`;
    if (currentTitle.media_type !== 'tv' || !Array.isArray(currentTitle.seasons) || !currentTitle.seasons.length) return;
    seasonSelect.replaceChildren(new Option('Whole series', ''));
    currentTitle.seasons.forEach(season => seasonSelect.add(new Option(`${season.name} · ${season.episode_count} episodes`, String(season.season_number))));
    seasonSelect.hidden = false;
    seasonSelect.addEventListener('change', async () => {
      episodeSelect.replaceChildren(new Option('All episodes', '')); episodeSelect.hidden = true;
      if (!seasonSelect.value){ tmdbCastList(castRoot, currentTitle.cast); status.textContent = `TMDB series cast · ${currentTitle.cast.length} people.`; return; }
      const season = seasonSelect.value;
      status.textContent = 'Loading season credits…';
      try {
        const result = await tmdbFetch(`/v1/tv/${currentTitle.id}/season/${season}`);
        if (!box.isConnected || seasonSelect.value !== season) return;
        tmdbCastList(castRoot, result.cast, 'No season cast was returned by TMDB.');
        status.textContent = `TMDB season ${season} cast · ${result.cast.length} people.`;
        result.episodes.forEach(episode => episodeSelect.add(new Option(`E${episode.episode_number} · ${episode.name || 'Untitled'}`, String(episode.episode_number))));
        if (result.episodes.length) episodeSelect.hidden = false;
      } catch (error) { status.textContent = tmdbErrorMessage(error, 'TMDB season data is unavailable right now.'); }
    });
    episodeSelect.addEventListener('change', async () => {
      if (!episodeSelect.value){ seasonSelect.dispatchEvent(new Event('change')); return; }
      const season = seasonSelect.value, episode = episodeSelect.value;
      status.textContent = 'Loading episode credits…';
      try {
        const result = await tmdbFetch(`/v1/tv/${currentTitle.id}/season/${season}/episode/${episode}`);
        if (!box.isConnected || seasonSelect.value !== season || episodeSelect.value !== episode) return;
        tmdbCastList(castRoot, result.cast, 'No episode guest cast was returned by TMDB.');
        status.textContent = `TMDB S${season}·E${episode} cast · ${result.cast.length} people.`;
      } catch (error) { status.textContent = tmdbErrorMessage(error, 'TMDB episode data is unavailable right now.'); }
    });
  } catch (error) {
    if (box.isConnected) status.textContent = tmdbErrorMessage(error, 'TMDB data is unavailable right now. The local catalog is still shown.');
  }
}
function initTvmazePanel(t, box, onEpisodeSelect){
  if (!box || !window.CCTVmaze) return;
  const status = box.querySelector('[data-tvmaze-status]');
  const loadButton = box.querySelector('[data-tvmaze-load]');
  const searchToggle = box.querySelector('[data-tvmaze-search-toggle]');
  const searchBox = box.querySelector('[data-tvmaze-search-box]');
  const searchInput = box.querySelector('[data-tvmaze-query]');
  const searchButton = box.querySelector('[data-tvmaze-search]');
  const results = box.querySelector('[data-tvmaze-results]');
  const seasonSelect = box.querySelector('[data-tvmaze-season]');
  const episodeSelect = box.querySelector('[data-tvmaze-episode]');
  const seasonField = seasonSelect.closest('label');
  const episodeField = episodeSelect.closest('label');
  const summary = box.querySelector('[data-tvmaze-summary]');
  const imdb = String(t[5] || '');
  const hasImdb = /^tt\d{5,12}$/.test(imdb);
  let guide = null;
  let busy = false;
  searchInput.value = String(t[2] || '').slice(0, 120);
  loadButton.textContent = hasImdb ? 'Load exact IMDb match' : 'Search by show title';
  searchToggle.setAttribute('aria-expanded', 'false');

  const setBusy = value => {
    busy = value;
    loadButton.disabled = value;
    searchButton.disabled = value;
    status.setAttribute('aria-busy', value ? 'true' : 'false');
  };
  const showManualSearch = () => {
    searchBox.hidden = false;
    searchToggle.setAttribute('aria-expanded', 'true');
    searchToggle.textContent = 'Hide title search';
    searchInput.focus();
  };
  const presentEpisodes = value => {
    if (!box.isConnected) return;
    guide = value;
    results.replaceChildren();
    seasonSelect.replaceChildren(new Option('Choose a season', ''));
    episodeSelect.replaceChildren(new Option('Choose an episode', ''));
    seasonSelect.hidden = true;
    episodeSelect.hidden = true;
    seasonField.hidden = true;
    episodeField.hidden = true;
    summary.replaceChildren();
    const showLink = document.createElement('a');
    showLink.href = value.show.url;
    showLink.target = '_blank';
    showLink.rel = 'noopener';
    showLink.textContent = `TVmaze: ${value.show.name}${value.show.premiered ? ` · premiered ${value.show.premiered}` : ''}`;
    summary.appendChild(showLink);
    if (!value.episodes.length){
      status.textContent = 'TVmaze has no episode records for this show.';
      return;
    }
    const seasons = [...new Set(value.episodes.map(episode => episode.season))].sort((a, b) => a - b);
    seasons.forEach(number => {
      const count = value.episodes.filter(episode => episode.season === number).length;
      seasonSelect.add(new Option(number === 0 ? `Specials · ${count} episode${count === 1 ? '' : 's'}` : `Season ${number} · ${count} episode${count === 1 ? '' : 's'}`, String(number)));
    });
    seasonSelect.hidden = false;
    seasonField.hidden = false;
    status.textContent = `TVmaze episode guide loaded · ${value.episodes.length} episodes across ${seasons.length} seasons. Choose a season and episode. Provider data stays out of the offline cast catalog and exports.`;
  };
  const loadExact = async () => {
    if (busy) return;
    setBusy(true);
    status.textContent = 'Looking up this exact IMDb id on TVmaze…';
    try { presentEpisodes(await window.CCTVmaze.lookupByImdb(imdb)); }
    catch (error){
      if (!box.isConnected) return;
      status.textContent = error instanceof TypeError ? 'TVmaze could not be reached. Check the connection and try again.' : (error.message || 'TVmaze episode data is unavailable right now.');
      showManualSearch();
    } finally { setBusy(false); }
  };
  const chooseShow = async show => {
    if (busy) return;
    setBusy(true);
    status.textContent = `Loading episodes for ${show.name}…`;
    try { presentEpisodes(await window.CCTVmaze.lookupByShowId(show.id, show.name, show.premiered)); }
    catch (error){
      if (box.isConnected) status.textContent = error instanceof TypeError ? 'TVmaze could not be reached. Check the connection and try again.' : (error.message || 'TVmaze episode data is unavailable right now.');
    } finally { setBusy(false); }
  };
  const search = async () => {
    if (busy) return;
    setBusy(true);
    results.replaceChildren();
    status.textContent = 'Searching TVmaze. Choose the matching show if more than one result appears…';
    try {
      const shows = await window.CCTVmaze.searchShows(searchInput.value);
      if (!box.isConnected) return;
      results.replaceChildren();
      if (!shows.length){ status.textContent = 'TVmaze found no matching shows. Edit the title and search again.'; return; }
      const list = document.createElement('div');
      list.className = 'tvmaze-results';
      shows.forEach(show => {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'tvmaze-result';
        button.textContent = `${show.name}${show.premiered ? ` · ${show.premiered.slice(0, 4)}` : ''}`;
        button.setAttribute('aria-label', `Use TVmaze match ${show.name}${show.premiered ? `, premiered ${show.premiered}` : ''}`);
        button.addEventListener('click', () => chooseShow(show));
        list.appendChild(button);
      });
      results.appendChild(list);
      status.textContent = `${shows.length} TVmaze match${shows.length === 1 ? '' : 'es'} found. Select the correct show to load its episode guide.`;
    } catch (error){
      if (box.isConnected) status.textContent = error instanceof TypeError ? 'TVmaze could not be reached. Check the connection and try again.' : (error.message || 'TVmaze search is unavailable right now.');
    } finally { setBusy(false); }
  };

  loadButton.addEventListener('click', () => {
    if (hasImdb) loadExact();
    else { showManualSearch(); search(); }
  });
  searchToggle.addEventListener('click', () => {
    if (searchBox.hidden) showManualSearch();
    else {
      searchBox.hidden = true;
      searchToggle.setAttribute('aria-expanded', 'false');
      searchToggle.textContent = 'Search by title instead';
    }
  });
  searchButton.addEventListener('click', search);
  searchInput.addEventListener('keydown', event => {
    if (event.key === 'Enter'){ event.preventDefault(); search(); }
  });
  seasonSelect.addEventListener('change', () => {
    episodeSelect.replaceChildren(new Option('Choose an episode', ''));
    episodeSelect.hidden = !seasonSelect.value;
    episodeField.hidden = !seasonSelect.value;
    summary.querySelector('[data-tvmaze-episode-name]')?.remove();
    if (!seasonSelect.value || !guide) return;
    const season = Number(seasonSelect.value);
    guide.episodes.filter(episode => episode.season === season).forEach(episode => {
      const label = episode.number === null
        ? `Special · ${episode.name}`
        : `E${episode.number} · ${episode.name}`;
      episodeSelect.add(new Option(label, String(episode.id)));
    });
  });
  episodeSelect.addEventListener('change', () => {
    summary.querySelector('[data-tvmaze-episode-name]')?.remove();
    if (!guide || !episodeSelect.value) return;
    const episode = guide.episodes.find(item => item.id === Number(episodeSelect.value));
    if (!episode) return;
    const detail = document.createElement('p');
    detail.dataset.tvmazeEpisodeName = '';
    detail.className = 'hint';
    detail.textContent = `${episode.season === 0 ? 'Special' : `Season ${episode.season}`}${episode.number === null ? '' : ` · Episode ${episode.number}`} · ${episode.name}${episode.airdate ? ` · aired ${episode.airdate}` : ''}`;
    summary.appendChild(detail);
    const localScope = onEpisodeSelect ? onEpisodeSelect(episode) : null;
    status.textContent = `TVmaze episode selected · ${episode.name}${localScope === 'episode' ? ' Local cast view switched to this episode.' : localScope === 'season' ? ' Local cast view switched to this season; this exact episode is not in the offline atlas.' : ' This episode has no matching local cast entry.'}`;
  });
}
const tmdbArtworkCache = new Map();
const tmdbArtworkQueue = [];
let tmdbArtworkActive = 0, tmdbArtworkObserver = null;
const drainTmdbArtworkQueue = () => {
  while (tmdbArtworkActive < 4 && tmdbArtworkQueue.length){
    const task = tmdbArtworkQueue.shift(); tmdbArtworkActive++;
    tmdbFetch(`/v1/art/${task.kind}/${encodeURIComponent(task.imdb)}`)
      .then(task.resolve, () => task.resolve(null))
      .finally(() => { tmdbArtworkActive--; drainTmdbArtworkQueue(); });
  }
};
function requestTmdbArtwork(kind, imdb){
  const key = `${kind}:${imdb}`;
  if (tmdbArtworkCache.has(key)) return tmdbArtworkCache.get(key);
  const promise = new Promise(resolve => { tmdbArtworkQueue.push({ kind, imdb, resolve }); drainTmdbArtworkQueue(); });
  tmdbArtworkCache.set(key, promise);
  return promise;
}
function addTmdbArtworkToCard(ti, card){
  if (!card) return;
  const t = D.titles[ti], kind = KIND[t[0]], imdb = String(t[5] || '');
  if (!TMDB_PROXY_URL || !/^tt\d{5,12}$/.test(imdb) || !needsTmdbPoster(parseImgPath(t[8], M, 'poster'))) return;
  requestTmdbArtwork(kind, imdb).then(result => {
    if (!result || !card.isConnected) return;
    const url = tmdbImage(result.poster_path, 'w342');
    const tile = card.querySelector('.poster-tile');
    if (!url || !tile) return;
    tile.replaceWith(...parseFragment(renderMedia({ url, isLogo: false }, {
      kind: 'poster', slot: 'card', decor: true, alt: t[2], id: t[1], tcat: kind, year: t[3] ? String(t[3]) : '',
    }), false));
    bindSoftFailImgs(card);
  });
}
function observeTmdbArtwork(ids, grid){
  tmdbArtworkObserver?.disconnect(); tmdbArtworkObserver = null;
  if (!TMDB_PROXY_URL) return;
  const candidates = ids.filter(ti => {
    const t = D.titles[ti];
    return /^tt\d{5,12}$/.test(String(t[5] || '')) && needsTmdbPoster(parseImgPath(t[8], M, 'poster'));
  });
  if (!candidates.length) return;
  if (typeof IntersectionObserver === 'undefined'){
    for (const ti of candidates.slice(0, 12)) addTmdbArtworkToCard(ti, grid.querySelector(`button[data-i="${ti}"]`));
    return;
  }
  const observer = tmdbArtworkObserver = new IntersectionObserver(entries => {
    for (const entry of entries){
      if (!entry.isIntersecting) continue;
      observer.unobserve(entry.target);
      const button = entry.target;
      addTmdbArtworkToCard(+button.dataset.i, button);
    }
  }, { rootMargin: '180px 0px' });
  for (const ti of candidates){
    const button = grid.querySelector(`button[data-i="${ti}"]`);
    if (button) observer.observe(button);
  }
}

function stats(){
  return `<div class="stats">
    <span class="chip">${M.movies} movies</span>
    <span class="chip">${M.shows} shows</span>
    <span class="chip">${M.people} people</span>
    <span class="chip">${M.credits} cast links</span>
  </div>`;
}
function pager(page, pages, total, shown){
  return `<div class="toolbar" style="justify-content:space-between">
    <p class="hint" style="margin:0">${shown} of ${total}</p>
    <div style="display:flex;gap:8px;align-items:center">
      <button type="button" id="prev" ${page<=0?'disabled':''}>Prev</button>
      <span class="hint">${page+1}/${pages}</span>
      <button type="button" id="next" ${page>=pages-1?'disabled':''}>Next</button>
    </div>
  </div>`;
}
function titleLangs(){
  const s = new Set();
  for (const t of D.titles) if (t[4]) s.add(t[4]);
  return [...s].sort();
}
function filteredTitles(){
  const q = norm(st.q);
  const out = [];
  for (let i=0;i<D.titles.length;i++){
    const t = D.titles[i];
    if (st.kind!=='all' && KIND[t[0]]!==st.kind) continue;
    if (st.lang!=='all' && String(t[4]||'')!==st.lang) continue;
    if (!match(`${t[2]} ${t[3]||''} ${t[4]||''}`, q)) continue;
    out.push(i);
  }
  out.sort((a,b)=> (D.titles[a][6]||1e9)-(D.titles[b][6]||1e9) || a-b);
  return out;
}
const collator = new Intl.Collator(undefined, {sensitivity:'base'});
let _peopleCache = null;
function getPeopleCache(){
  if (_peopleCache) return _peopleCache;
  const all = [];
  for (let i=0;i<M.people;i++) if (byPerson[i].length) all.push(i);
  all.sort((a,b)=> collator.compare(D.people[a][1], D.people[b][1]));
  const hubs = all.filter(i => byPerson[i].length >= 2);
  _peopleCache = { all, hubs, hubN: hubs.length };
  return _peopleCache;
}
function filteredPeople(){
  const q = norm(st.q);
  const { all, hubs } = getPeopleCache();
  if (!q) return st.pScope==='hubs' ? hubs : all;
  return all.filter(i => match(D.people[i][1], q));
}

function renderTitles(){
  if (st.title!=null) return renderTitle(st.title);
  const ids = filteredTitles();
  const pages = Math.max(1, Math.ceil(ids.length/PAGE));
  if (st.page>pages-1) st.page = Math.max(0,pages-1);
  const slice = ids.slice(st.page*PAGE, st.page*PAGE+PAGE);
  const langs = titleLangs();
  setHtml(main, `
  <h2 class="ask">What are you watching?</h2>
  <div class="toolbar">
    <label class="field"><span>Search a title</span><input id="q" type="search" value="${esc(st.q)}" placeholder="Title, year, language" autocomplete="off"></label>
  </div>
  ${(!st.q && recents.length) ? `<div class="panel recents"><h2>Recent</h2><div class="chips" id="recents">${recents.map(ti=>`<button type="button" class="chipbtn" data-t="${ti}">${esc(D.titles[ti][2])}</button>`).join('')}</div></div>` : ''}
  <p class="hint">Open a title for its cast, then narrow by season or episode. “Short cast” means fewer than ${M.targetCast} names were available.</p>
  <div class="toolbar">
    <label class="field" style="flex:0 0 150px"><span>Type</span>
      <select id="kind">
        <option value="all">All</option>
        <option value="movie" ${st.kind==='movie'?'selected':''}>Movies</option>
        <option value="tv" ${st.kind==='tv'?'selected':''}>Shows</option>
      </select>
    </label>
    <label class="field" style="flex:0 0 150px"><span>Language</span>
      <select id="lang">
        <option value="all">All</option>
        ${langs.map(l=>`<option value="${esc(l)}" ${st.lang===l?'selected':''}>${esc(l)}</option>`).join('')}
      </select>
    </label>
  </div>
  ${pager(st.page, pages, ids.length, slice.length)}
  <div class="grid" id="grid"></div>`);
  const grid = document.getElementById('grid');
  if (!slice.length) setHtml(grid, `<p class="empty">No titles</p>`);
  const frag = document.createDocumentFragment();
  for (const i of slice){
    const t = D.titles[i];
    const art = document.createElement('article');
    art.className = 'card';
    const rank = t[6] ? `#${t[6]} · ` : '';
    const lang = t[4] ? ` · ${t[4]}` : '';
    const short = t[10]===2 ? ' · short cast' : '';
    setHtml(art, `<button type="button" class="face" data-i="${i}">${posterMedia(t, 'card', 1)}
      <div class="meta"><strong>${esc(t[2])}</strong><div class="muted">${rank}${KIND[t[0]]} · ${t[3]||'?'}${esc(lang)} · ${byTitle[i].length} cast${short}</div></div></button>`);
    frag.appendChild(art);
  }
  grid.appendChild(frag);
  observeTmdbArtwork(slice, grid);
  document.getElementById('q').oninput = e => { const s = e.target.selectionStart, t = e.target.selectionEnd; st.q=e.target.value; st.page=0; render(); restoreSearch('q', s, t); };
  document.getElementById('kind').onchange = e => { const v = e.target.value; withFocusId('kind', () => { st.kind=v; st.page=0; render(); }); };
  document.getElementById('lang').onchange = e => { const v = e.target.value; withFocusId('lang', () => { st.lang=v; st.page=0; render(); }); };
  const rc = document.getElementById('recents');
  if (rc) rc.onclick = e => { const b = e.target.closest('button[data-t]'); if (b) openTitle(+b.dataset.t); };
  document.getElementById('prev').onclick = () => withFocusId('prev', () => { st.page--; render(); });
  document.getElementById('next').onclick = () => withFocusId('next', () => { st.page++; render(); });
  grid.onclick = e => {
    const b = e.target.closest('button[data-i]'); if (!b) return;
    openTitle(+b.dataset.i);
  };
}

const guideSeedFromPack = (ti, scope) => L.guideSeed(D, idx, ti, scope);
const formatGuideRequest = seed => L.formatGuideRequest(seed);
async function copyText(text, out, successMessage){
  if (out) out.value = text;
  try {
    await navigator.clipboard.writeText(text);
  } catch (e) {
    if (out) { out.focus(); out.select(); }
    announce('Copy failed — select the text');
    return false;
  }
  announce(successMessage);
  return true;
}
async function copyGuideRequest(ti, scope){
  const text = formatGuideRequest(guideSeedFromPack(ti, scope));
  return copyText(text, document.getElementById('guide-out'), 'Cast note copied');
}
function downloadGuideSeed(ti, scope){
  const seed = guideSeedFromPack(ti, scope);
  const blob = new Blob([JSON.stringify(seed, null, 2)], {type:'application/json'});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  const safe = String(seed.production.name||'title').replace(/[^\w\-]+/g,'_').slice(0,60);
  const sc = seed.scope.level==='show' ? '' : seed.scope.level==='season' ? `-S${seed.scope.season}` : `-S${seed.scope.season}E${seed.scope.episode}`;
  a.download = `castcrumbs-cast-${safe}${sc}.json`;
  a.click();
  URL.revokeObjectURL(a.href);
}

function renderTitle(i){
  if (epTitles.has(i) && epState !== 'ready'){
    setHtml(main, '<p class="empty">Loading episodes…</p>');
    ensureEpisodes().then(() => { if (st.title === i && st.v === 'watch') render(); })
      .catch(() => { setHtml(main, '<p class="empty">Could not read the episode data in this file.</p>'); });
    return;
  }
  noteRecent(i);
  const t = D.titles[i];
  const pic = parseImgPath(t[8], M, 'poster');
  const seasons = seasonsByTitle.get(i) || [];
  const cur = {season:null, episode:null};
  setHtml(main, `
  <p><button type="button" id="back">← Watch</button></p>
  <div class="detail two">
    <div class="hero">${posterMedia(t, 'hero', 0)}</div>
    <div>
      <h2 style="font-family:var(--type-display);margin:0 0 6px;font-size:1.5rem">${esc(t[2])}</h2>
      <p class="muted">${KIND[t[0]]} · ${t[3]||'?'} ${t[6]?`· rank ${t[6]} by wiki links`:''} ${t[4]?`· ${esc(t[4])}`:''}${t[10]===2?' · short cast':''}</p>
      ${t[10]===2?`<p class="hint">Short cast: this title has fewer than ${M.targetCast} cast members in the atlas.</p>`:''}
      <div class="links">
        <a href="https://www.wikidata.org/wiki/Q${t[1]}" target="_blank" rel="noopener">Wikidata</a>
        ${t[5]?`<a href="https://www.imdb.com/title/${esc(t[5])}/" target="_blank" rel="noopener">IMDb</a>`:''}
        ${pic.creditUrl?`<a href="${esc(pic.creditUrl)}" target="_blank" rel="noopener">Photo credit</a>`:''}
      </div>
      ${seasons.length?`<div class="panel" style="margin-top:12px">
        <h2>View cast by</h2>
        <div class="chips" id="sSel" role="group" aria-label="Season"></div>
        <div class="chips" id="eSel" role="group" aria-label="Episode" hidden></div>
      </div>`:''}
      ${KIND[t[0]]==='tv'?`<div class="panel tvmaze-panel" style="margin-top:12px" data-tvmaze-panel>
        <h2>Season and episode guide</h2>
        <p class="hint" data-tvmaze-status role="status" aria-live="polite">Episode details are requested from TVmaze when you load this guide. Choose a season and episode to update the local cast view when a matching offline entry exists.</p>
        <div class="tvmaze-actions">
          <button type="button" class="primary" data-tvmaze-load></button>
          <button type="button" data-tvmaze-search-toggle>Search by title instead</button>
        </div>
        <div class="tvmaze-search" data-tvmaze-search-box hidden>
          <label class="field"><span>TV show title</span><input type="search" maxlength="120" autocomplete="off" data-tvmaze-query value="${esc(t[2])}"></label>
          <button type="button" data-tvmaze-search>Search TVmaze</button>
          <div data-tvmaze-results></div>
        </div>
        <div class="tvmaze-controls">
          <label class="field"><span>Season</span><select data-tvmaze-season hidden><option value="">Choose a season</option></select></label>
          <label class="field"><span>Episode</span><select data-tvmaze-episode hidden><option value="">Choose an episode</option></select></label>
        </div>
        <div data-tvmaze-summary></div>
        <p class="hint">TVmaze episode information stays separate from the offline cast catalog and exports. The selection switches the local cast view only when that season or episode is present in the snapshot.</p>
      </div>`:''}
      ${TMDB_PROXY_URL && /^tt\d{5,12}$/.test(String(t[5]||''))?`<div class="panel tmdb-panel" style="margin-top:12px" data-tmdb-panel>
        <h2>TMDB cast and artwork</h2>
        <p class="hint" data-tmdb-status role="status" aria-live="polite">Loading TMDB details…</p>
        <div class="tmdb-controls">
          <label class="field"><span>TMDB season</span><select data-tmdb-season hidden><option value="">Whole series</option></select></label>
          <label class="field"><span>TMDB episode</span><select data-tmdb-episode hidden><option value="">All episodes</option></select></label>
        </div>
        <div class="tmdb-posters" data-tmdb-posters aria-label="Alternate TMDB posters" hidden></div>
        <div class="list" data-tmdb-cast></div>
        <p class="hint">TMDB cast and season records load when this title opens. They stay out of the local catalog and its cast-note downloads.</p>
      </div>`:''}
      <div class="panel" style="margin-top:12px">
        <h2 id="castH">Cast</h2>
        <div class="list" id="list"></div>
      </div>
      <div class="panel" style="margin-top:12px">
        <h2>Cast note</h2>
        <p class="hint">Copy this cast as plain text or save it as JSON. The cast is a corpus hint, not a verified credit list.</p>
        <p class="hint" id="guide-scope"></p>
        <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:8px">
          <button type="button" class="primary" id="guide-copy">Copy cast note</button>
          <button type="button" id="guide-dl">Download cast JSON</button>
        </div>
        <label class="field" style="margin-top:10px"><span>Cast note</span><textarea id="guide-out" readonly style="width:100%;min-height:120px;border:1px solid var(--line);border-radius:8px;padding:8px;background:var(--bg)"></textarea></label>
      </div>
    </div>
  </div>`);
  document.getElementById('back').onclick = () => goBack(() => { st.title=null; });
  const list = document.getElementById('list');
  const tmdbBox = document.querySelector('[data-tmdb-panel]');
  const tvmazeBox = document.querySelector('[data-tvmaze-panel]');
  const castH = document.getElementById('castH');
  const scopeNote = document.getElementById('guide-scope');
  const sSel = document.getElementById('sSel'), eSel = document.getElementById('eSel');
  const chip = (attr, val, text, on) => `<button type="button" class="chipbtn" ${attr}="${val}" aria-pressed="${on?'true':'false'}">${esc(text)}</button>`;

  const paint = () => {
    const sc = L.scopeCast(D, idx, i, cur);
    const heading = sc.level==='show' ? 'Cast' : sc.level==='season' ? `Season ${sc.season}` : `S${sc.season}·E${sc.episode}${sc.episodeName?` ${sc.episodeName}`:''}`;
    castH.textContent = `${heading} (${sc.rows.length})`;
    scopeNote.textContent = `Scope: ${L.scopeLabel(L.guideSeed(D, idx, i, cur).scope)}.`;
    list.textContent = '';
    if (!sc.rows.length){
      setHtml(list, `<p class="hint">${sc.level==='episode'?'No cast recorded for this episode.':sc.level==='season'?'No cast recorded for this season.':'No cast recorded.'}</p>`);
      return;
    }
    const frag = document.createDocumentFragment();
    for (const r of sc.rows){
      const p = D.people[r.pi];
      const linked = byPerson[r.pi].length > 0;
      let extra = '';
      if (r.tier==='cast') extra = p[3] ? `${p[3]} credits` : '';
      else if (r.tier==='regular') extra = 'season cast';
      else extra = sc.level==='season' ? `guest · ${r.n} episode${r.n>1?'s':''}` : 'guest';
      const seen = linked ? L.alsoSeenIn(D, idx, r.pi, i, 3) : [];
      const row = document.createElement('div');
      row.className = 'row';
      setHtml(row, `${personMedia(p, 'row', 1)}
        <div>${linked?`<button type="button" class="linkish" data-p="${r.pi}">${esc(p[1])}</button>`:`<strong>${esc(p[1])}</strong>`}
        <div class="muted">${esc(r.role||'Cast')}${extra?` · ${esc(extra)}`:''}</div>
        ${seen.length?`<div class="seen" aria-label="Also seen in"><span class="hint">Also in</span>${seen.map(ti=>`<button type="button" class="chipbtn" data-t="${ti}">${esc(D.titles[ti][2])}</button>`).join('')}</div>`:''}</div>
        ${linked?`<button type="button" data-p="${r.pi}">Open</button>`:''}`);
      frag.appendChild(row);
    }
    list.appendChild(frag);
    bindSoftFailImgs(list);
  };
  const paintChips = () => {
    if (!sSel) return;
    setHtml(sSel, chip('data-s','',  'Whole show', cur.season===null) + seasons.map(s => chip('data-s', s.n, `S${s.n}`, cur.season===s.n)).join(''));
    const s = cur.season===null ? null : seasons.find(x => x.n===cur.season);
    eSel.hidden = !s;
    setHtml(eSel, s ? chip('data-e','','All episodes', cur.episode===null) + s.eps.map(e => chip('data-e', e[0], `E${e[0]}`, cur.episode===e[0])).join('') : '');
    const sel = s && cur.episode!==null ? s.eps.find(e => e[0]===cur.episode) : null;
    if (sel && sel[1]) addHtml(eSel, `<p class="hint" style="flex-basis:100%;margin:4px 0 0">E${sel[0]} · ${esc(sel[1])}</p>`);
  };
  if (sSel){
    const focusChip = (box, attr, val) => { const b = box && box.querySelector('button[' + attr + '="' + String(val).replace(/"/g,'') + '"]'); if (b) b.focus({preventScroll:true}); };
    sSel.onclick = e => {
      const b = e.target.closest('button[data-s]'); if (!b) return;
      cur.season = b.dataset.s==='' ? null : +b.dataset.s; cur.episode = null;
      paintChips(); paint();
      focusChip(sSel, 'data-s', cur.season===null ? '' : cur.season);
    };
    eSel.onclick = e => {
      const b = e.target.closest('button[data-e]'); if (!b) return;
      cur.episode = b.dataset.e==='' ? null : +b.dataset.e;
      paintChips(); paint();
      focusChip(eSel, 'data-e', cur.episode===null ? '' : cur.episode);
    };
    paintChips();
  }
  paint();
  if (tvmazeBox) initTvmazePanel(t, tvmazeBox, episode => {
    const localSeason = seasons.find(season => season.n === episode.season);
    if (!localSeason) return null;
    cur.season = episode.season;
    const hasLocalEpisode = episode.number !== null && localSeason.eps.some(local => local[0] === episode.number);
    cur.episode = hasLocalEpisode ? episode.number : null;
    paintChips();
    paint();
    return hasLocalEpisode ? 'episode' : 'season';
  });
  if (tmdbBox) loadTmdbPanel(t, tmdbBox);
  list.onclick = e => {
    const tb = e.target.closest('button[data-t]');
    if (tb) return openTitle(+tb.dataset.t);
    const b = e.target.closest('[data-p]'); if (!b) return;
    st.person = +b.dataset.p; st.v='people'; st.title=null; render();
  };
  document.getElementById('guide-copy').onclick = () => { copyGuideRequest(i, cur); };
  document.getElementById('guide-dl').onclick = () => { downloadGuideSeed(i, cur); };
}

function renderPeople(){
  if (st.person!=null) return renderPerson(st.person);
  const ids = filteredPeople();
  const pages = Math.max(1, Math.ceil(ids.length/PAGE));
  if (st.pPage>pages-1) st.pPage = Math.max(0,pages-1);
  const slice = ids.slice(st.pPage*PAGE, st.pPage*PAGE+PAGE);
  const searching = !!norm(st.q);
  const { hubN } = getPeopleCache();
  setHtml(main, stats() + `
  <p class="hint">Search a face for who they are and what else they were in. Hub faces appear in two or more atlas titles — those are the recognition bridges.</p>
  <div class="toolbar">
    <label class="field"><span>Search people</span><input id="q" type="search" value="${esc(st.q)}" placeholder="Name"></label>
    <label class="field" style="flex:0 0 180px"><span>Show</span>
      <select id="scope" ${searching?'disabled':''}>
        <option value="hubs" ${st.pScope==='hubs'?'selected':''}>Hub faces (${hubN})</option>
        <option value="all" ${st.pScope==='all'||searching?'selected':''}>All people A–Z</option>
      </select>
    </label>
  </div>
  <h2 style="font-family:var(--type-display);font-size:1.1rem;margin:0 0 8px">${searching?'Matches':(st.pScope==='hubs'?'Hub faces':'All people')}</h2>
  ${pager(st.pPage, pages, ids.length, slice.length)}
  <div class="grid" id="grid"></div>`);
  const grid = document.getElementById('grid');
  if (!slice.length) setHtml(grid, `<p class="empty">${st.pScope==='hubs'&&!searching?'No hub faces in this corpus yet. Switch to All people.':'No people'}</p>`);
  const frag = document.createDocumentFragment();
  for (const i of slice){
    const p = D.people[i];
    const art = document.createElement('article');
    art.className = 'card';
    setHtml(art, `<button type="button" class="face" data-i="${i}">${personMedia(p, 'card', 1)}
      <div class="meta"><strong>${esc(p[1])}</strong><div class="muted">${byPerson[i].length} atlas title${byPerson[i].length===1?'':'s'}</div></div></button>`);
    frag.appendChild(art);
  }
  grid.appendChild(frag);
  document.getElementById('q').oninput = e => { const s = e.target.selectionStart, t = e.target.selectionEnd; st.q=e.target.value; st.pPage=0; render(); restoreSearch('q', s, t); };
  document.getElementById('scope').onchange = e => { const v = e.target.value; withFocusId('scope', () => { st.pScope=v; st.pPage=0; render(); }); };
  document.getElementById('prev').onclick = () => withFocusId('prev', () => { st.pPage--; render(); });
  document.getElementById('next').onclick = () => withFocusId('next', () => { st.pPage++; render(); });
  grid.onclick = e => {
    const b = e.target.closest('button[data-i]'); if (!b) return;
    st.person = +b.dataset.i; render();
  };
}

function renderPerson(i){
  const p = D.people[i];
  const pic = parseImgPath(p[2], M, 'profile');
  const creds = byPerson[i];
  // co-stars: people sharing a title
  const shared = new Map();
  for (const ci of creds){
    const ti = D.credits[ci][0];
    for (const cj of byTitle[ti]){
      const pj = D.credits[cj][1];
      if (pj===i) continue;
      shared.set(pj, (shared.get(pj)||0)+1);
    }
  }
  const topShared = [...shared.entries()].sort((a,b)=>b[1]-a[1]).slice(0,24);
  setHtml(main, `
  <p><button type="button" id="back">← People</button></p>
  <div class="detail two">
    <div class="hero">${personMedia(p, 'hero', 0)}</div>
    <div>
      <h2 style="font-family:var(--type-display);margin:0 0 6px;font-size:1.5rem">${esc(p[1])}</h2>
      <div class="links"><a href="https://www.wikidata.org/wiki/Q${p[0]}" target="_blank" rel="noopener">Wikidata</a> ${pic.creditUrl?`<a href="${esc(pic.creditUrl)}" target="_blank" rel="noopener">Photo credit</a>`:''} <button type="button" id="ingraph">Show in Graph</button></div>
      <div class="panel" style="margin-top:12px"><h2>In this atlas (${creds.length})</h2><div class="list" id="titles"></div></div>
      <div class="panel" style="margin-top:12px"><h2>Frequent co-stars</h2><div class="list" id="shared"></div></div>
    </div>
  </div>`);
  document.getElementById('back').onclick = () => goBack(() => { st.person=null; });
  document.getElementById('ingraph').onclick = () => { st.v='graph'; render(); };
  const tl = document.getElementById('titles');
  for (const ci of creds){
    const [ti,,ri] = D.credits[ci];
    const t = D.titles[ti];
    const row = document.createElement('div');
    row.className='row';
    setHtml(row, `${posterMedia(t, 'row', 1)}
      <div><button type="button" class="linkish" data-t="${ti}">${esc(t[2])}</button>
      <div class="muted">${esc(D.roles[ri]||'Cast')}</div></div>
      <button type="button" data-t="${ti}">Open</button>`);
    tl.appendChild(row);
  }
  tl.onclick = e => {
    const b = e.target.closest('[data-t]'); if (!b) return;
    openTitle(+b.dataset.t);
  };
  const sl = document.getElementById('shared');
  if (!topShared.length) setHtml(sl, `<p class="hint">No co-stars in corpus yet.</p>`);
  for (const [pi, n] of topShared){
    const sp = D.people[pi];
    const row = document.createElement('div');
    row.className='row';
    setHtml(row, `${personMedia(sp, 'row', 1)}
      <div><button type="button" class="linkish" data-p="${pi}">${esc(sp[1])}</button>
      <div class="muted">${n} shared title${n>1?'s':''}</div></div>
      <button type="button" data-p="${pi}">Open</button>`);
    sl.appendChild(row);
  }
  sl.onclick = e => {
    const b = e.target.closest('[data-p]'); if (!b) return;
    st.person = +b.dataset.p; render();
  };
}

const defaultGraphFocus = () => L.defaultGraphFocus(idx);
const bfsDegrees = (focus, maxDepth) => L.bfsDegrees(D, idx, focus, maxDepth, LOCAL_GRAPH_CAP, st.gHubsOnly);

let _graphOptsCache = null;
function getGraphOptsCache(){
  if (_graphOptsCache) return _graphOptsCache;
  const hubSet = new Set();
  const candidates = [];
  for (let i=0;i<M.people;i++) if (byPerson[i].length>=2){ candidates.push(i); hubSet.add(i); }
  candidates.sort((a,b)=> (byPerson[b].length - byPerson[a].length) || collator.compare(D.people[a][1], D.people[b][1]));
  const html = candidates.map(i => `<option value="${i}">${esc(D.people[i][1])} · ${byPerson[i].length} titles</option>`).join('');
  _graphOptsCache = { hubSet, html };
  return _graphOptsCache;
}

function renderGraph(){
  const focus = st.person ?? defaultGraphFocus();
  const depthOpts = [1,2,3,4,5,6].map(d =>
    `<option value="${d}" ${st.gDepth===d?'selected':''}>${d}°</option>`).join('');
  setHtml(main, `
  <p class="hint">Local graph for one focus — not the whole corpus. Actors link when they share an atlas title (degrees of separation up to 6°). Distance from centre follows atlas work count in this 250/250 corpus — more titles closer in. Named list matches the drawing.</p>
  <div class="toolbar">
    <label class="field"><span>Focus person</span><select id="focus"></select></label>
    <label class="field" style="flex:0 0 150px"><span>Mode</span>
      <select id="g-mode">
        <option value="degrees" ${st.gMode==='degrees'?'selected':''}>Actor degrees</option>
        <option value="titles" ${st.gMode==='titles'?'selected':''}>Titles (1-hop)</option>
      </select>
    </label>
    <label class="field" style="flex:0 0 120px"><span>Depth</span>
      <select id="g-depth" ${st.gMode!=='degrees'?'disabled':''}>${depthOpts}</select>
    </label>
    <label class="field" style="flex:0 0 140px"><span>Actors</span>
      <select id="g-hubs">
        <option value="0" ${!st.gHubsOnly?'selected':''}>All</option>
        <option value="1" ${st.gHubsOnly?'selected':''}>Hubs only</option>
      </select>
    </label>
  </div>
  <svg class="conn-svg" id="svg" viewBox="0 0 640 720" role="group" aria-label="Local graph; each node is a button"></svg>
  <div class="panel" style="margin-top:12px"><h2>Named neighborhood</h2><div class="list" id="gnames"></div></div>`);
  const sel = document.getElementById('focus');
  const { hubSet, html: hubsHtml } = getGraphOptsCache();
  setHtml(sel, (hubSet.has(focus) || !D.people[focus])
    ? hubsHtml
    : hubsHtml + `<option value="${focus}">${esc(D.people[focus][1])}</option>`);
  sel.value = String(focus);
  sel.onchange = () => { const v = +sel.value; withFocusId('focus', () => { st.person=v; syncHash(); renderGraph(); }); };
  document.getElementById('g-mode').onchange = e => { const v = e.target.value; withFocusId('g-mode', () => { st.gMode=v; renderGraph(); }); };
  document.getElementById('g-depth').onchange = e => { const v = +e.target.value; withFocusId('g-depth', () => { st.gDepth=v; renderGraph(); }); };
  document.getElementById('g-hubs').onchange = e => { const v = e.target.value==='1'; withFocusId('g-hubs', () => { st.gHubsOnly=v; renderGraph(); }); };
  drawGraph(+sel.value || focus || 0);
}

function drawGraph(pi){
  const svg = document.getElementById('svg');
  const list = document.getElementById('gnames');
  const compact = !(window.matchMedia && matchMedia('(min-width:860px)').matches);
  const VW = compact ? 640 : 1000, VH = compact ? 720 : 680;
  const cx = VW/2, cy = VH/2;
  const FS = compact ? 17 : 13, FS_FOCUS = compact ? 21 : 16, LABELS = compact ? 10 : 22;
  const RMAX = Math.min(VW, VH)/2 - (compact ? 64 : 68);
  svg.setAttribute('viewBox', `0 0 ${VW} ${VH}`);
  svg.style.aspectRatio = `${VW} / ${VH}`;
  const name = D.people[pi] ? D.people[pi][1] : 'Focus';
  const lbl = (x, y, txt, size, fill) => {
    const right = x >= cx;
    const pad = compact ? 130 : 140;
    let anchor = (x === cx) ? 'middle' : (right ? 'start' : 'end');
    let dx = (x === cx) ? 0 : (right ? 1 : -1) * (size * 0.9);
    if (x < pad){ anchor = 'start'; dx = size * 0.9; }
    else if (x > VW - pad){ anchor = 'end'; dx = -size * 0.9; }
    const lx = Math.max(8, Math.min(VW - 8, x + dx));
    const ly = Math.max(size + 6, Math.min(VH - 8, y + size * 0.35));
    return `<text x="${lx.toFixed(1)}" y="${ly.toFixed(1)}" text-anchor="${anchor}" fill="${fill}" font-size="${size}">${esc(txt)}</text>`;
  };
  let html = [0.34,0.67,1].map(f => `<circle class="ring" cx="${cx}" cy="${cy}" r="${(RMAX*f).toFixed(1)}"></circle>`).join('');
  const focusLabel = `<text x="${cx}" y="${cy+(compact?34:30)}" text-anchor="middle" fill="var(--map-ink)" font-size="${FS_FOCUS}" font-weight="700">${esc(name)}</text>`;
  const focusDot = `<circle class="focus-dot" cx="${cx}" cy="${cy}" r="${compact?16:13}"></circle>`;

  if (st.gMode === 'titles'){
    const ring = RMAX * 0.82;
    const titles = [];
    const seen = new Set();
    for (const ci of byPerson[pi]){
      const ti = D.credits[ci][0];
      if (seen.has(ti)) continue;
      seen.add(ti);
      titles.push([ti, byTitle[ti].length]);
    }
    titles.sort((a,b)=>b[1]-a[1]);
    const total = titles.length;
    const nodes = titles.slice(0, LOCAL_GRAPH_CAP);
    nodes.forEach(([ti, castN], i) => {
      const a = nodes.length ? (i/nodes.length)*Math.PI*2 - Math.PI/2 : 0;
      const x = cx + Math.cos(a)*ring;
      const y = cy + Math.sin(a)*ring;
      const rr = (compact?8:6) + Math.min(6, Math.floor(castN/8));
      const t = D.titles[ti];
      html += `<line class="edge" x1="${cx}" y1="${cy}" x2="${x.toFixed(1)}" y2="${y.toFixed(1)}" stroke-width="2"></line>
        <circle class="node" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${rr}"><title>${esc(String(t[2]))}</title></circle>
        <circle class="hit" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${rr+12}" data-t="${ti}" role="button" tabindex="0" aria-label="${esc(String(t[2]))}"></circle>`;
      if (i < LABELS) html += lbl(x, y, String(t[2]).slice(0,compact?16:24), FS, 'var(--map-ink)');
    });
    html += focusDot + focusLabel;
    setSvg(svg, html);
    svg.onclick = e => {
      const c = e.target.closest('[data-t]'); if (!c) return;
      openTitle(+c.dataset.t);
    };
    svg.onkeydown = e => { if (e.key==='Enter' || e.key===' '){ const c = e.target.closest('[data-t]'); if (c){ e.preventDefault(); openTitle(+c.dataset.t); focusByIdAfter('back'); } } };
    if (list){
      if (!nodes.length) setHtml(list, `<p class="hint">No titles for this person in the corpus.</p>`);
      else {
        setHtml(list, total>nodes.length
          ? `<p class="hint">Showing top ${LOCAL_GRAPH_CAP} of ${total} titles by cast size.</p>` : '');
        for (const [ti, castN] of nodes){
          const t = D.titles[ti];
          const row = document.createElement('div');
          row.className = 'row';
          setHtml(row, `${posterMedia(t, 'row', 1)}
            <div><button type="button" class="linkish" data-t="${ti}">${esc(t[2])}</button>
            <div class="muted">${KIND[t[0]]} · ${castN} cast</div></div>
            <button type="button" data-t="${ti}">Open</button>`);
          list.appendChild(row);
        }
        list.onclick = e => {
          const b = e.target.closest('[data-t]'); if (!b) return;
          openTitle(+b.dataset.t);
        };
        bindSoftFailImgs(list);
      }
    }
    return;
  }

  const maxD = Math.max(1, Math.min(6, st.gDepth||6));
  const {nodes, parent, total} = bfsDegrees(pi, maxD);
  const pos = new Map([[pi, {x:cx, y:cy}]]);
  // Radial layout by atlas work count (titles in this corpus): more work → closer to centre.
  const works = nodes.map(n => byPerson[n.id].length);
  const wMin = works.length ? Math.min(...works) : 1;
  const wMax = works.length ? Math.max(...works) : 1;
  const R_IN = RMAX * 0.16, R_OUT = RMAX;
  const byWork = [...nodes].sort((a,b)=>{
    const dw = byPerson[b.id].length - byPerson[a.id].length;
    if (dw) return dw;
    return D.people[a.id][1].localeCompare(D.people[b.id][1], undefined, {sensitivity:'base'});
  });
  // Angle: first-degree actors spread evenly; deeper actors sit in their parent's wedge (fewer crossings).
  const ang = new Map([[pi, 0]]);
  const kids = new Map();
  for (const n of nodes){
    const p = parent.has(n.id) && (n.dist > 1) ? parent.get(n.id) : pi;
    if (!kids.has(p)) kids.set(p, []);
    kids.get(p).push(n.id);
  }
  const place = (id, lo, hi) => {
    const ks = kids.get(id) || [];
    ks.forEach((k, i) => {
      const w = (hi - lo) / ks.length;
      const a0 = lo + i*w;
      ang.set(k, a0 + w/2);
      place(k, a0, a0 + w);
    });
  };
  place(pi, -Math.PI/2, Math.PI*1.5);
  const nodeWork = new Map(nodes.map(n => [n.id, byPerson[n.id].length]));
  for (const n of nodes){
    const w = nodeWork.get(n.id);
    const t = wMax===wMin ? 0.5 : (wMax-w)/(wMax-wMin);
    const R = R_IN + t * (R_OUT - R_IN);
    const a = ang.get(n.id) ?? 0;
    pos.set(n.id, {x: cx + Math.cos(a)*R, y: cy + Math.sin(a)*R, work:w});
  }
  for (const n of nodes){
    const p = parent.get(n.id);
    const a = pos.get(n.id), b = pos.get(p) || pos.get(pi);
    if (!a || !b) continue;
    html += `<line class="edge" x1="${b.x.toFixed(1)}" y1="${b.y.toFixed(1)}" x2="${a.x.toFixed(1)}" y2="${a.y.toFixed(1)}" stroke-width="${Math.min(3,1+Math.min(3,n.shared))}"></line>`;
  }
  const labelled = new Set(byWork.slice(0, LABELS).map(n => n.id));
  for (const n of nodes){
    const a = pos.get(n.id);
    const w = a.work || byPerson[n.id].length;
    const rr = (compact?7:5) + Math.min(7, Math.floor(w/2));
    html += `<circle class="node" cx="${a.x.toFixed(1)}" cy="${a.y.toFixed(1)}" r="${rr}"><title>${esc(D.people[n.id][1])} · ${w} titles · ${n.dist}°</title></circle>
      <circle class="hit" cx="${a.x.toFixed(1)}" cy="${a.y.toFixed(1)}" r="${rr+12}" data-p="${n.id}" role="button" tabindex="0" aria-label="${esc(D.people[n.id][1])}"></circle>`;
    if (labelled.has(n.id)) html += lbl(a.x, a.y, D.people[n.id][1].slice(0, compact?16:22), FS, 'var(--map-ink)');
  }
  html += focusDot + focusLabel;
  setSvg(svg, html);
  svg.onclick = e => {
    const c = e.target.closest('[data-p]'); if (!c) return;
    st.person=+c.dataset.p; syncHash(); renderGraph(); focusGraphSelect();
  };
  svg.onkeydown = e => { if (e.key==='Enter' || e.key===' '){ const c = e.target.closest('[data-p]'); if (c){ e.preventDefault(); st.person=+c.dataset.p; syncHash(); renderGraph(); focusGraphSelect(); } } };
  if (list){
    if (!nodes.length) setHtml(list, `<p class="hint">${st.gHubsOnly?'No hub actors within this depth.':'No actors within this depth.'}</p>`);
    else {
      setHtml(list, total>nodes.length
        ? `<p class="hint">Showing ${nodes.length} of ${total} within ${maxD}° (cap ${LOCAL_GRAPH_CAP}). Closer to centre = more atlas titles.</p>`
        : `<p class="hint">Closer to centre = more atlas titles in this corpus.</p>`);
      for (const n of byWork){
        const sp = D.people[n.id];
        const w = byPerson[n.id].length;
        const row = document.createElement('div');
        row.className = 'row';
        setHtml(row, `${personMedia(sp, 'row', 1)}
          <div><button type="button" class="linkish" data-p="${n.id}">${esc(sp[1])}</button>
          <div class="muted">${w} atlas title${w!==1?'s':''} · ${n.dist}°${w>=2?' · hub':''}</div></div>
          <button type="button" data-p="${n.id}">Open</button>`);
        list.appendChild(row);
      }
      list.onclick = e => {
        const b = e.target.closest('[data-p]'); if (!b) return;
        st.v='people'; st.person=+b.dataset.p; render();
      };
      bindSoftFailImgs(list);
    }
  }
}

function renderData(){
  setHtml(main, `
  <div class="panel">
    <h2>About this data</h2>
    <p class="hint">${esc(String(M.movies))} movies, ${esc(String(M.shows))} shows, ${esc(String(M.people))} people and ${esc(String(M.credits))} cast links, built ${esc(String(M.built))}. This is a read-only snapshot that runs entirely in your browser.</p>
    <p class="hint">Season and episode data is unpacked only after you open a TV title. It is not included in the download unless it has already loaded in this tab.</p>
    <p class="hint">Wikimedia Commons and TVmaze receive image requests when online. Loading an episode guide sends this title's IMDb id to TVmaze, or sends the entered show title when you search manually. TVmaze episode details are not included in the offline catalog or JSON download. With TMDB enabled, a visible title card without usable local poster art, including a local image marked as a logo, or an opened title sends its IMDb id to the configured CastCrumbs Worker. TMDB profile and poster images then load from TMDB's image host. Offline, or if an image fails, a fallback tile stands in. TMDB runtime records are not included in the JSON download.</p>
    <div class="dialog-actions" style="display:flex;gap:8px;flex-wrap:wrap;margin-top:8px">
      <button type="button" class="primary" id="dl">Download loaded data JSON</button>
    </div>
  </div>`);
  document.getElementById('dl').onclick = () => {
    const blob = new Blob([JSON.stringify(L.addExportMetadata(D))], {type:'application/json'});
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'castcrumbs-packed.json';
    a.click();
    URL.revokeObjectURL(a.href);
  };
}

let _titleOptsHtml = null;
function getTitleOptsHtml(){
  if (_titleOptsHtml !== null) return _titleOptsHtml;
  const order = [];
  for (let i=0;i<D.titles.length;i++) order.push(i);
  order.sort((a,b)=>{
    const ra=D.titles[a][6]||9999, rb=D.titles[b][6]||9999;
    if (ra!==rb) return ra-rb;
    return collator.compare(D.titles[a][2], D.titles[b][2]);
  });
  const opts = [`<option value="">Select a title…</option>`];
  for (const i of order){
    const t = D.titles[i];
    const label = `${t[6]?`#${t[6]} `:''}${t[2]} (${t[3]||'?'})`;
    opts.push(`<option value="${i}">${esc(label)}</option>`);
  }
  _titleOptsHtml = opts.join('');
  return _titleOptsHtml;
}

function renderOverlap(){
  const optsHtml = getTitleOptsHtml();
  setHtml(main, stats() + `
  <div class="panel">
    <h2>Actors in common</h2>
    <p class="hint">Pick two titles to see shared cast — mid-watch “I know that face from…” across top works.</p>
    <div class="toolbar">
      <label class="field"><span>Title A</span><select id="oa">${optsHtml}</select></label>
      <label class="field"><span>Title B</span><select id="ob">${optsHtml}</select></label>
    </div>
    <div id="ores" class="list" style="margin-top:12px"></div>
  </div>`);
  const oaEl = document.getElementById('oa'), obEl = document.getElementById('ob');
  oaEl.value = st.oA == null ? '' : String(st.oA);
  obEl.value = st.oB == null ? '' : String(st.oB);
  const paint = () => {
    const a = st.oA, b = st.oB;
    const box = document.getElementById('ores');
    if (a==null || b==null || a==='' || b==='' || +a===+b){
      setHtml(box, `<p class="hint">Choose two different titles.</p>`);
      return;
    }
    const sa = new Set(byTitle[+a].map(ci => D.credits[ci][1]));
    const shared = byTitle[+b].map(ci => D.credits[ci][1]).filter(pi => sa.has(pi));
    const uniq = [...new Set(shared)];
    uniq.sort((x,y)=> D.people[x][1].localeCompare(D.people[y][1], undefined, {sensitivity:'base'}));
    if (!uniq.length){ setHtml(box, `<p class="empty">No shared cast in this corpus.</p>`); return; }
    setHtml(box, `<p class="hint">${uniq.length} shared</p>`);
    for (const pi of uniq){
      const p = D.people[pi];
      const row = document.createElement('div');
      row.className = 'row';
      setHtml(row, `${personMedia(p, 'row', 1)}
        <div><button type="button" class="linkish" data-p="${pi}">${esc(p[1])}</button>
        <div class="muted">${byPerson[pi].length} titles in atlas</div></div>
        <button type="button" data-p="${pi}">Open</button>`);
      box.appendChild(row);
    }
    box.onclick = e => {
      const btn = e.target.closest('[data-p]'); if (!btn) return;
      st.v='people'; st.person=+btn.dataset.p; render();
    };
    bindSoftFailImgs(box);
  };
  document.getElementById('oa').onchange = e => { st.oA = e.target.value===''?null:+e.target.value; syncHash(); paint(); };
  document.getElementById('ob').onchange = e => { st.oB = e.target.value===''?null:+e.target.value; syncHash(); paint(); };
  paint();
}

/* Deep links: #/watch, #/title/<i>, #/people, #/person/<i>, #/graph[/<i>], #/overlap[/<a>[/<b>]], #/data.
   Numbers index the packed corpus, so a link stays valid for this build of the data. */
const routeFromState = () => L.routeOf(st);
function stateFromRoute(h){
  const r = L.parseRoute(h, D.titles.length, D.people.length);
  st.q=''; st.title=r.title; st.person=r.person; st.v=r.v;
  if (r.v==='overlap'){ st.oA=r.oA; st.oB=r.oB; }
}
/* History position: Back returns with history.back() when the previous entry is the list, so entries do not pile up. */
const trail = [];
let pos = history.state && Number.isInteger(history.state.i) ? history.state.i : 0;
function syncHash(){
  const h = routeFromState();
  if (location.hash !== h){ pos += 1; trail.length = pos; trail[pos] = h; history.pushState({i:pos}, '', h); }
}
function goBack(apply){
  apply();
  const h = routeFromState();
  if (pos > 0 && trail[pos-1] === h) history.back(); else render();
}
window.addEventListener('popstate', () => { pos = history.state && Number.isInteger(history.state.i) ? history.state.i : 0; stateFromRoute(location.hash); canon(); render(true); window.scrollTo(0,0); });

function canon(){ const h = routeFromState(); trail[pos] = h; if (location.hash !== h || !history.state || history.state.i !== pos) history.replaceState({i:pos}, '', h); }
function setTab(){
  document.querySelectorAll('nav button').forEach(b => {
    b.setAttribute('aria-current', b.dataset.v===st.v ? 'page' : 'false');
  });
}
function render(fromRoute){
  if (!fromRoute) syncHash();
  setTab();
  if (st.v==='people') renderPeople();
  else if (st.v==='watch') renderTitles();
  else if (st.v==='overlap') renderOverlap();
  else if (st.v==='graph') renderGraph();
  else renderData();
  bindSoftFailImgs(main);
}
document.querySelector('nav').onclick = e => {
  const b = e.target.closest('button[data-v]'); if (!b) return;
  st.v = b.dataset.v;
  st.q = '';
  if (st.v!=='watch') st.title=null;
  if (st.v!=='people' && st.v!=='graph') st.person=null;
  render();
};
if (location.hash) stateFromRoute(location.hash);
render(true);
canon();
})();
})();
