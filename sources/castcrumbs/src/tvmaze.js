(function (root) {
  'use strict';

  const API = 'https://api.tvmaze.com';
  const REQUEST_OPTIONS = Object.freeze({
    method: 'GET',
    credentials: 'omit',
    cache: 'no-store',
    redirect: 'follow',
    referrerPolicy: 'no-referrer',
  });

  function failForStatus(status) {
    if (status === 404) return new Error('No TVmaze match was found.');
    if (status === 429) return new Error('TVmaze is rate limited right now. Try again later.');
    return new Error('TVmaze episode data is unavailable right now.');
  }

  async function request(path, fetchImpl) {
    const fetcher = fetchImpl || (typeof fetch === 'function' ? fetch.bind(root) : null);
    if (!fetcher) throw new Error('Fetch is unavailable in this browser.');
    const response = await fetcher(`${API}${path}`, REQUEST_OPTIONS);
    if (!response || !response.ok) throw failForStatus(response && response.status);
    try {
      return await response.json();
    } catch (_) {
      throw new Error('TVmaze returned invalid episode data.');
    }
  }

  function normalizeShow(show) {
    const id = Number(show && show.id);
    const name = String(show && show.name || '').trim();
    if (!Number.isSafeInteger(id) || id <= 0 || !name) return null;
    const premiered = typeof show.premiered === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(show.premiered)
      ? show.premiered
      : '';
    const imdb = String(show.externals && show.externals.imdb || '');
    return {
      id,
      name: name.slice(0, 240),
      premiered,
      url: `https://www.tvmaze.com/shows/${id}`,
      ...(imdb ? { imdb } : {}),
    };
  }

  function normalizeEpisodes(episodes) {
    if (!Array.isArray(episodes)) return [];
    return episodes.map(episode => {
      const id = Number(episode && episode.id);
      const season = episode && episode.season;
      const rawNumber = episode && episode.number;
      const number = rawNumber == null ? null : rawNumber;
      const name = String(episode && episode.name || '').trim();
      if (!Number.isSafeInteger(id) || id <= 0 || !Number.isSafeInteger(season) || season < 0) return null;
      if (number !== null && (!Number.isSafeInteger(number) || number < 0)) return null;
      const airdate = typeof (episode && episode.airdate) === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(episode.airdate)
        ? episode.airdate
        : '';
      return { id, season, number, name: (name || 'Untitled episode').slice(0, 240), airdate };
    }).filter(Boolean).sort((a, b) => a.season - b.season
      || (a.number === null ? 1 : 0) - (b.number === null ? 1 : 0)
      || (a.number === null ? 0 : a.number - b.number)
      || a.id - b.id);
  }

  async function episodesFor(show, fetchImpl) {
    const rawEpisodes = await request(`/shows/${show.id}/episodes`, fetchImpl);
    return { show, episodes: normalizeEpisodes(rawEpisodes) };
  }

  async function lookupByImdb(imdb, fetchImpl) {
    const id = String(imdb || '').trim();
    if (!/^tt\d{5,12}$/.test(id)) throw new Error('This title does not have a valid IMDb title id.');
    const rawShow = await request(`/lookup/shows?imdb=${encodeURIComponent(id)}`, fetchImpl);
    const show = normalizeShow(rawShow);
    if (!show || show.imdb !== id) throw new Error('IMDb id did not match the TVmaze result.');
    return episodesFor(show, fetchImpl);
  }

  async function lookupByShowId(showId, name, premiered, fetchImpl) {
    const id = Number(showId);
    if (!Number.isSafeInteger(id) || id <= 0) throw new Error('Choose a valid TVmaze show.');
    const show = normalizeShow({ id, name, premiered });
    if (!show) throw new Error('Choose a valid TVmaze show.');
    return episodesFor(show, fetchImpl);
  }

  async function searchShows(query, fetchImpl) {
    const q = String(query || '').trim().slice(0, 120);
    if (q.length < 2) throw new Error('Enter at least two characters to search TVmaze.');
    const results = await request(`/search/shows?q=${encodeURIComponent(q)}`, fetchImpl);
    if (!Array.isArray(results)) return [];
    const seen = new Set();
    return results.map(item => normalizeShow(item && item.show)).filter(show => {
      if (!show || seen.has(show.id)) return false;
      seen.add(show.id);
      return true;
    }).slice(0, 20);
  }

  const api = Object.freeze({ lookupByImdb, lookupByShowId, searchShows });
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.CCTVmaze = api;
})(typeof window !== 'undefined' ? window : globalThis);
