# CastCrumbs data and image notice

The repository's top-level MIT license covers the software code. The packed CastCrumbs corpus is mixed-source data and is not covered by one blanket MIT license.

- Base title and cast facts come from Wikidata, whose structured data is CC0.
- Selected TVmaze show and cast data in this snapshot comes from the public TVmaze API. TVmaze states that its API data is licensed CC BY-SA 4.0. The collector selects, matches, and merges those records with Wikidata before packing them into the snapshot. Reuse of the TVmaze-derived portion must follow the license terms, including attribution and ShareAlike. The app credits TVmaze and links the license.
- The season and episode guide also requests TVmaze API data on demand. It sends a title's IMDb id for an exact lookup, or a show title entered by the user for a manual search. The guide displays TVmaze season and episode data with TVmaze attribution; those runtime responses are not written into the snapshot or JSON exports.
- The downloaded JSON includes source and licence links plus a note describing the TVmaze selection and merge.
- Wikimedia Commons image and logo files are linked remotely, not included as image files in this repository. Each file retains its own author and license on Commons. TVmaze image URLs are also linked remotely, with a TVmaze source link on the related title or person page.

The 2027-01-01 packed snapshot contains 58,749 movies, 8,209 shows, 95,456 people, and 506,083 cast links. Of 66,958 titles, 13,857 have an image path; these include Wikimedia images, Wikimedia logos, and TVmaze image URLs. Image paths do not guarantee a poster: some Wikidata `P18` values are other representative artwork. The UI falls back to typographic poster tiles or portrait initials if an image is absent or fails to load.

Sources:

- [TVmaze API documentation and licensing](https://www.tvmaze.com/api)
- [Creative Commons Attribution-ShareAlike 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
- [Wikidata licensing](https://www.wikidata.org/wiki/Wikidata:Licensing)
- [Wikimedia Commons reuse guidance](https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia)
