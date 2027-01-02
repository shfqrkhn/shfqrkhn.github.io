const TMDB_API = 'https://api.themoviedb.org/3';
const IMDB_ID = /^tt\d{5,12}$/;
const FILE_PATH = /^\/[A-Za-z0-9_./-]+\.(?:jpe?g|png|webp)$/i;

const json = (status, value, headers = {}) => new Response(JSON.stringify(value), {
  status,
  headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', ...headers },
});

const imagePath = value => typeof value === 'string' && FILE_PATH.test(value)
  && !value.split('/').some(part => part === '.' || part === '..') ? value : null;
const positiveId = value => Number.isSafeInteger(value) && value > 0;
const castRows = rows => (Array.isArray(rows) ? rows : []).map((row, index) => ({
  id: positiveId(row?.id) ? row.id : null,
  name: String(row?.name || '').slice(0, 180),
  character: String(row?.character || (Array.isArray(row?.roles) ? row.roles.map(r => r?.character).filter(Boolean).join(', ') : '') || '').slice(0, 300),
  profile_path: imagePath(row?.profile_path),
  order: Number.isSafeInteger(row?.order) && row.order >= 0 ? row.order : index,
})).filter(row => row.name);

const imageRows = rows => (Array.isArray(rows) ? rows : []).filter(row => imagePath(row?.file_path)).map(row => ({
    file_path: imagePath(row.file_path),
    width: Number.isSafeInteger(row.width) ? row.width : 0,
    height: Number.isSafeInteger(row.height) ? row.height : 0,
    vote_count: Number.isSafeInteger(row.vote_count) ? row.vote_count : 0,
    vote_average: Number.isFinite(row.vote_average) ? row.vote_average : 0,
    iso_639_1: typeof row.iso_639_1 === 'string' ? row.iso_639_1 : null,
  }));

function corsHeaders(request, env) {
  const origin = request.headers.get('origin');
  if (!origin || origin !== env.CASTCRUMBS_ALLOWED_ORIGIN) return null;
  return {
    'access-control-allow-origin': origin,
    'access-control-allow-methods': 'GET, OPTIONS',
    'access-control-allow-headers': 'content-type',
    'access-control-max-age': '600',
    'vary': 'Origin',
  };
}

function route(url) {
  if (url.search || url.hash) return null;
  let match = /^\/v1\/title\/(movie|tv)\/(tt\d{5,12})$/.exec(url.pathname);
  if (match) return { kind: 'title', media: match[1], imdb: match[2] };
  match = /^\/v1\/art\/(movie|tv)\/(tt\d{5,12})$/.exec(url.pathname);
  if (match) return { kind: 'art', media: match[1], imdb: match[2] };
  match = /^\/v1\/tv\/(\d{1,10})\/season\/(\d{1,3})$/.exec(url.pathname);
  if (match) return { kind: 'season', tv: Number(match[1]), season: Number(match[2]) };
  match = /^\/v1\/tv\/(\d{1,10})\/season\/(\d{1,3})\/episode\/(\d{1,3})$/.exec(url.pathname);
  if (match) return { kind: 'episode', tv: Number(match[1]), season: Number(match[2]), episode: Number(match[3]) };
  return null;
}

async function api(path, token, fetchImpl) {
  const response = await fetchImpl(`${TMDB_API}${path}`, {
    method: 'GET',
    headers: { authorization: `Bearer ${token}`, accept: 'application/json' },
    redirect: 'error',
  });
  if (!response.ok) {
    const error = new Error('TMDB request failed');
    error.status = response.status === 404 ? 404 : response.status === 429 ? 429 : 502;
    throw error;
  }
  return response.json();
}

async function titleData(spec, token, fetchImpl) {
  const found = await api(`/find/${spec.imdb}?external_source=imdb_id`, token, fetchImpl);
  const results = spec.media === 'tv' ? found.tv_results : found.movie_results;
  const selected = Array.isArray(results) ? results[0] : null;
  if (!selected || !positiveId(selected.id)) return { status: 404, body: { error: 'No matching TMDB title was found.' } };
  const id = selected.id;
  const detailsPath = spec.media === 'tv' ? `/tv/${id}` : `/movie/${id}`;
  const creditsPath = spec.media === 'tv' ? `/tv/${id}/aggregate_credits` : `/movie/${id}/credits`;
  const [details, credits, images] = await Promise.all([
    api(`${detailsPath}?language=en-US`, token, fetchImpl),
    api(`${creditsPath}?language=en-US`, token, fetchImpl),
    api(`${detailsPath}/images?include_image_language=en,null`, token, fetchImpl),
  ]);
  const posters = imageRows(images.posters).sort((a, b) => b.vote_count - a.vote_count || b.vote_average - a.vote_average);
  return { status: 200, body: {
    media_type: spec.media,
    id,
    name: String(details.name || details.title || selected.name || selected.title || '').slice(0, 240),
    poster_path: imagePath(details.poster_path) || imagePath(selected.poster_path),
    backdrop_path: imagePath(details.backdrop_path) || imagePath(selected.backdrop_path),
    posters,
    seasons: spec.media === 'tv' && Array.isArray(details.seasons) ? details.seasons
      .filter(s => Number.isSafeInteger(s.season_number) && s.season_number >= 0)
      .map(s => ({
        season_number: s.season_number,
        name: String(s.name || `Season ${s.season_number}`).slice(0, 160),
        episode_count: Number.isSafeInteger(s.episode_count) ? s.episode_count : 0,
        poster_path: imagePath(s.poster_path),
      })) : [],
    cast: castRows(credits.cast),
  } };
}

async function artworkData(spec, token, fetchImpl) {
  const found = await api(`/find/${spec.imdb}?external_source=imdb_id`, token, fetchImpl);
  const results = spec.media === 'tv' ? found.tv_results : found.movie_results;
  const selected = Array.isArray(results) ? results[0] : null;
  if (!selected || !positiveId(selected.id)) return { status: 404, body: { error: 'No matching TMDB title was found.' } };
  return { status: 200, body: {
    media_type: spec.media,
    id: selected.id,
    poster_path: imagePath(selected.poster_path),
  } };
}

async function seasonData(spec, token, fetchImpl) {
  const base = `/tv/${spec.tv}/season/${spec.season}`;
  const [season, credits] = await Promise.all([
    api(`${base}?language=en-US`, token, fetchImpl),
    api(`${base}/credits?language=en-US`, token, fetchImpl),
  ]);
  const episodes = (Array.isArray(season.episodes) ? season.episodes : []).map(ep => ({
    episode_number: Number.isSafeInteger(ep.episode_number) ? ep.episode_number : null,
    name: String(ep.name || '').slice(0, 240),
    air_date: typeof ep.air_date === 'string' ? ep.air_date.slice(0, 10) : '',
  })).filter(ep => ep.episode_number !== null && ep.episode_number > 0);
  return { status: 200, body: { episodes, cast: castRows(credits.cast) } };
}

async function episodeData(spec, token, fetchImpl) {
  const path = `/tv/${spec.tv}/season/${spec.season}/episode/${spec.episode}/credits?language=en-US`;
  const credits = await api(path, token, fetchImpl);
  return { status: 200, body: { cast: castRows([...(credits.cast || []), ...(credits.guest_stars || [])]) } };
}

export async function handleRequest(request, env = {}, fetchImpl = fetch) {
  const headers = corsHeaders(request, env);
  if (!headers) return json(403, { error: 'Origin not allowed.' });
  if (request.method === 'OPTIONS') {
    if (request.headers.get('access-control-request-method') !== 'GET') return json(405, { error: 'Method not allowed.' });
    return new Response(null, { status: 204, headers });
  }
  if (request.method !== 'GET') return json(405, { error: 'Method not allowed.' }, headers);
  const spec = route(new URL(request.url));
  if (!spec || (spec.tv !== undefined && !positiveId(spec.tv))) return json(404, { error: 'Route not found.' }, headers);
  if (!env.TMDB_API_READ_ACCESS_TOKEN) return json(503, { error: 'TMDB integration is not configured.' }, headers);
  if (!env.CASTCRUMBS_RATE_LIMITER) return json(503, { error: 'Rate limit binding is not configured.' }, headers);
  try {
    const limited = await env.CASTCRUMBS_RATE_LIMITER.limit({ key: request.headers.get('cf-connecting-ip') || 'unknown' });
    if (!limited.success) return json(429, { error: 'Too many requests. Try again shortly.' }, headers);
    const result = spec.kind === 'title' ? await titleData(spec, env.TMDB_API_READ_ACCESS_TOKEN, fetchImpl)
      : spec.kind === 'art' ? await artworkData(spec, env.TMDB_API_READ_ACCESS_TOKEN, fetchImpl)
        : spec.kind === 'season' ? await seasonData(spec, env.TMDB_API_READ_ACCESS_TOKEN, fetchImpl)
          : await episodeData(spec, env.TMDB_API_READ_ACCESS_TOKEN, fetchImpl);
    return json(result.status, result.body, headers);
  } catch (error) {
    const status = error?.status === 404 ? 404 : error?.status === 429 ? 429 : 502;
    return json(status, { error: status === 404 ? 'TMDB record not found.' : status === 429 ? 'TMDB rate limit reached.' : 'TMDB is unavailable.' }, headers);
  }
}

export default { fetch: handleRequest };
