const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const cssPath = path.resolve(__dirname, '../../src/app.css');
const css = fs.readFileSync(cssPath, 'utf8');
const { needsTmdbPoster } = require('../../src/app.js');

test('profile portraits use a face-friendly crop while posters keep their own framing', () => {
  assert.match(css, /\.row img\[data-kind="profile"\],\.hero img\[data-kind="profile"\]\{object-position:center 8%\}/);
  assert.match(css, /\.card img,\.hero img,\.row img\{object-fit:cover;object-position:center 20%\}/);
});

test('TMDB image URLs are restricted by the app CSP to image.tmdb.org', () => {
  const builderPath = path.resolve(__dirname, '../../scripts/build_page.py');
  const builder = fs.readFileSync(builderPath, 'utf8');
  assert.match(builder, /https:\/\/image\.tmdb\.org/);
  assert.match(builder, /connect = .*proxy_origin/);
});

test('TMDB poster fallback treats an explicit logo as missing poster art', () => {
  assert.equal(needsTmdbPoster({ url: '/commons/show-logo.png', isLogo: true }), true);
  assert.equal(needsTmdbPoster({ url: '/commons/real-poster.jpg', isLogo: false }), false);
  assert.equal(needsTmdbPoster({ url: null, isLogo: false }), true);
});
