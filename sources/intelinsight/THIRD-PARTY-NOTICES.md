# IntelInsight Workbench — Third-Party Notices

IntelInsight Workbench (`sources/apps/APPS-TOOL-IntelInsight-v1.2.0.html`) inlines one third-party JavaScript library, exifr, at build time (`default-src 'none'`, zero external CDN requests, zero live map tiles).

## exifr 7.1.3 (lite build)

- Source: npm `exifr@7.1.3`, `dist/lite.umd.js`, vendored unchanged as `sources/vendor/exifr-lite.umd.js`; tarball sha512 checked against the registry integrity (`sha512-g/aje2noHivrRSLbAUtBPWFbxKdKhgj/xr1vATDdUXPOFYJlQ62Ft0oy+72V6XLIpDJfHs6gXLbBLAolqOXYRw==`).
- Licence: MIT. Copyright (c) 2020 Mike Kovařík, Mutiny.cz. Full text in the page's Third-party notices.
- Usage: Tools -> Read photo metadata. Called only with the bytes of a file the user picks; XMP, ICC and IPTC parsing are off.

## Offline World Land Outline (Natural Earth 110m inspired)

- Source: Simplified coarse continent polygons derived from public-domain Natural Earth 110m cultural/physical vectors (https://www.naturalearthdata.com/).
- Licence: Public Domain (CC0 / Natural Earth Terms of Use: free for any use without restriction).
- Usage: Offline equirectangular SVG map backdrop in the Analysis -> Map view. Optional "Open in OpenStreetMap" links are user-clicked top-level navigations (`rel="noopener noreferrer"`), never background fetches.
