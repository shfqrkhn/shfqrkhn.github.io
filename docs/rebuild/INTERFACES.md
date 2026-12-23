# Platform, engine, experience and content interfaces

It states what exists and what a new part must keep to. Nothing here changes the launcher.

| Layer | Interface today | Must hold |
|---|---|---|
| Platform | `builder/registry.json` identity; `builder/build.py` output; `OmnevumReset` (export, `importData`, `resetApp`); `OmnevumVault`; `sw.js` messages `precache`, `save`, `remove`, `cancel`, `status`, `activate-now`, `legacy-caches` | One owner per stored key and database in `sources/rebuild/storage-map.json`. A new platform call is added only with a second consumer |
| Engine | `sources/engine/*`, inlined at build time. Takes values, returns values or events | No storage, navigation or network unless the page passes it in |
| Experience | The page under `sources/apps`. Decides when to write, export or open something else | Reading writes no personal record. Saving is an explicit act |
| Content | Data inside an app source; proposed `sources/library/<type>/<id>/record.json`, checked by `builder/catalogue.py` | No executable attachments. Stated redistribution basis. One editable copy of each field |

The [area view](../../builder/areas.py) is a projection over the registry. It adds no store, route or runtime.

## Contracts

Checked by [test_interfaces.py](../../builder/test_interfaces.py).

1. **Public link.** `<kind>/<slug>/#<fragment>`. No private value in the URL; opening it changes no other owner's data.
2. **Personal copy.** Preview, then confirm. Cancel writes nothing.
3. **Private transfer.** A one-app file writes only that app's keys and databases. Keys of other owners, unmapped keys and API keys are refused.
4. **Blocked store.** A write that fails is reported as partial and the earlier value stays.
5. **Scoped reset.** Clears the named owner only.

Focus, dialogs, labels and looks follow [APP-FRAME.md](APP-FRAME.md) and [COMPONENTS.md](COMPONENTS.md).

## Not defined yet

A live handoff between two experiences (preview, request id, duplicate receipt) has no consumer yet. Define it with the first one (I1).
