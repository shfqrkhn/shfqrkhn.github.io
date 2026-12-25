# DrizzleDiva Weather (`specs/drizzlediva-weather.md`)

## Job

Tell someone what to wear today, how far the forecast can be trusted, and whether today is unusual for the date.

## Non-goals

Radar maps, push notifications, hourly detail past 24 hours, a safety service, and working without a connection.

## Group and budget

Apps, topic `home`. Built page under 250 KB, no runtime libraries. First open of a place, with one search and one day detail: at most 13 requests (at most one of each kind: five past years are five of them; air quality is one or two).

## Acceptance criteria

- **AC-1:** The clothing sentence is the headline and is visible without scrolling at 360 x 640. It covers now to 22:00, or tonight and tomorrow from 18:00, by the place's own clock.
- **AC-2:** Today's feels-like high is compared with the last five years using one model on both sides.
- **AC-3:** Each of the next 7 days shows a high, a low, a word for how far the forecasts agree, and the share of forecasts with rain or snow. Opening a day lists each model that has data.
- **AC-4:** Every result shows its age. At 3 hours old, advice is replaced by "Needs a connection". A tab opened while hidden says it is loading or keeps the last result until shown, then fetches when visible.
- **AC-5:** Official warnings for Canada, the US, Germany and Norway show the unchanged text, the agency, the required credit and an official link. A failed or uncovered check is never shown as "no warnings", and a warning not yet in force says when it starts.
- **AC-6:** If one service fails, the rest of the page still works and that part says why, with Retry.
- **AC-7:** Location is asked for only on a tap. Coordinates are rounded to 2 decimals before they are sent. The app puts no place in the address; a linked airport that arrives there is removed once read.
- **AC-8:** The page's policy allows only the ten named weather hosts and this site. Service text is inserted as text, never as markup.
- **AC-9:** Lines below the advice appear only when they matter: rain or snow starting within 3 hours, a change in clothing within 3 hours, and frost on a cold night after a mild day.
- **AC-10:** Air quality shows Environment Canada's nearest station in Canada, otherwise a named model estimate. No answer means no line.
- **AC-11:** An opened day says what yesterday's forecast said for it. A past date from 1940 shows as a weather-archive estimate. "Copy today" carries no place name. The forecast log downloads as CSV.
- **AC-12:** A link may name an airport (see below). The app opens it in one "linked airport" place, replaced by the next link. Every part of the address is checked; anything odd is ignored, and with 8 places saved the app says so.
- **AC-13:** Place search asks for up to 20 matches, so a shared name can reach a later one. A province, state or country after the name is sent after a comma, which is how the place service narrows the list, and only those matches are shown. Saved places stay capped at 8.
- **AC-14:** Two search hits with the same name, region and country are labelled apart, using a district when that differs. Hope Peak twice in British Columbia shows Columbia-Shuswap and Kitimat-Stikine.
- **AC-15:** A postal search that finds nothing says to try the city or town. A US ZIP that the place service knows still returns places. A three-letter airport code is not treated as a postal code.
- **AC-16:** A three-letter search lists airports first. Picking the first airport keeps the typed code and shows the PlanePeeper link. Picking another airport, a dam or a city does not.

## Storage and offline

One key, `omn.apps.drizzlediva-weather.v1`, schema 1: up to 8 places, units, warmth, the last results and a forecast log (one row a day per place, at most 366, kept until the place is removed, or for My location until the phone moves about 20 km). A copy holds places, settings and the forecast log, not the last results. Every save re-reads the stored data first, so two tabs do not lose each other's places. Live data needs a network by design.

## Accessibility

Native buttons, dialogs and disclosure rows; 44 px controls; 320 px reflow; the chart has a text equivalent; agreement is a word, never colour alone. axe runs in both looks.

## Demo dataset and feature tour

Invented place and weather in the shared demo's own storage, no requests, and a five-step tour that reaches every card.

## Links other apps can use

`#today`, `#week` and `#years` open that part for the active place.

`#at=<lat>,<lon>&name=<airport name>&cc=<ISO country>&iata=<code>` opens an airport. `at` and `name` are required; without `cc`, official warnings are tried for Canada and the US only. It is for public airport coordinates, never a home position. Ignored in the demo. With `iata`, the app links to `https://shfqrkhn.github.io/planepeeper/?city=<code>`.

## Tests

`converge/tests/DrizzleDiva/test_drizzlediva.py` (calculations, services, size) and `smoke_drizzlediva.py` (browser journeys with invented service answers). Calculations for the lines, air quality, past date and log: `sources/drizzlediva/tests/more.test.js`.
