# Anti-slop design checklist

Visual companion to the prose anti-slop rules in `site/scripts/check_docs.py` and the Knowledge Distiller style (no gradients, glow, or emoji in course chrome). Use this when auditing or editing the hub, any app, or a Knowledge Distiller theme.

## Visual target (owner, versioned, replaceable)

Owner-approved concept mockups (2026-12) set the north star for every app and the hub: **warm paper-white** or **deep charcoal** surfaces, **ink** text, **one muted teal** accent with **amber** only as a small secondary (room codes, live state), **serif** display headings, **sans** body, **thin Tabler line** icons, generous spacing. No gradients, glassmorphism, purple, emoji, or stock illustration. Labels in the mocks (app names, dates, URLs) are placeholders only.

**Implement through shared tokens, not per-app paint.** Today hand-built pages inherit `site/scripts/ui.css`; the rebuild foundation (`cursor/rebuild-foundation-9808`, PR #12) adds `site/scripts/rebuild/tokens.css` and shell components. Restyle by bumping token generations and kit classes, then letting pages pick **hue and subject** on top. When a better token layout ships, replace the generation in CSS and this doc; do not fork bespoke heroes in each HTML file. Future mockup revisions follow the same rule.

## Sources (read for full rationale)

| Source | Role |
| --- | --- |
| [Nutlope/hallmark](https://github.com/Nutlope/hallmark) `skills/hallmark/SKILL.md` and `scripts/sloplint.mjs` | Floor rules: no purple-to-blue gradients, gradient text, emoji icons, glass nesting, tracked uppercase labels; token discipline |
| [heydamir/unslop](https://github.com/heydamir/unslop) `skills/unslop/SKILL.md` (CC BY 4.0) | Pass order: spacing, colour, icons, copy, type, layout, details, visuals, motion; quiet chrome vs one rich moment |
| [erkamyaman/unslop-anything](https://github.com/erkamyaman/unslop-anything) `skills/unslop-anything/SKILL.md`, [tells.md](https://github.com/erkamyaman/unslop-anything/blob/main/skills/unslop-anything/reference/tells.md), [web.md](https://github.com/erkamyaman/unslop-anything/blob/main/skills/unslop-anything/reference/web.md), `scripts/detect.js` | Cross-surface catalog (web and native): audit **user friction and truthfulness before pixels**; old purple slop and **new calm default** (gray cards, icon tiles, tracked caps); copy and web floor (focus, zoom, reduced motion). Omnevum mirrors a subset of rule ids in `check_design_slop.py`. |
| [hardikpandya/stop-slop](https://github.com/hardikpandya/stop-slop) | Writing tells (cross-check chrome strings only; full rubric is in `check_docs.py`) |
| `sources/method/TECH-AINT-KnowledgeDistiller-v1.6.0.md` section 4 | Course apps: hue/type/radius/density from subject; no gradients, glow, decorative motion, emoji |
| `converge/change-requests/CR-26-2-promptpantry-and-per-app-looks.md` | Omnevum practice: hairlines, 4px grid, one accent, Tabler icons, no blur or pill-template chrome |

## Audit order (from unslop-anything)

Work in this order on every page. A clean gradient check does not excuse broken tasks.

1. **User friction** (manual): controls moved or buried, extra steps, misleading taps, bad thumb reach, clipped actions, states hard to read in dark mode, chrome eating the viewport.
2. **Truthfulness** (manual): empty states that hide errors, fake stats, unverified "trusted by" claims, labels that do not match navigation.
3. **Interaction and states** (manual plus some CSS): pressed states, loading or empty or error paths, keyboard and safe area, `prefers-reduced-motion`.
4. **Looks: old default** (mechanical): purple slop, gradient text, glass, glow, sparkle or emoji icons.
5. **Looks: new default** (manual plus partial mechanical): white card grid, one blue accent, icon-in-tinted-square on every row, status dots without meaning, tracked cap section labels, greeting plus three stat cards above the real task.
6. **Copy** (mechanical on visible chrome; full prose in `check_docs.py` for documents).
7. **Performance** (manual or profiling).

**App vs site:** Omnevum **apps** are daily-use surfaces (quiet chrome, task-first). The hub and group indexes may persuade, but they still use the shared kit, not a landing-page hero inside an app shell.

## Mechanical checks

`site/scripts/check_design_slop.py` runs in the build (with `check_pages.py`). It implements a **subset** of [unslop-anything `detect.js`](https://github.com/erkamyaman/unslop-anything/blob/main/skills/unslop-anything/scripts/detect.js) rule ids below. A hit is a lead: confirm in context before you change. Fix or document waivers in the PR; do not weaken the gate without owner review.

| Rule id (unslop-anything) | Gate |
| --- | --- |
| `slop-gradient` | Purple or indigo multi-hue gradients |
| `gradient-text` | `background-clip: text` heading treatment |
| `glass-everywhere` | `backdrop-filter` (not `none`) |
| `tracked-caps-label` | Uppercase plus wide letter-spacing (CSS) |
| `glow-shadow` | Coloured glow tokens and accent blurs |
| non-Tabler bundles | Foreign icon libraries (PennyPlanner bundle exempt) |
| `transition-all` | `transition: all` or `transition-all` |
| `hover-scale` | Hover scale on cards or panels |
| `decorative-pulse` | `animate-pulse`, `animate-ping`, decorative `@keyframes pulse` |
| `zoom-disabled` | Viewport `user-scalable=no` or `maximum-scale=1` |
| `oops-error` | "Oops", "something went wrong", and similar chrome |
| `buzzword-copy` | Marketing filler in visible UI strings |
| `welcome-back` | "Welcome back" and time-of-day greetings with a name |

Rules that stay **manual** here include `icon-tile`, `nested-cards`, `invented-stat`, `unverified-claim`, `sparkle-icon`, and most of sections 1 to 3 in tells.md.

## Design reset (2026-12, owner)

**Square corners everywhere.** Shared tokens set `--radius:0` and `--r:0` in `site/scripts/ui.css` and `site/scripts/rebuild/tokens.css`. No border-radius on buttons, cards, inputs, selects, dialogs, toasts, tiles, icon buttons, or focus rings. **Exception:** `border-radius:50%` only on chart data marks; mark the line with `radius-allow` or a chart class name. Frame CSS is strict; legacy app sources warn until rebuilt (`check_design_slop.py` and `site/scripts/design_radius_baseline.json`, shrink the list as apps go square).

**Kill these tells:** pill buttons in equal-weight rows; a card wrapping the whole page; intro prose above the tool (help belongs in the tour); native unstyled `<select>`; mixed serif and sans without a scale; pastel header fills; circle-icon toolbars; hub tile hover lift.

**Replace with:** one dominant primary action per screen; secondary actions as text or ghost buttons; tool-first layout in the first viewport; one UI type family plus mono for data; 4px and 8px grid; 1px hairline rules instead of nested boxes; one accent per app theme; square selects or segmented controls; dense and calm chrome.

**Rollout:** frame and hub on PR #49; then YapYard #47, RiffReady #46, SlySolve #53, BlipBridge, then each rebuild branch. Set `OMNEVUM_RADIUS_STRICT=1` when an app PR squares its sources. Before and after main-screen screenshots belong in every design PR; grandma test and axe unchanged.

## Colour and surface

- [ ] **No hue-to-hue gradients** on backgrounds, buttons, or borders (purple-to-blue is the classic tell; any multi-hue ramp counts). One-hue neutral steps and chart series colours are allowed.
- [ ] **No gradient text** (`background-clip: text`, `-webkit-text-fill-color: transparent` on headings).
- [ ] **No coloured glows** on controls (`box-shadow` with accent colour blur, `--glow`, neon borders).
- [ ] **No glassmorphism** as the default surface (`backdrop-filter` / frosted panels except a single reduced-transparency fallback).
- [ ] **No decorative blobs** or full-page radial colour washes behind content.
- [ ] Accents come from `--acc` / `--hue`; surfaces from `--bg`, `--card`, `--line` (or app tokens derived from them).

## The new default (post-purple)

From unslop-anything tells section 6. Fixing purple slop but landing here only swaps templates.

- [ ] **Uniform card chrome**: everything in square boxes with the same 1px border, soft shadow, and zero radius (2026 reset).
- [ ] **One accent colour** carrying all meaning (often blue or black on white).
- [ ] **Icon tile on every row** (`icon-tile`): tinted rounded square before each list or nav item without a product reason.
- [ ] **Decorative status dots** beside labels that are not real unread or online state.
- [ ] **Tracked caps eyebrows** ("Overview", "Quick actions") [`tracked-caps-label`].
- [ ] **Greeting plus three stat cards** at the top of an app screen instead of the user's task (web.md app screens).
- [ ] **Subtitle repeats the title** in gray under every heading.
- [ ] **Swap test**: cover the logo and name. Could this screen belong to banking, fitness, and todo equally? Push hue, layout, and copy until the answer is no.

## Type and labels

- [ ] **No tracked uppercase section labels** (`text-transform: uppercase` plus wide `letter-spacing` on nav, eyebrows, or KPI labels). Sentence case; hierarchy from size and colour.
- [ ] **No default "AI product" stack** as the only voice: undifferentiated system-ui everywhere with no weight or size steps (swap test: another app should not look identical after a title change).
- [ ] **No gradient or heavy text-shadow** on hero headings.
- [ ] Weights stay in the 400 to 600 range for UI; display faces only where the app already commits to one (for example RecipeRolodex).

## Layout and components

- [ ] **No generic marketing hero**: centered headline, subtitle, and two equal pills above the fold with no product-specific content.
- [ ] **No identical rounded cards in a three-column feature grid** with the same shadow and icon-in-circle pattern unless content requires it (prefer lists, tables, or asymmetric layout).
- [ ] **No card-inside-card** nesting for decoration only (`nested-cards`).
- [ ] **No pill badges everywhere** for counts or status; use plain text or hairline chips.
- [ ] Spacing on the **4px grid**; equal rows share one height and gap (`ui.css` tokens: `--s1` to `--s6`).

## Icons and imagery

- [ ] **Tabler icons only** in chrome (`svg.tb`, paths from `builder/icons/`). No Lucide, Font Awesome, Heroicons, or Material in app UI.
- [ ] **No emoji as icons** in interface chrome (data may include flag glyphs where already shipped).
- [ ] No stock "AI" motifs (sparkles, brains, robots, glossy orbs) in chrome or empty states [`sparkle-icon`].

## Copy (chrome and empty states)

Aligns with unslop-anything section 7 and `check_docs.py` for long-form docs.

- [ ] No **"Unlock your potential"** class copy: seamless, effortless, supercharge, all in one place [`buzzword-copy`].
- [ ] No **"Welcome back!"** (or named time-of-day greeting) above the fold in apps [`welcome-back`].
- [ ] No **"Oops! Something went wrong"** without cause and next step [`oops-error`].
- [ ] No subtitles that **repeat the title**; no exclamation marks as personality.
- [ ] Buttons name the action (`Save draft`), not vague **Submit**.

## Motion

- [ ] **No `transition: all`**; list properties explicitly [`transition-all`].
- [ ] **No looping pulse, ping, or breathing glow** on static UI [`decorative-pulse`].
- [ ] **No card lift or scale on hover** as the only affordance [`hover-scale`].
- [ ] **`prefers-reduced-motion`** honoured; no required animation to read the page [`reduced-motion`].

## Web floor (shared with accessibility gates)

From unslop-anything [web.md](https://github.com/erkamyaman/unslop-anything/blob/main/skills/unslop-anything/reference/web.md). Omnevum also enforces contrast, tap targets, and CSP in other build steps.

- [ ] Real `<button>` and `<a href>` for actions; visible `:focus-visible`.
- [ ] Do not disable pinch zoom in the viewport [`zoom-disabled`].
- [ ] No horizontal scroll at 375px; capped content width at 1920px.
- [ ] Form labels (not placeholder-only); errors in words beside the field.

## Omnevum-specific

- [ ] Hub and apps use **`site/scripts/ui.css`** today and **`site/scripts/rebuild/tokens.css`** where the rebuild shell is wired; per-app identity is **hue plus subject metaphor** on shared tokens, not one-off chrome CSS.
- [ ] Knowledge Distiller courses: **four design fields** (`hue`, `type`, `radius`, `density`) differ when topics differ; defaults (hue 200, sans, soft, airy) need justification in `meta.design`.
- [ ] Offline, CSP, 44px targets, contrast gate, and size budgets unchanged.

## Manual review (not fully automated)

- Swap test: change the app name to another product; if the layout still fits, push identity harder (copy, accent, signature detail).
- Screenshot pass at **320px, 375px, 768px, and 1280px** in Paper and Charcoal looks (unslop-anything recommends 375, 768, 1280, 1920).
- Tab through changed pages; Escape closes overlays.
- Compare sibling apps: the same slop fix applies everywhere it appears (grep before you patch).

## Audit log template (for PRs)

```text
Page: <id or path>
Scope: app | hub | group | course
Order: friction | truth | interaction | old-look | new-look | copy | motion
Tells found: <checklist ids or unslop-anything rule ids>
Action: fixed | already mitigated | content exception (why)
Screenshots: <before-after paths in PR attachments>
```