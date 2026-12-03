# Health-log style apps (proposed)

**Status:** proposed product rules, not a gated row until a script exists on `main`.

Any future health-log or symptom-tracker style app in this hub must:

1. Stay **local-only**: data in the browser or user export; no sync service or background upload.
2. Use **fictional demo** fixtures only in the shipped demo path; no real patient scenarios in defaults.
3. Ship **no sync** affordance (no account link, pairing code, or shared room).
4. Show a plain **not medical advice** notice in chrome or first-run copy; no diagnosis or dosing language.

When a gate script lands, add one G-05 row in the same pull request.