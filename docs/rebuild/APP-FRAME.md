# App frame (shared, themeable)

Mandatory platform chrome for rebuilt apps: hub link, update toast (#36), factory reset (#35), demo entry (hooks `omn-demo.js`, bc-3dcb6de7), and accessibility baseline. Each app keeps its own topic-fitting theme.

**#32:** Tabler hub chrome was copied onto every legacy page. Each rebuild drops that pass and adopts this minimal frame (`site/scripts/rebuild/app-frame.css`, `app-frame.js`), injected by `builder/build.py` with vault and reset scripts.
