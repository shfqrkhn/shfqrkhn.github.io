# RepoRadar fit matrix

Generated: 2026-12-03. Resources: 1417. Apps: 40.

Re-run: `python3 converge/reporadar_fit_matrix.py`.

## Verdict counts (all cells)

- no_fit: 54421
- study: 2259
- adapt: 0
- adopt: 0

## Per hub group (rollup)

| Hub group | Apps | adopt | adapt | study |
| --- | ---: | ---: | ---: | ---: |
| Health and Habits | 6 | 0 | 0 | 27 |
| Home and Gear | 9 | 0 | 0 | 136 |
| AI and Tools | 4 | 0 | 0 | 1209 |
| Learning | 18 | 0 | 0 | 45 |
| Not a hub app | 3 | 0 | 0 | 842 |

## Governance findings (registry topic not in hub GROUP_OF)

- `commonground` topic `work`: Hub app is archived; registry topic is outside GROUP_OF and needs no hub group fix.

## Per-app counts

| App | Hub group | adopt | adapt | study |
| --- | --- | ---: | ---: | ---: |
| `repo-radar` | AI and Tools | 0 | 0 | 919 |
| `hub` | Not a hub app | 0 | 0 | 716 |
| `modeltab` | AI and Tools | 0 | 0 | 150 |
| `builder` | Not a hub app | 0 | 0 | 124 |
| `intelinsight` | AI and Tools | 0 | 0 | 82 |
| `codex-ludus` | Home and Gear | 0 | 0 | 62 |
| `ts-dash` | AI and Tools | 0 | 0 | 58 |
| `frugal-ferret` | Home and Gear | 0 | 0 | 22 |
| `hades-eris-protocol` | Home and Gear | 0 | 0 | 20 |
| `gear-guardian` | Home and Gear | 0 | 0 | 14 |
| `rog-game-finder` | Home and Gear | 0 | 0 | 13 |
| `strength-tracker` | Health and Habits | 0 | 0 | 11 |
| `apex-egg-salad` | Health and Habits | 0 | 0 | 7 |
| `stepsleuth-steps` | Health and Habits | 0 | 0 | 7 |
| `riffready-music-practice` | Learning | 0 | 0 | 6 |
| `blueprint-buddy` | Learning | 0 | 0 | 4 |
| `scope-scribe` | Learning | 0 | 0 | 4 |
| `balance-buddy` | Learning | 0 | 0 | 3 |
| `pmquiz` | Learning | 0 | 0 | 3 |
| `build-boss` | Home and Gear | 0 | 0 | 2 |
| `canadian-eco-garden` | Home and Gear | 0 | 0 | 2 |
| `cash-crunch` | Learning | 0 | 0 | 2 |
| `commonground` | Not a hub app | 0 | 0 | 2 |
| `config-compass` | Learning | 0 | 0 | 2 |
| `deal-dojo` | Learning | 0 | 0 | 2 |
| `debt-dial` | Learning | 0 | 0 | 2 |
| `global-gambit` | Learning | 0 | 0 | 2 |
| `lead-lantern` | Learning | 0 | 0 | 2 |
| `moral-map` | Learning | 0 | 0 | 2 |
| `noodle-nudge` | Health and Habits | 0 | 0 | 2 |
| `process-pilot` | Learning | 0 | 0 | 2 |
| `stat-safari` | Learning | 0 | 0 | 2 |
| `support-scout` | Learning | 0 | 0 | 2 |
| `system-sage` | Learning | 0 | 0 | 2 |
| `watt-watcher` | Learning | 0 | 0 | 2 |
| `ledgersuite` | Home and Gear | 0 | 0 | 1 |
| `youtube-subscriptions` | Learning | 0 | 0 | 1 |
| `done-depot` | Health and Habits | 0 | 0 | 0 |
| `fifa-wc-sim` | Home and Gear | 0 | 0 | 0 |
| `humhaven-radio` | Health and Habits | 0 | 0 | 0 |

## Ideas (study notes; clean-room unless ledger adopt or adapt)

### (unscoped)
- `stopbanning/larynx` (study): Clean-room offline pattern study for a matching registry app (idea only; MIT).

### apex-egg-salad
- `doersino/nyum` (reference): link-only
- `sbmagar13/recipe-jar` (reference): link-only

### apps
- `krisk/fuse` (study): In-app (not hub) fuzzy search for large lists such as recipes, exercise library, glossary; minisearch smallest
- `nextapps-de/flexsearch` (study): In-app (not hub) fuzzy search for large lists such as recipes, exercise library, glossary; minisearch smallest
- `lucaong/minisearch` (study): In-app (not hub) fuzzy search for large lists such as recipes, exercise library, glossary; minisearch smallest

### blipbridge-device-companion
- `ggerganov/ggwave` (adopt): chirp pairing
- `ggerganov/ggwave` (adopt): tiny data bursts
- `Lucaslhm/Flipper-IRDB` (adapt): brand and model picker
- `Lucaslhm/Flipper-IRDB` (adapt): search
- `nayuki/QR-Code-generator` (study): error-correction choice per frame
- `davidshimjs/qrcodejs` (adopt): animated-frame encoder on top
- `gre/qrloop` (study): frame header
- `gre/qrloop` (study): loop-until-complete receiver
- `divan/txqr` (study): fountain-coded frames
- `divan/txqr` (study): progress ring
- `ngraveio/bc-ur` (study): UR-style type tags
- `feross/simple-peer` (study): single-peer data channel patterns
- `pion/webrtc` (adopt): pattern only
- `aiortc/aiortc` (study): pattern only
- `espressif/esptool-js` (study): serial connect state machine
- `esphome/esp-web-tools` (study): guided connect steps
- `paulmillr/noble-curves` (adopt): pairing key exchange
- `paulmillr/noble-ciphers` (adopt): authenticated encryption
- `paulmillr/noble-hashes` (adopt): key derivation
- `flynn/noise` (reference): handshake patterns with a pre-shared secret
- `mcginty/snow` (study): pattern only
- `plizonczyk/noiseprotocol` (study): pattern only
- `noiseprotocol/noise_spec` (study): handshake test vectors
- `ChainSafe/js-libp2p-noise` (study): pattern only
- `magic-wormhole/magic-wormhole` (study): typed word-code fallback when no camera
- `flipperdevices/flipperzero-firmware` (study): raw-timing file format
- `Arduino-IRremote/Arduino-IRremote` (study): protocol decode vectors
- `meshcore-dev/MeshCore` (adopt): channel and contact model
- `meshcore-dev/meshcore.js` (adapt): contact list
- `meshcore-dev/meshcore.js` (adapt): message state machine
- `liamcottle/meshcore-web` (study): web client layout
- `liamcottle/meshtastic-map` (study): node freshness and hop display
- `bufbuild/protobuf-es` (study): pattern only
- `home-assistant/frontend` (study): unavailable vs stale state wording
- `coder/websocket` (adopt): pattern only
- `gorilla/websocket` (study): pattern only
- `brutella/dnssd` (adopt): pattern only
- `hashicorp/mdns` (study): pattern only
- `stratoberry/go-gpsd` (study): position source for team map (backlog)
- `aio-libs/aiohttp` (study): pattern only
- `python-websockets/websockets` (study): pattern only
- `pyserial/pyserial` (reference): pattern only
- `flipperdevices/Flipper-Android-App` (study): connection state machine
- `flipperdevices/Flipper-Android-App` (study): remote library UX
- `flipperdevices/Flipper-iOS-App` (study): pairing and error screens
- `ClickHouse/ClickHouse` (study): Home and Gear signal: ClickHouse® is a real-time analytics database management system; clean-room study only unless adopt row.
- `memvid/memvid` (study): Home and Gear signal: Memory layer for AI Agents. Replace complex RAG pipelines with a serverless, single-file memory layer. Give your agents instant retrieval and long-term memory.; clean-room study 
- `zephyrproject-rtos/zephyr` (study): Home and Gear signal: Primary Git Repository for the Zephyr Project. Zephyr is a new generation, scalable, optimized, secure RTOS for multiple hardware architectures.; clean-room study only unless ado

### blueprint-buddy
- `ByteByteGoHq/system-design-101` (reference): link-only
- `xevrion/breakscale` (reference): link-only

### build-boss
- `Yoosseph/pc-anatomy` (reference): link-only

### builder
- `TriptoAfsin/md-viewer-pwa` (study): private check-in framing
- `TriptoAfsin/md-viewer-pwa` (study): export
- `charmfrog/awesome-singlefile-tools` (study): pattern only
- `Dreeeam123/vault-password-manager` (reference): link-only
- `MaheshPawaar/backend-toolkit` (reference): link-only
- `shivam-singh-git/toolkit` (reference): link-only
- `tintlang/tint` (reference): link-only
- `supunlakmal/spreadsheet` (reference): link-only
- `yetemgetaB/Kenote` (reference): link-only
- `pouyashahrdami/github-pulse` (reference): link-only
- `BitLooter/htmlark` (reference): link-only
- `CapitanaIcoachai/physics-experiments-lab` (reference): link-only
- `CharanMunur/stargazer` (reference): link-only
- `kamlekar/slim-scroll` (reference): link-only
- `maxence-charriere/app` (reference): link-only
- `mtn/cocoa-eh-hugo-theme` (reference): link-only
- `AltanS/collie` (reference): link-only
- `hugohe3/ppt-master` (reference): link-only
- `meysamhadeli/codemap` (reference): link-only

### canadian-eco-garden
- `mourner/suncalc` (study): Sun position and day length offline: SproutScheduler day-length hint and a HumHaven sunrise/sunset-aware wind-down preset; BSD-2 (unread, from knowledge)

### codex-ludus
- `Athanasioust/Sanctum` (reference): link-only
- `alii13/Uno-no-mercy` (reference): link-only

### decisiondesk
- `visjs/vis-timeline` (reference): Timeline view of decisions and review dates; also a case timeline in IntelInsight
- `nuknightlab/timelinejs3` (study): Timeline view of decisions and review dates; also a case timeline in IntelInsight

### done-depot
- `drkokorev/Planly` (adapt): time-block day view
- `drkokorev/Planly` (adapt): timestamp-exact timers
- `rajmor-2005/focus-timer` (adapt): time-block day view
- `rajmor-2005/focus-timer` (adapt): timestamp-exact timers
- `zenith4eva/MountainOfTasks` (study): time-block day view
- `zenith4eva/MountainOfTasks` (study): timestamp-exact timers
- `adityakrishnan005-a11y/ScreenGuard` (reference): time-block day view
- `adityakrishnan005-a11y/ScreenGuard` (reference): timestamp-exact timers
- `sarmadiq9090-coder/Remember-Me` (reference): time-block day view
- `sarmadiq9090-coder/Remember-Me` (reference): timestamp-exact timers
- `notnotparas/pushcv-cli` (reference): time-block day view
- `notnotparas/pushcv-cli` (reference): timestamp-exact timers
- `Aaryanverma/graybox` (reference): time-block day view
- `Aaryanverma/graybox` (reference): timestamp-exact timers
- `dirusanov/vaulto_note_mobile` (reference): time-block day view
- `dirusanov/vaulto_note_mobile` (reference): timestamp-exact timers
- `kunkka19xx/look` (reference): time-block day view
- `kunkka19xx/look` (reference): timestamp-exact timers
- `melandlabs/openloomi` (reference): time-block day view
- `melandlabs/openloomi` (reference): timestamp-exact timers
- `pixari/opentodo` (reference): time-block day view
- `pixari/opentodo` (reference): timestamp-exact timers
- `YashwanthKamireddi/Skykeep` (reference): time-block day view
- `YashwanthKamireddi/Skykeep` (reference): timestamp-exact timers
- `aaditguglani01/solace` (reference): time-block day view
- `aaditguglani01/solace` (reference): timestamp-exact timers
- `aaronnat23/disp8ch` (reference): time-block day view
- `aaronnat23/disp8ch` (reference): timestamp-exact timers
- `aristoapp/awesome-second-brain` (reference): time-block day view
- `aristoapp/awesome-second-brain` (reference): timestamp-exact timers
- `axiomatic7group/ax_ai` (reference): time-block day view
- `axiomatic7group/ax_ai` (reference): timestamp-exact timers
- `egofree71/via-helvetica` (reference): time-block day view
- `egofree71/via-helvetica` (reference): timestamp-exact timers
- `io-eric/webcc` (reference): time-block day view
- `io-eric/webcc` (reference): timestamp-exact timers
- `johannesjo/super-productivity` (reference): time-block day view
- `johannesjo/super-productivity` (reference): timestamp-exact timers
- `MagicBeansAI/MagicianAI` (reference): time-block day view
- `MagicBeansAI/MagicianAI` (reference): timestamp-exact timers
- `mohsinjameelqureshi/dictateflow-ai` (reference): time-block day view
- `mohsinjameelqureshi/dictateflow-ai` (reference): timestamp-exact timers
- `super-productivity/super-productivity` (reference): time-block day view
- `super-productivity/super-productivity` (reference): timestamp-exact timers
- `vaibhavos/OpenGOAT` (reference): time-block day view
- `vaibhavos/OpenGOAT` (reference): timestamp-exact timers
- `waddington/job-application-tracker` (reference): time-block day view
- `waddington/job-application-tracker` (reference): timestamp-exact timers
- `yasir-fayrooz/GitYas-GUI` (reference): time-block day view
- `yasir-fayrooz/GitYas-GUI` (reference): timestamp-exact timers
- `jiusi1-cpu/QingLu` (reference): time-block day view
- `jiusi1-cpu/QingLu` (reference): timestamp-exact timers
- `naimurhamim/h-todo-ai` (reference): time-block day view
- `naimurhamim/h-todo-ai` (reference): timestamp-exact timers
- `regisx001/Worklog` (reference): time-block day view
- `regisx001/Worklog` (reference): timestamp-exact timers

### framework
- `webrecorder/replayweb.page` (reference): Self-contained archive of a page: informs the single-file builder (inline all assets, hash manifest) and an offline "save a copy" export
- `webrecorder/warcio.js` (reference): Self-contained archive of a page: informs the single-file builder (inline all assets, hash manifest) and an offline "save a copy" export
- `gildas-lormeau/singlefile` (reference): Self-contained archive of a page: informs the single-file builder (inline all assets, hash manifest) and an offline "save a copy" export
- `tiddlywiki/tiddlywiki5` (reference): Single-file self-saving app model: "save a copy of this app with my data" export; plugin-free portability
- `charmfrog/awesome-singlefile-tools` (study): pattern only
- `gateweavehq/track` (reference): link-only
- `joexk1/JoeBro-Desktop` (reference): link-only
- `amiaoapp/PicLite` (reference): link-only
- `ComicsNow/comics-now` (reference): link-only
- `felipebasurto/viajante` (reference): link-only
- `jtaoufik/tiger` (reference): link-only
- `NenadZivotic/lite-agent-skills` (reference): link-only
- `sparrowaddons-prog/memory-tree` (reference): link-only
- `tinhien11/remem-mcp` (reference): link-only
- `voleeo/voleeo-api` (reference): link-only
- `ZenNotes/zennotes` (reference): link-only
- `atakanelik34/clawifi-mcp` (reference): link-only
- `huyedits/Symbio` (reference): link-only
- `jsgrrchg/NeverWrite` (reference): link-only
- `Kawaii-Inosuke/Cerebra` (reference): link-only
- `keepplain/keepplain-plugin` (reference): link-only
- `mirasimali5005/agent-mash` (reference): link-only
- `pompelmi/pompelmi` (reference): link-only
- `prox0959/MemGuard` (reference): link-only
- `VladimirWrites/nextly.tv` (reference): link-only
- `alphaXiv/OpenResearch` (reference): link-only
- `eljulians/skillfile` (reference): link-only
- `karpathy/autoresearch` (reference): link-only
- `ai-boost/awesome-harness-engineering` (reference): link-only
- `alchaincyf/nuwa-skill` (reference): link-only
- `breferrari/obsidian-mind` (reference): link-only
- `cbrock84/headcount` (reference): link-only
- `dair-ai/Prompt-Engineering-Guide` (reference): link-only
- `openai/openai-cookbook` (reference): link-only
- `VectifyAI/PageIndex` (reference): link-only
- `vshulcz/deja-vu` (reference): link-only
- `xingkongliang/skills-manager` (reference): link-only
- `anthropics/claude-code-action` (reference): link-only
- `kingbootoshi/cartographer` (reference): link-only
- `meysamhadeli/codemap` (reference): link-only
- `microsoft/autogen` (reference): link-only
- `msitarzewski/agency-agents` (reference): link-only
- `zvec-ai/zvec-grep` (reference): link-only

### frugal-ferret
- `compiledtech-io/daybook` (study): portable CSV ledger
- `compiledtech-io/daybook` (study): recurring items
- `tulu/no-sheet-kit` (study): portable CSV ledger
- `tulu/no-sheet-kit` (study): recurring items
- `insaneodyssey26/cipher` (reference): portable CSV ledger
- `insaneodyssey26/cipher` (reference): recurring items
- `auraspend/auraspend` (reference): portable CSV ledger
- `auraspend/auraspend` (reference): recurring items
- `SalvatoreSorvillo/Valutio` (reference): portable CSV ledger
- `SalvatoreSorvillo/Valutio` (reference): recurring items
- `STVR393/helius-personal-finance-tracker` (reference): portable CSV ledger
- `STVR393/helius-personal-finance-tracker` (reference): recurring items
- `drprash/shreeone` (reference): portable CSV ledger
- `drprash/shreeone` (reference): recurring items
- `Sanjai52/Pocket` (reference): portable CSV ledger
- `Sanjai52/Pocket` (reference): recurring items
- `TheArtOfSound/TOKENS` (reference): portable CSV ledger
- `TheArtOfSound/TOKENS` (reference): recurring items
- `cribest7890/NOAPI` (reference): portable CSV ledger
- `cribest7890/NOAPI` (reference): recurring items
- `FantasyLab-ai/aurora` (reference): portable CSV ledger
- `FantasyLab-ai/aurora` (reference): recurring items
- `puneetfsn/Conscious-Smoking` (reference): portable CSV ledger
- `puneetfsn/Conscious-Smoking` (reference): recurring items
- `the-good-pixel/learn-agentic-working` (reference): portable CSV ledger
- `the-good-pixel/learn-agentic-working` (reference): recurring items
- `ulsklyc/yuvomi` (reference): portable CSV ledger
- `ulsklyc/yuvomi` (reference): recurring items
- `wealthfolio/wealthfolio` (reference): portable CSV ledger
- `wealthfolio/wealthfolio` (reference): recurring items
- `bald-ai/internet-restrictor-retro` (reference): portable CSV ledger
- `bald-ai/internet-restrictor-retro` (reference): recurring items
- `hoangvu12/subgrid` (reference): portable CSV ledger
- `hoangvu12/subgrid` (reference): recurring items
- `Naeha-S/ctxcap` (reference): portable CSV ledger
- `Naeha-S/ctxcap` (reference): recurring items
- `nikosklms/FareBot` (reference): portable CSV ledger
- `nikosklms/FareBot` (reference): recurring items
- `hitslop/hitslop` (reference): portable CSV ledger
- `hitslop/hitslop` (reference): recurring items

### gear-guardian
- `AtomSmasher-design/global-threat-desk` (study): recurring maintenance and emergency checklist
- `tulu/no-sheet-kit` (study): portable CSV ledger
- `tulu/no-sheet-kit` (study): recurring items
- `byhowiecreations/FileApex` (reference): recurring maintenance and emergency checklist
- `moayaan1911/loomless` (reference): recurring maintenance and emergency checklist
- `abdulsaheel/beamcam` (reference): recurring maintenance and emergency checklist
- `nylxar/curium` (reference): recurring maintenance and emergency checklist
- `alichherawalla/off-grid-mobile-ai` (reference): recurring maintenance and emergency checklist
- `d-sanoj/sine-portfolio` (reference): recurring maintenance and emergency checklist
- `MarsAtHome/MaH-chrome` (reference): recurring maintenance and emergency checklist
- `SYSTRAN/faster-whisper` (reference): recurring maintenance and emergency checklist
- `abidiahmedcom/glovo-ui-practice` (reference): recurring maintenance and emergency checklist
- `AhmiDarrow/RemedyAI` (reference): recurring maintenance and emergency checklist
- `myfractionalcto/threelane` (reference): recurring maintenance and emergency checklist
- `transparent-pegasus/qr-crypt` (reference): recurring maintenance and emergency checklist
- `Lucaslhm/Flipper-IRDB` (adapt): brand and model picker
- `Lucaslhm/Flipper-IRDB` (adapt): search

### governance
- `gitleaks/gitleaks` (study): [Adopt candidate, clean-room only] Pre-push secret scan with allow-list; MIT; run as pinned binary in CI only, as one of the privacy gates

### hub
- `Dreeeam123/vault-password-manager` (reference): link-only
- `shivam-singh-git/toolkit` (reference): link-only
- `tintlang/tint` (reference): link-only
- `supunlakmal/spreadsheet` (reference): link-only
- `yetemgetaB/Kenote` (reference): link-only
- `pouyashahrdami/github-pulse` (reference): link-only
- `BitLooter/htmlark` (reference): link-only
- `CapitanaIcoachai/physics-experiments-lab` (reference): link-only
- `CharanMunur/stargazer` (reference): link-only
- `kamlekar/slim-scroll` (reference): link-only
- `maxence-charriere/app` (reference): link-only
- `mtn/cocoa-eh-hugo-theme` (reference): link-only

### humhaven-radio
- `mourner/suncalc` (study): Sun position and day length offline: SproutScheduler day-length hint and a HumHaven sunrise/sunset-aware wind-down preset; BSD-2 (unread, from knowledge)

### intelinsight
- `smicallef/spiderfoot` (reference): Server or desktop investigation platforms; borrow only the entity types and case-file layout; never run (active collection conflicts with defensive, no-network scope)
- `misp/misp` (reference): Server or desktop investigation platforms; borrow only the entity types and case-file layout; never run (active collection conflicts with defensive, no-network scope)
- `opencti-platform/opencti` (reference): Server or desktop investigation platforms; borrow only the entity types and case-file layout; never run (active collection conflicts with defensive, no-network scope)
- `alephdata/aleph` (reference): Server or desktop investigation platforms; borrow only the entity types and case-file layout; never run (active collection conflicts with defensive, no-network scope)
- `google/timesketch` (reference): Server or desktop investigation platforms; borrow only the entity types and case-file layout; never run (active collection conflicts with defensive, no-network scope)
- `log2timeline/plaso` (reference): Server or desktop investigation platforms; borrow only the entity types and case-file layout; never run (active collection conflicts with defensive, no-network scope)
- `dfir-iris/iris-web` (reference): Server or desktop investigation platforms; borrow only the entity types and case-file layout; never run (active collection conflicts with defensive, no-network scope)
- `sleuthkit/autopsy` (reference): Server or desktop investigation platforms; borrow only the entity types and case-file layout; never run (active collection conflicts with defensive, no-network scope)
- `huridocs/uwazi` (reference): Server or desktop investigation platforms; borrow only the entity types and case-file layout; never run (active collection conflicts with defensive, no-network scope)
- `gephi/gephi` (reference): Server or desktop investigation platforms; borrow only the entity types and case-file layout; never run (active collection conflicts with defensive, no-network scope)
- `archivebox/archivebox` (reference): Server or desktop investigation platforms; borrow only the entity types and case-file layout; never run (active collection conflicts with defensive, no-network scope)
- `webrecorder/browsertrix-crawler` (reference): Server or desktop investigation platforms; borrow only the entity types and case-file layout; never run (active collection conflicts with defensive, no-network scope)
- `accentusoft/linkscope_client` (reference): Server or desktop investigation platforms; borrow only the entity types and case-file layout; never run (active collection conflicts with defensive, no-network scope)
- `alephdata/followthemoney` (study): Entity/property schema as a model for a local case file (person, org, domain, document) exported as JSON
- `bellingcat/open-source-research-notebooks` (study): Method write-ups turned into offline checklists (verify an image, chronolocate, check a profile); links only
- `bellingcat/osm-search` (study): Method write-ups turned into offline checklists (verify an image, chronolocate, check a profile); links only
- `bellingcat/toolkit` (reference): Method write-ups turned into offline checklists (verify an image, chronolocate, check a profile); links only
- `lockfale/osint-framework` (study): Category tree of external resources as a link-only directory; static dashboard with per-category sections
- `osintshifu/awesome-osint-repos` (study): Category tree of external resources as a link-only directory; static dashboard with per-category sections
- `recuon/threat-intel-osint-dashboard` (study): Category tree of external resources as a link-only directory; static dashboard with per-category sections
- `obsidianforensics/unfurl` (study): Offline URL/timestamp decoder (UUID, Snowflake, base64, tracking params) as a local "what does this link reveal" panel
- `mikekovarik/exifr` (study): [Adopt candidate, clean-room only] Local EXIF/GPS reader with one-tap strip before sharing a photo (defensive); vendored pin, MPL for exifreader
- `mattiasw/exifreader` (study): [Adopt candidate, clean-room only] Local EXIF/GPS reader with one-tap strip before sharing a photo (defensive); vendored pin, MPL for exifreader
- `exiftool/exiftool` (reference): Metadata field catalogue and forensic views (ELA); no code
- `guidobartoli/sherloq` (reference): Metadata field catalogue and forensic views (ELA); no code
- `0x0806/image-forensics-tool` (reference): Zero-backend file triage: type from magic bytes, hashes, metadata, entropy; ELA view. Single static page: close pattern to a local file-check panel
- `kostajovanovic/universal-file-analyser` (reference): Zero-backend file triage: type from magic bytes, hashes, metadata, entropy; ELA view. Single static page: close pattern to a local file-check panel
- `afp-medialab/invid-verification-plugin` (reference): Verification checklist order (source, context, reverse search by link-out); browser plugin that calls services, not adoptable
- `contentauth/c2pa-js` (study): Read content credentials (provenance) in an image locally; wasm size to be measured
- `mediaarea/mediainfo` (reference): Media technical-metadata fields list
- `whitequark/ipaddr.js` (reference): Parsing helpers (IP, domain, phone, URLs) for a local paste-and-parse panel; small MIT, adopt only if the panel ships
- `remusao/tldts` (reference): Parsing helpers (IP, domain, phone, URLs) for a local paste-and-parse panel; small MIT, adopt only if the panel ships
- `catamphetamine/libphonenumber-js` (reference): Parsing helpers (IP, domain, phone, URLs) for a local paste-and-parse panel; small MIT, adopt only if the panel ships
- `hypercontext/linkifyjs` (reference): Parsing helpers (IP, domain, phone, URLs) for a local paste-and-parse panel; small MIT, adopt only if the panel ships

### learning
- `cytoscape/cytoscape-web` (study): Graph layout for relationship maps and for flow-course diagrams (alternative to hand SVG); size to be measured
- `cytoscape/cytoscape.js` (study): Graph layout for relationship maps and for flow-course diagrams (alternative to hand SVG); size to be measured
- `mauriciopoppe/function-plot` (study): Plot a function from an expression in math/finance courses
- `open-spaced-repetition/ts-fsrs` (study): [Adopt candidate, clean-room only] Reference FSRS scheduler in TypeScript: the review-queue and RecallRoom engine; MIT, small, vendored pin
- `monamijer/optimal` (study): spaced review rules
- `0xMassi/webclaw` (reference): spaced review rules
- `patrickudo2004/parchments` (reference): spaced review rules
- `SinghAbhinav04/Omni-Memory` (reference): spaced review rules
- `JustMeArt/Quantum-Computing-Roadmap` (reference): spaced review rules
- `bkingfilm/lapian-notes` (reference): spaced review rules
- `onemnemo/mnemo` (reference): spaced review rules
- `dinesh-git17/passfx` (reference): spaced review rules
- `lincketheo/Numstore` (reference): spaced review rules
- `Salehin-07/rconsole-ark` (reference): spaced review rules
- `vutruong1998/may` (reference): spaced review rules
- `doonoo/polyglot-game-master` (reference): spaced review rules
- `jaycho1214/lingoflix` (reference): spaced review rules
- `typst/typst` (reference): spaced review rules
- `felixrieseberg/language-model-builder` (reference): link-only
- `ByteByteGoHq/system-design-101` (reference): link-only
- `codecrafters-io/build-your-own-x` (reference): link-only
- `dair-ai/Prompt-Engineering-Guide` (reference): link-only
- `HandsOnLLM/Hands-On-Large-Language-Models` (reference): link-only
- `instituto-ia-lncc/manaca-1b-base` (reference): link-only
- `karpathy/llm.c` (reference): link-only
- `karpathy/nanoGPT` (reference): link-only
- `pingcap/awesome-database-learning` (reference): link-only
- `tigerbeetle/tigerbeetle` (reference): link-only
- `withmarbleapp/os-taxonomy` (reference): link-only
- `Yoosseph/pc-anatomy` (reference): link-only
- `Miaotofu01/Study-Mate` (study): Learning signal: 你的AI学习搭档：定路线、讲知识、做项目，边学边做，学透一门科目; clean-room study only unless adopt row.
- `beltromatti/get-it` (study): Learning signal: Read it. See it. Get it. Built at GDG AI Hack Milan 2026 for "Learn Different" track.; clean-room study only unless adopt row.

### meeplementor
- `jhlywa/chess.js` (study): Rules-correct move validation, board rendering and puzzle generators as pattern for guide boards (chess/Go); sgt-puzzles is a mirror of a C collection, MIT
- `sabakihq/shudan` (study): Rules-correct move validation, board rendering and puzzle generators as pattern for guide boards (chess/Go); sgt-puzzles is a mirror of a C collection, MIT
- `medmunds/sgt-puzzles` (reference): Rules-correct move validation, board rendering and puzzle generators as pattern for guide boards (chess/Go); sgt-puzzles is a mirror of a C collection, MIT

### modeltab
- `xbotter/promptplayground` (reject): Windows desktop Semantic Kernel prompt tool; a name-collision check for PromptPlayground only; no idea beyond variable templates already listed
- `AlexsJones/llmfit` (adapt): local model-fit sizing
- `qq136692547-cmyk/anan-devtools` (reference): link-only
- `positive-intentions/chat` (reference): local model-fit sizing
- `soycaporal/ternlight` (reference): local model-fit sizing
- `adityavardhansharma/EchoFlow` (reference): local model-fit sizing
- `AnkitNayak-dev/uncensored-ai` (reference): local model-fit sizing
- `everydaycodings/Nimbus` (reference): link-only
- `lucadilo/ai-peer-review` (reference): local model-fit sizing
- `PersonaliAI/chatty` (reference): local model-fit sizing
- `tejaspatil1936/PromptLord` (reference): local model-fit sizing
- `toeverything/AFFiNE` (reference): link-only
- `tzuifx80/tidyrun` (reference): local model-fit sizing
- `YoMosa2009/Axiom` (reference): local model-fit sizing
- `amsanghi/gops` (reference): local model-fit sizing
- `axi010/opencode-mobile-pwa` (reference): local model-fit sizing
- `haseeb0505/devopskit` (reference): local model-fit sizing
- `hemanth/ninada` (reference): local model-fit sizing
- `oussamaKH63/peekai` (reference): local model-fit sizing
- `tarpetos/mimvox` (reference): local model-fit sizing
- `TateLyman/devtools-run` (reference): link-only
- `aliasvault/aliasvault` (reference): link-only
- `bauripalash/penme` (reference): link-only
- `codeprakhar25/inspect` (reference): local model-fit sizing
- `dino-zecevic/gitglimpse` (reference): local model-fit sizing
- `dyingpotato890/SilentSnitch` (reference): link-only
- `iappyx/iappyxOS` (reference): local model-fit sizing
- `MANTIS-POSTURE/mantis-posture` (reference): link-only
- `nRn-World/PrivateLinkSaver` (reference): link-only
- `Orest-Z/Illyrian-Vault` (reference): link-only
- `project59/mintype` (reference): link-only
- `Razee4315/Paperwren` (reference): link-only
- `spellwarden-ai/spellwarden` (reference): local model-fit sizing
- `Teycir/AgentSec` (reference): local model-fit sizing
- `willysharp5/ChannelPulse-oss` (reference): local model-fit sizing
- `aaryanrwt/athena` (reference): local model-fit sizing
- `Adithiyaaaaaaa/sentinel` (reference): link-only
- `akosdevhu/QuickWallet` (reference): link-only
- `aliansari22/pdfclear` (reference): link-only
- `alph-a07/system-design-studio` (reference): local model-fit sizing
- `anomalyco/hex` (reference): link-only
- `ArasHuseyin/sentinel.ai` (reference): local model-fit sizing
- `atto-com/cycepta` (reference): local model-fit sizing
- `Automattic/harper` (reference): link-only
- `Bhavishya799/quill-cowork` (reference): local model-fit sizing
- `CarbonIt-Labs/CarbonIt-Vault` (reference): link-only
- `colanode/colanode` (reference): local model-fit sizing
- `dlamarre-dev/AI-Gemini-Folders` (reference): local model-fit sizing
- `DMAX-Vibes/Context-OS` (reference): local model-fit sizing
- `Ehtesham289/job-search-aiagent` (reference): local model-fit sizing
- `Eul45/omni-search` (reference): link-only
- `gentil93/open-reel` (reference): local model-fit sizing
- `hatchlight/hatchlight` (reference): local model-fit sizing
- `heyosseus/sloppy` (reference): local model-fit sizing
- `hsnovcavidan58-ai/code-documenter` (reference): local model-fit sizing
- `ibra-tuna/Kestrel-Vault` (reference): link-only
- `IgorGanapolsky/ThumbGate` (reference): local model-fit sizing
- `ikerperez12/NexoIP-3D-Viewer` (reference): local model-fit sizing
- `jiru-labs/proofkey` (reference): local model-fit sizing
- `JuanPRG/tailorune` (reference): link-only
- `jysvai/deel-local-cli` (reference): local model-fit sizing
- `Keutonim/GeneRaptor` (reference): local model-fit sizing
- `MechatMehdi/StockPilot` (reference): local model-fit sizing
- `OmarH-creator/ShareClean` (reference): local model-fit sizing
- `prox0959/KeyDNA` (reference): link-only
- `redtied/Silas` (reference): local model-fit sizing
- `shadowbipnode/sysai-assistant` (reference): link-only
- `super-productivity/plainspace` (reference): local model-fit sizing
- `tkusal/ClipCloak` (reference): local model-fit sizing
- `usmank06/flights.cx` (reference): local model-fit sizing
- `wasi-master/wmkeyboard` (reference): link-only
- `WellWells/yobi` (reference): local model-fit sizing
- `winstonkoh87/Athena-Public` (reference): local model-fit sizing
- `wtigero/d2md` (reference): local model-fit sizing
- `Wvdstoep/ghost-browser` (reference): local model-fit sizing
- `5nYqnHvk/RelayCode` (reference): local model-fit sizing
- `Akshayaggarwal99/jarvis-ai-assistant` (reference): local model-fit sizing
- `Blue-B/memnest` (reference): local model-fit sizing
- `CemAkan/pastaay` (reference): local model-fit sizing
- `Centrista/modelbake` (reference): local model-fit sizing
- `Daniele-rolli/Beaver-Notes` (reference): link-only
- `Dol0resH8ze/Den-v0.1.0` (reference): local model-fit sizing
- `ehsan-mohammadi/GAPITA` (reference): local model-fit sizing
- `EnigmaDevelop/resume-signal-sifter` (reference): local model-fit sizing
- `Fluid-CAD/FluidCAD` (reference): local model-fit sizing
- `FrigadeHQ/hob` (reference): local model-fit sizing
- `FunAudioLLM/SenseVoice` (reference): local model-fit sizing
- `Future-Picnic/choro` (reference): local model-fit sizing
- `ggml-org/whisper.cpp` (reference): local model-fit sizing
- `hsr88/mouzi` (reference): link-only
- `jazzenchen/VibeAround` (reference): local model-fit sizing
- `kekePower/cognito-ai-search` (reference): local model-fit sizing
- `kumard3/fluidcut-local` (reference): local model-fit sizing
- `MinikLover67/Rascals` (reference): local model-fit sizing
- `mjanthony819/scanmend` (reference): local model-fit sizing
- `mofe-stack/continuum` (reference): local model-fit sizing
- `mozilla-ai/llamafile` (reference): local model-fit sizing
- `nihannihu/Omni-IDE` (reference): local model-fit sizing
- `nikunjsingh93/Mochu-Local-AI-Assistant` (reference): local model-fit sizing
- `nwaoga/loft` (reference): local model-fit sizing
- `PO-VINCENT/ai-shopping-audit` (reference): local model-fit sizing
- `PVRLabs/aibadger` (reference): local model-fit sizing
- `QwErTy-2117/Qube` (reference): local model-fit sizing
- `raiyanyahya/recall` (reference): local model-fit sizing
- `ritampaine75-debug/Shortlink` (reference): local model-fit sizing
- `runkids/PackageFlow` (reference): local model-fit sizing
- `rupeshpoojary9/OpenHarnX` (reference): local model-fit sizing
- `Rvlndd/Origami` (reference): link-only
- `samyfodil/wazy` (reference): local model-fit sizing
- `SantidioEsanti/MiniCodex` (reference): local model-fit sizing
- `SarthakPattnaik1/throughline-os` (reference): local model-fit sizing
- `sreevarshan-xenoz/xencode` (reference): local model-fit sizing
- `unixlamadev-spec/langchain-lightningprox` (reference): local model-fit sizing
- `vengateshk18/TinyModels` (reference): local model-fit sizing
- `williamfzc/chat-gpt-ppt` (reference): local model-fit sizing
- `cjpais/Handy` (reference): local model-fit sizing
- `mnfst/awesome-free-llm-apis` (reference): local model-fit sizing
- `google-ai-edge/gallery` (reference): local model-fit sizing

### new-app-idea
- `dexladder/dexladder` (study): Learning (paper-trading lessons)
- `Bear80140/charlie-app` (study): Health and Habits (baby log)
- `Vlone-p/password-checker` (study): AI and Tools (passphrase strength)
- `Crosstalk-Solutions/project-nomad` (reference): Learning (offline knowledge pack)
- `reconurge/flowsint` (reference): AI and Tools (defensive OSINT)
- `Sahil98677/Contextual-Threat-Modeler` (reference): AI and Tools (threat-model worksheet)
- `simplifaisoul/osiris` (reference): AI and Tools (defensive OSINT)
- `ashemag/human-atlas` (reference): Learning (anatomy explorer)
- `f/textream` (reference): AI and Tools (teleprompter)

### none
- `pingdotgg/t3code` (reject): Isolated workspaces and per-step approval as a pattern for local agent receipts (clean-room; do not install remote harness).
- `tyrasd/overpass-turbo` (reference): Maps need tile downloads (network); only geometry maths (turf, proj4, d3-geo) could serve an offline coordinate converter in ToolTote
- `leaflet/leaflet` (reference): Maps need tile downloads (network); only geometry maths (turf, proj4, d3-geo) could serve an offline coordinate converter in ToolTote
- `maplibre/maplibre-gl-js` (reference): Maps need tile downloads (network); only geometry maths (turf, proj4, d3-geo) could serve an offline coordinate converter in ToolTote
- `turfjs/turf` (reference): Maps need tile downloads (network); only geometry maths (turf, proj4, d3-geo) could serve an offline coordinate converter in ToolTote
- `proj4js/proj4js` (reference): Maps need tile downloads (network); only geometry maths (turf, proj4, d3-geo) could serve an offline coordinate converter in ToolTote
- `d3/d3-geo` (reference): Maps need tile downloads (network); only geometry maths (turf, proj4, d3-geo) could serve an offline coordinate converter in ToolTote
- `naptha/tesseract.js` (reference): Needs language-data download (network) and large wasm; reject for offline default; user-supplied bundle only
- `ffmpeg/ffmpeg` (reference): Build-time asset tools only
- `imagemagick/imagemagick` (reference): Build-time asset tools only
- `raspberrypifoundation/blockly` (reference): Visual blocks editor; large; idea only for a future coding course
- `peers/peerjs` (reject): WebRTC needs a signalling server (network); conflicts with local-only
- `en/actions` (reject): n/a
- `pxdritz1/BrainShake` (study): option map canvas
- `dexladder/dexladder` (study): none (no app fits)
- `Bear80140/charlie-app` (study): none (no app fits)
- `Vlone-p/password-checker` (study): none (no app fits)
- `nimrodyar/superwhite` (reference): link-only
- `stffnb/edentext` (reference): link-only
- `SureshS13/MyJot` (reference): link-only
- `Ahileesh/Rat-Surfers` (reference): link-only
- `AWAYRA/AWAYRA-WPF` (reference): link-only
- `BraveOPotato/fckSignups` (reference): link-only
- `crustyoldhuman/SSVidPlayer` (reference): link-only
- `Daniele-Tomassoni/peerino` (reference): link-only
- `dylan-sutton-chavez/edge-python` (reference): link-only
- `Erehr/curio` (reference): link-only
- `Erehr/curio-extension` (reference): link-only
- `Erehr/curio-plugins` (reference): link-only
- `jeonjw85/2FAC` (reference): link-only
- `kasimtmc/AirLink` (reference): link-only
- `nomoron28/lumina` (reference): link-only
- `ottp-contact/OTTP` (reference): link-only
- `profullstack/parklookup.com` (reference): link-only
- `seoyeon1123/tokenplant` (reference): link-only
- `thevalmarch/opalemu` (reference): link-only
- `thtbee/nectarlink` (reference): link-only
- `u-ninja/qlueprint` (reference): link-only
- `Virtastic/d2-web` (reference): link-only
- `webtools-cn/tools-site` (reference): link-only
- `Crosstalk-Solutions/project-nomad` (reference): none (no app fits)
- `reconurge/flowsint` (reference): none (no app fits)
- `Sahil98677/Contextual-Threat-Modeler` (reference): none (no app fits)
- `simplifaisoul/osiris` (reference): none (no app fits)
- `ashemag/human-atlas` (reference): none (no app fits)
- `f/textream` (reference): none (no app fits)
- `7h30th3r0n3/Raspyjack` (reference): pattern only
- `s0liton/MeshZero` (reference): pattern only
- `maxhayim/CardMesh` (reference): pattern only
- `mfiumara/meshscan-zero` (reference): pattern only
- `valleytechsolutions/Quartermaster` (reference): pattern only
- `hieuha/CardputerZero-Sondechase` (reference): pattern only
- `BruceDevices/CardputerZero` (reference): pattern only
- `andreahaku/zeroradio` (reference): pattern only
- `juliomauro/zerotrola` (reference): pattern only
- `unagisan69/Zerogotchi` (reference): pattern only
- `ankurCES/Lapis-Zero` (reference): pattern only
- `geo-tp/Retro-Zero` (reference): pattern only
- `glupusti/cardputer-zero-tools` (reference): pattern only
- `PocketAlert/CardputerZeroApp` (reference): pattern only
- `on-my-machine-works/kali-on-cardputerzero` (reference): pattern only
- `Sec-ant/zxing-wasm` (reject): pattern only
- `zxing-js/library` (reject): pattern only
- `mebjas/html5-qrcode` (reject): pattern only
- `zxing-cpp/zxing-cpp` (reference): pattern only
- `soldair/node-qrcode` (reference): pattern only
- `BlockchainCommons/bc-ur` (reference): pattern only
- `BlockchainCommons/URKit` (reference): pattern only
- `sz3/libcimbar` (reference): colour-matrix transfer for large files (backlog)
- `quiet/quiet-js` (reference): pattern only
- `quiet/quiet` (reference): pattern only
- `paullouisageneau/libdatachannel` (reference): pattern only
- `paullouisageneau/datachannel-wasm` (reference): pattern only
- `webtorrent/webtorrent` (reject): pattern only
- `daphtdazz/WebBLE` (reference): pattern only
- `thegecko/webbluetooth` (reference): pattern only
- `google/web-serial-polyfill` (reference): pattern only
- `jedisct1/libsodium.js` (reject): pattern only
- `jedisct1/libsodium` (reference): pattern only
- `cloudflare/circl` (reference): pattern only
- `crankyoldgit/IRremoteESP8266` (reference): AC state-based remote model (backlog)
- `IRMP-org/IRMP` (reference): pattern only
- `probonopd/irdb` (reject): pattern only
- `meshtastic/protobufs` (reference): pattern only
- `meshtastic/python` (reference): pattern only
- `meshtastic/js` (reference): pattern only
- `meshtastic/Meshtastic-Apple` (reference): pattern only
- `meshtastic/Meshtastic-Android` (reference): pattern only
- `meshtastic/firmware` (reference): pattern only
- `protobufjs/protobuf.js` (reject): pattern only
- `filebrowser/filebrowser` (reference): rooted-folder listing rules
- `gethomepage/homepage` (reference): pattern only
- `nicolargo/glances` (reference): metric list
- `cockpit-project/cockpit` (reference): pattern only
- `xtermjs/xterm.js` (reject): pattern only
- `tinyfilemanager/tinyfilemanager` (reject): pattern only
- `jhuckaby/webcamjs` (reject): pattern only
- `grandcat/zeroconf` (reference): pattern only
- `Kludex/starlette` (reference): pattern only
- `python-zeroconf/python-zeroconf` (reference): pattern only
- `flipperdevices/qFlipper` (reference): pattern only
- `bmorcelli/Launcher` (reference): pattern only
- `m5stack/M5Unified` (reference): pattern only
- `m5stack/M5Cardputer` (reference): pattern only
- `justcallmekoko/ESP32Marauder` (reference): pattern only

### noodle-nudge
- `TriptoAfsin/md-viewer-pwa` (study): private check-in framing
- `TriptoAfsin/md-viewer-pwa` (study): export
- `yash23082007/ai-depression-predictor` (study): private check-in framing
- `yash23082007/ai-depression-predictor` (study): export
- `Achyuth072/kagelin` (reference): private check-in framing
- `Achyuth072/kagelin` (reference): export
- `uglymike17/basic256` (reference): private check-in framing
- `uglymike17/basic256` (reference): export
- `chindaronit/Flux` (reference): private check-in framing
- `chindaronit/Flux` (reference): export
- `Areemi-app/aqueli` (reference): private check-in framing
- `Areemi-app/aqueli` (reference): export
- `naijagamerx/openplan.work` (reference): private check-in framing
- `naijagamerx/openplan.work` (reference): export
- `theMindDeveloper/KRNL0` (reference): private check-in framing
- `theMindDeveloper/KRNL0` (reference): export
- `vogelwild07/quill` (reference): private check-in framing
- `vogelwild07/quill` (reference): export
- `damofer/inkognitopdf` (reference): private check-in framing
- `damofer/inkognitopdf` (reference): export
- `gabiMaglia/PhotoCutOnline` (reference): private check-in framing
- `gabiMaglia/PhotoCutOnline` (reference): export
- `InlitX/streak` (reference): private check-in framing
- `InlitX/streak` (reference): export
- `saishmenon/unfold` (reference): private check-in framing
- `saishmenon/unfold` (reference): export
- `DaveyHert/dishylink` (reference): private check-in framing
- `DaveyHert/dishylink` (reference): export
- `DerYeger/noted` (reference): private check-in framing
- `DerYeger/noted` (reference): export
- `Eplisium/omega-journal` (reference): private check-in framing
- `Eplisium/omega-journal` (reference): export
- `fastrepl/hyprnote` (reference): private check-in framing
- `fastrepl/hyprnote` (reference): export
- `Hermes-Lekkas/Kalynt` (reference): private check-in framing
- `Hermes-Lekkas/Kalynt` (reference): export
- `HimaSphere/BetterStickies` (reference): private check-in framing
- `HimaSphere/BetterStickies` (reference): export
- `journiv/journiv-app` (reference): private check-in framing
- `journiv/journiv-app` (reference): export
- `oar06g/Atlas-Index` (reference): private check-in framing
- `oar06g/Atlas-Index` (reference): export
- `OlaProeis/ironPad` (reference): private check-in framing
- `OlaProeis/ironPad` (reference): export
- `p32929/let` (reference): private check-in framing
- `p32929/let` (reference): export
- `smaug6739/alexandrie` (reference): private check-in framing
- `smaug6739/alexandrie` (reference): export
- `sreegjl/timelines` (reference): private check-in framing
- `sreegjl/timelines` (reference): export
- `voraciousdev/octo` (reference): private check-in framing
- `voraciousdev/octo` (reference): export
- `Yamlink-Labs/yamlink` (reference): private check-in framing
- `Yamlink-Labs/yamlink` (reference): export
- `7aslann7/gradatlas` (reference): private check-in framing
- `7aslann7/gradatlas` (reference): export
- `aexhq/brain` (reference): private check-in framing
- `aexhq/brain` (reference): export
- `akshit-bansal11/open-tools` (reference): private check-in framing
- `akshit-bansal11/open-tools` (reference): export
- `cyberdeliaAI/kladje` (reference): private check-in framing
- `cyberdeliaAI/kladje` (reference): export
- `gnab/remark` (reference): private check-in framing
- `gnab/remark` (reference): export
- `hardikbansal31/sheep` (reference): private check-in framing
- `hardikbansal31/sheep` (reference): export
- `jobpare/cvgen` (reference): private check-in framing
- `jobpare/cvgen` (reference): export
- `OpenRootdev/tierlist-studio` (reference): private check-in framing
- `OpenRootdev/tierlist-studio` (reference): export
- `orbitalremnant/picoblog` (reference): private check-in framing
- `orbitalremnant/picoblog` (reference): export
- `rheme18/Hearth` (reference): private check-in framing
- `rheme18/Hearth` (reference): export
- `rysolv/markdown_ssg` (reference): private check-in framing
- `rysolv/markdown_ssg` (reference): export
- `tunabirgun/arf` (reference): private check-in framing
- `tunabirgun/arf` (reference): export
- `utsapoddar/engram` (reference): private check-in framing
- `utsapoddar/engram` (reference): export
- `VoidenHQ/voiden` (reference): private check-in framing
- `VoidenHQ/voiden` (reference): export
- `Abdo30004/LeafForge` (reference): private check-in framing
- `Abdo30004/LeafForge` (reference): export
- `felixrothhaupt/YOW` (reference): private check-in framing
- `felixrothhaupt/YOW` (reference): export
- `Jaysmito101/cgl` (reference): private check-in framing
- `Jaysmito101/cgl` (reference): export
- `light-cms/lightcms` (reference): private check-in framing
- `light-cms/lightcms` (reference): export
- `mrktsm/codecafe` (reference): private check-in framing
- `mrktsm/codecafe` (reference): export
- `Pr0xS/PixelDeck` (reference): private check-in framing
- `Pr0xS/PixelDeck` (reference): export
- `tra-sco/mermify` (reference): private check-in framing
- `tra-sco/mermify` (reference): export
- `ujaandas/oojsite` (reference): private check-in framing
- `ujaandas/oojsite` (reference): export
- `vr-patel/editmypdf` (reference): private check-in framing
- `vr-patel/editmypdf` (reference): export
- `zimobyte/ZimoRecorder` (reference): private check-in framing
- `zimobyte/ZimoRecorder` (reference): export

### omnevum
- `101arrowz/fflate` (study): [Adopt candidate, clean-room only] Tiny zip: multi-file backup export/import and a bundled "export all my data" for factory-reset safety
- `ajv-validator/ajv` (study): Schema-validate imported backups before applying; size is large, a 60-line validator may beat it
- `cure53/dompurify` (study): [Adopt candidate, clean-room only] Sanitise any user-supplied Markdown/HTML before render (innerHTML scope); Apache/MPL dual
- `cantoo-scribe/pdf-lib` (study): Local PDF fill/export (opt-out letters, inventory report) and read; pdf.js too large except lazy
- `mozilla/pdf.js` (study): Local PDF fill/export (opt-out letters, inventory report) and read; pdf.js too large except lazy
- `dexie/dexie.js` (reference): IndexedDB wrapper; apps use localStorage/IDB directly; idea: versioned schema migrations on update
- `moment/luxon` (study): Time-zone and duration maths; native Intl may suffice
- `validatorjs/validator.js` (reference): Input validators; native checks suffice
- `markdown-it/markdown-it` (study): Markdown render for notes/guides; Readability for "clean reading view" of pasted article text
- `mozilla/readability` (study): Markdown render for notes/guides; Readability for "clean reading view" of pasted article text
- `mjmirza/app-store-compliance` (reference): Conditional: store-readiness checklist only if Omnevum ever packages for stores; link only; non-open licence

### omni
- `yetone/magpie` (reference): Provider-pool routing; credential handling forbidden; study compatibility notes only if ever justified

### pennyplanner
- `mholt/papaparse` (study): [Adopt candidate, clean-room only] Streaming CSV parse with header detection for PennyPlanner import and TrendTracker; MIT

### pmquiz
- `monamijer/optimal` (study): spaced review rules
- `0xMassi/webclaw` (reference): spaced review rules
- `patrickudo2004/parchments` (reference): spaced review rules
- `SinghAbhinav04/Omni-Memory` (reference): spaced review rules
- `JustMeArt/Quantum-Computing-Roadmap` (reference): spaced review rules
- `bkingfilm/lapian-notes` (reference): spaced review rules
- `onemnemo/mnemo` (reference): spaced review rules
- `dinesh-git17/passfx` (reference): spaced review rules
- `lincketheo/Numstore` (reference): spaced review rules
- `Salehin-07/rconsole-ark` (reference): spaced review rules
- `vutruong1998/may` (reference): spaced review rules
- `doonoo/polyglot-game-master` (reference): spaced review rules
- `jaycho1214/lingoflix` (reference): spaced review rules
- `typst/typst` (reference): spaced review rules

### riffready-music-practice
- `coderline/alphatab` (reference): Guitar Pro/MusicXML parse+render+playback is the canonical engine; MPL-2.0 file-level copyleft, so adopt only as an unmodified vendored pin after size check (large with soundfont)
- `vexflow/vexflow` (study): Lightweight notation rendering; compare size against a small custom tab renderer
- `paulrosen/abcjs` (study): Lightweight notation rendering; compare size against a small custom tab renderer
- `opensheetmusicdisplay/opensheetmusicdisplay` (study): Lightweight notation rendering; compare size against a small custom tab renderer
- `rism-digital/verovio` (reference): Format knowledge only (LGPL/GPL, desktop or wasm-heavy); no code
- `fluidsynth/fluidsynth` (reference): Reference for SoundFont semantics
- `audiveris/audiveris` (reference): Format knowledge only (LGPL/GPL, desktop or wasm-heavy); no code
- `musescore/musescore` (reference): Format knowledge only (LGPL/GPL, desktop or wasm-heavy); no code
- `perlence/pyguitarpro` (reference): Format knowledge only (LGPL/GPL, desktop or wasm-heavy); no code
- `helge17/tuxguitar` (reference): Format knowledge only (LGPL/GPL, desktop or wasm-heavy); no code
- `tonejs/tone.js` (study): Metronome click scheduling on the audio clock, MIDI parse, small SoundFont synth for tab playback
- `tonejs/midi` (study): Metronome click scheduling on the audio clock, MIDI parse, small SoundFont synth for tab playback
- `spessasus/spessasynth` (study): Metronome click scheduling on the audio clock, MIDI parse, small SoundFont synth for tab playback
- `spotify/basic-pitch` (reference): Note-transcription model; too heavy, idea only: show detected note names under the tuner
- `ianprime0509/pitchy` (study): [Adopt candidate, clean-room only] Tiny McLeod pitch detector for the tuner and a "hit the note" meter
- `martijnversluis/chordsheetjs` (reference): Chord-sheet parse and transpose
- `bubiche/fretwork` (reference): Practice UX: draggable loop handles, per-track mixer, per-section progress, count-in, tab-synced cursor; server/desktop shells excluded
- `cgarst/majestictab` (reference): Practice UX: draggable loop handles, per-track mixer, per-section progress, count-in, tab-synced cursor; server/desktop shells excluded
- `lumbeecheraw75/tabvault` (reference): Practice UX: draggable loop handles, per-track mixer, per-section progress, count-in, tab-synced cursor; server/desktop shells excluded
- `louislam/its-mytabs` (reference): Practice UX: draggable loop handles, per-track mixer, per-section progress, count-in, tab-synced cursor; server/desktop shells excluded
- `paulobrandaodev/guitarlab` (reference): Practice UX: draggable loop handles, per-track mixer, per-section progress, count-in, tab-synced cursor; server/desktop shells excluded
- `tablatures/tablatures` (reference): Practice UX: draggable loop handles, per-track mixer, per-section progress, count-in, tab-synced cursor; server/desktop shells excluded
- `grawl/tabrender` (reference): Practice UX: draggable loop handles, per-track mixer, per-section progress, count-in, tab-synced cursor; server/desktop shells excluded
- `artemarius/pickhero` (reference): Practice UX: draggable loop handles, per-track mixer, per-section progress, count-in, tab-synced cursor; server/desktop shells excluded
- `monsterbat/score-player` (study): Single-HTML score player with loop, speed trainer, transposition and fretboard view: nearest existing pattern to RiffReady; read for single-file packaging
- `pjdoland/openvoicing` (study): Open bundle format (score, recording, sync map) and pitch-preserving slow-down synced to a recording
- `squarebow/orfeo` (reference): Wait-mode (play pauses until the right note), falling-notes view, per-bar loop and progress; MIDI-keyboard input via Web MIDI
- `kunalgehlot/opentiles` (reference): Wait-mode (play pauses until the right note), falling-notes view, per-bar loop and progress; MIDI-keyboard input via Web MIDI
- `offline-music-player/offline-music-player.github.io` (study): local audio file playback
- `kaikayy/multi-link-share` (reference): local audio file playback
- `FakharArrazi/Project-Playnck` (reference): local audio file playback
- `Ziuziuk-Denys/Nuvo` (reference): local audio file playback
- `cwittenberg/ricewm` (reference): local audio file playback
- `mechanicwb2-hub/spotify-taskbar-widget` (reference): local audio file playback
- `stemdeckapp/stemdeck` (reference): local audio file playback
- `appnice/smif` (reference): local audio file playback
- `arijit-debug/LyricalStudio` (reference): local audio file playback
- `Ernani1234/musike` (reference): local audio file playback
- `flawlesscode254/TubeGlass` (reference): local audio file playback
- `HunterGHall/vinyl` (reference): local audio file playback
- `joereynolds/metronome` (reference): local audio file playback
- `Juniper258/audioforge-player` (reference): local audio file playback
- `koel/koel` (reference): local audio file playback
- `njf520/airtime` (reference): local audio file playback
- `rohiitgit/ony` (reference): local audio file playback
- `shubham-pathak1/orca` (reference): local audio file playback
- `Vishwajit1610/Resonance` (reference): local audio file playback
- `AhmiDarrow/GuitarRemedy` (reference): local audio file playback
- `AhmiDarrow/RemedyPDF` (reference): local audio file playback
- `AhmiDarrow/SecretFolder` (reference): local audio file playback
- `AhmiDarrow/SecretSticky` (reference): local audio file playback
- `akshaynikhare/RealtimeClipboard` (reference): local audio file playback
- `JaySpiffy/IndexTTS-Workflow-Studio` (reference): local audio file playback
- `Majkey25/selia-lists` (reference): local audio file playback
- `mayrang/formdraft` (reference): local audio file playback
- `swole/stackboard` (reference): local audio file playback
- `tomwolfe/LivingTextbook` (reference): local audio file playback

### statsafari
- `josdejong/mathjs` (study): Expression parser (calculators) and descriptive stats/regression for StatSafari and TrendTracker; simple-statistics is small
- `simple-statistics/simple-statistics` (study): Expression parser (calculators) and descriptive stats/regression for StatSafari and TrendTracker; simple-statistics is small

### stepsleuth-steps
- `vishwa-vsr/Flow` (reference): link-only
- `roandejager/Hillock` (reference): link-only
- `arthurcornil/localtrack` (reference): link-only
- `pewdiepie-archdaemon/odysseus` (reference): link-only
- `ynnickw/adport` (reference): link-only
- `d4vid87/weatherdesk` (reference): link-only
- `hemanth/swanada` (reference): link-only
- `Naresh-Khatri/Coding-Ducks` (reference): link-only
- `Nx-Nass/Nasscad` (reference): link-only
- `Nx-Nass/Nasscad_4.2.7` (reference): link-only
- `shouvik12/devtv` (reference): link-only
- `VCoklat/AMR-WASM-Simulator` (reference): link-only
- `Virtastic/openmw-web` (reference): link-only
- `westpoint-io/mimik` (reference): link-only
- `BerkKilicoglu/google-health-fitbit-mcp` (reference): link-only
- `joexk1/JoeBro` (reference): link-only
- `jyotirawattech/flat-finder-codex` (reference): link-only
- `NanoNets/Graft` (reference): link-only
- `sparkinCreations/miniCycle` (reference): link-only
- `ARYAN007H/chess0` (reference): link-only
- `brunnojob/reporelief` (reference): link-only
- `divagr18/Cerno-Agentic-Local-Deep-Research` (reference): link-only
- `finnytech/omniscope-web` (reference): link-only
- `Hitheshkaranth/OpenTokenMonitor` (reference): link-only
- `script-it/json-views` (reference): link-only
- `aeonfun/aeon` (reference): link-only
- `balyakin/ssh-apphub` (reference): link-only
- `Berbadov/kriko` (reference): link-only
- `CodeInfinity1/Stram` (reference): link-only
- `DuckByte1337/duckcraft` (reference): link-only
- `Entelligentsia/grove` (reference): link-only
- `GantMan/timewarp` (reference): link-only
- `hsr88/envtunnel` (reference): link-only
- `idorozin/AgentPages` (reference): link-only
- `InkDOSHub/InkSoC` (reference): link-only
- `JayRGadekar/Vison` (reference): link-only
- `klipitkas/tunnl.gg` (reference): link-only
- `kotoxie/Gatwy` (reference): link-only
- `LetsLearntocodeforfun/Apollo-Running` (reference): link-only
- `MatiwosKebede/OpenTrainDNN` (reference): link-only
- `mbarlow/gdf` (reference): link-only
- `miuuyy/codex-chatgpt-web` (reference): link-only
- `mudler/LocalAI` (reference): link-only
- `niyankhadka/yantra` (reference): link-only
- `osdodo/lumireel` (reference): link-only
- `p32929/link_in_bio` (reference): link-only
- `samalstudios/jsglobe` (reference): link-only
- `Sav22999/savcomponents` (reference): link-only
- `subwaycookiecrunch/ketodisk` (reference): link-only
- `T-Crypt/replicator` (reference): link-only
- `taladb/taladb` (reference): link-only
- `WeSpeakEnglish/S3Feather` (reference): link-only
- `YuehaiTeam/cocogoat` (reference): link-only
- `Zulqarnain-cc34/NoterPiper` (reference): link-only
- `vicliu624/trail-mate` (reference): pattern only

### strength-tracker
- `ddebarr-gh/workout-app` (adapt): program templates
- `ddebarr-gh/workout-app` (adapt): 1RM-to-plates
- `CosmicDorito-25/SnackTax` (reference): program templates
- `CosmicDorito-25/SnackTax` (reference): 1RM-to-plates
- `OpenStrap/edge` (reference): program templates
- `OpenStrap/edge` (reference): 1RM-to-plates
- `Shriyans737/Forge-Fitness` (reference): program templates
- `Shriyans737/Forge-Fitness` (reference): 1RM-to-plates
- `ransomleak/training-application-security` (reference): program templates
- `ransomleak/training-application-security` (reference): 1RM-to-plates
- `ransomleak/training-security-awareness` (reference): program templates
- `ransomleak/training-security-awareness` (reference): 1RM-to-plates
- `victory-c/fitpet` (reference): program templates
- `victory-c/fitpet` (reference): 1RM-to-plates

### tooltote
- `cozmo/jsqr` (study): [Adopt candidate, clean-room only] QR make and scan locally (camera): ToolTote and GearGuardian labels; pick one scanner
- `nimiq/qr-scanner` (study): [Adopt candidate, clean-room only] QR make and scan locally (camera): ToolTote and GearGuardian labels; pick one scanner
- `kazuhikoarase/qrcode-generator` (study): [Adopt candidate, clean-room only] QR make and scan locally (camera): ToolTote and GearGuardian labels; pick one scanner
- `daninet/hash-wasm` (study): Streaming hashes of large files; small wasm
- `kpdecker/jsdiff` (study): [Adopt candidate, clean-room only] Text diff for DecisionDesk revision history and ToolTote
- `convert-units/convert-units` (study): [Adopt candidate, clean-room only] Unit conversion tables for ToolTote and recipe unit toggle
- `googlechromelabs/squoosh` (study): In-browser image compress/resize to keep per-app size budgets; wasm codecs
- `jamsinclair/jsquash` (study): In-browser image compress/resize to keep per-app size budgets; wasm codecs
- `sindresorhus/file-type` (study): Magic-byte detection for file-type check
- `gchq/cyberchef` (study): Operation-pipeline ("recipe") UX and tool list for ToolTote; it-tools GPL-3.0 so ideas only
- `iib0011/omni-tools` (study): Operation-pipeline ("recipe") UX and tool list for ToolTote; it-tools GPL-3.0 so ideas only
- `corentinth/it-tools` (reference): Operation-pipeline ("recipe") UX and tool list for ToolTote; it-tools GPL-3.0 so ideas only

### trendtracker
- `openrefine/openrefine` (study): Facet and cluster to clean messy CSV columns before charting; ideas only (BSD, Java)

### ts-dash
- `aks-666888/annual-report` (study): print-safe chart patterns
- `aks-666888/annual-report` (study): year-in-review
- `Aadish14/pdf-monoprint` (study): print-safe chart patterns
- `Aadish14/pdf-monoprint` (study): year-in-review
- `eatmydata-org/eatmydata` (reference): print-safe chart patterns
- `eatmydata-org/eatmydata` (reference): year-in-review
- `SouravRoy-ETL/duckle` (reference): print-safe chart patterns
- `SouravRoy-ETL/duckle` (reference): year-in-review
- `anqlproject/anql` (reference): print-safe chart patterns
- `anqlproject/anql` (reference): year-in-review
- `jeffhajewski/latticedb` (reference): print-safe chart patterns
- `jeffhajewski/latticedb` (reference): year-in-review
- `kuku-mom/kuku` (reference): print-safe chart patterns
- `kuku-mom/kuku` (reference): year-in-review
- `michiosw/oamc` (reference): print-safe chart patterns
- `michiosw/oamc` (reference): year-in-review
- `Biggest-Bee/Strand` (reference): print-safe chart patterns
- `Biggest-Bee/Strand` (reference): year-in-review
- `Damien-Esilv/GlassFolio` (reference): print-safe chart patterns
- `Damien-Esilv/GlassFolio` (reference): year-in-review
- `HellterEnjoy/Lilo` (reference): print-safe chart patterns
- `HellterEnjoy/Lilo` (reference): year-in-review
- `intentweave/intentweave` (reference): print-safe chart patterns
- `intentweave/intentweave` (reference): year-in-review
- `bastienwirtz/homer` (reference): print-safe chart patterns
- `bastienwirtz/homer` (reference): year-in-review
- `casahome2000/graphmyanything` (reference): print-safe chart patterns
- `casahome2000/graphmyanything` (reference): year-in-review
- `codeAesthetic/twinscope` (reference): print-safe chart patterns
- `codeAesthetic/twinscope` (reference): year-in-review
- `erensh27/CodeMappr` (reference): print-safe chart patterns
- `erensh27/CodeMappr` (reference): year-in-review
- `Fins1600/weekaroo` (reference): print-safe chart patterns
- `Fins1600/weekaroo` (reference): year-in-review
- `klncgty/Leaklens` (reference): print-safe chart patterns
- `klncgty/Leaklens` (reference): year-in-review
- `linxiv-dev/linXiv` (reference): print-safe chart patterns
- `linxiv-dev/linXiv` (reference): year-in-review
- `moshiur-hridoy/OdoDash` (reference): print-safe chart patterns
- `moshiur-hridoy/OdoDash` (reference): year-in-review
- `tesserato/Scatters` (reference): print-safe chart patterns
- `tesserato/Scatters` (reference): year-in-review
- `alcastelo/github-tail` (reference): print-safe chart patterns
- `alcastelo/github-tail` (reference): year-in-review
- `apoorvdarshan/github-readme-contribution-merger` (reference): print-safe chart patterns
- `apoorvdarshan/github-readme-contribution-merger` (reference): year-in-review
- `CaviraOSS/LongMemory` (reference): print-safe chart patterns
- `CaviraOSS/LongMemory` (reference): year-in-review
- `codician-team/growmos` (reference): print-safe chart patterns
- `codician-team/growmos` (reference): year-in-review
- `D4RKGEEK/blare` (reference): print-safe chart patterns
- `D4RKGEEK/blare` (reference): year-in-review
- `danyblitz-bit/site-auditor` (reference): print-safe chart patterns
- `danyblitz-bit/site-auditor` (reference): year-in-review
- `estebanrfp/dVoting` (reference): print-safe chart patterns
- `estebanrfp/dVoting` (reference): year-in-review
- `gazzycodes/knot` (reference): print-safe chart patterns
- `gazzycodes/knot` (reference): year-in-review
- `GeRiY/callgraph` (reference): print-safe chart patterns
- `GeRiY/callgraph` (reference): year-in-review
- `hemanth/sysd` (reference): print-safe chart patterns
- `hemanth/sysd` (reference): year-in-review
- `JKc66/whats_recall` (reference): print-safe chart patterns
- `JKc66/whats_recall` (reference): year-in-review
- `Keutonim/Synapse` (reference): print-safe chart patterns
- `Keutonim/Synapse` (reference): year-in-review
- `LuigiMurru/morph` (reference): print-safe chart patterns
- `LuigiMurru/morph` (reference): year-in-review
- `nmdra/notebrain-cli` (reference): print-safe chart patterns
- `nmdra/notebrain-cli` (reference): year-in-review
- `PinkR1ver/vibe-roast` (reference): print-safe chart patterns
- `PinkR1ver/vibe-roast` (reference): year-in-review
- `relaydeck/relaydeck` (reference): print-safe chart patterns
- `relaydeck/relaydeck` (reference): year-in-review
- `rowboatlabs/rowboat` (reference): print-safe chart patterns
- `rowboatlabs/rowboat` (reference): year-in-review
- `The-Incredible-Gamma-Man/HomeLab_Dashboard_MCP_Integrated` (reference): print-safe chart patterns
- `The-Incredible-Gamma-Man/HomeLab_Dashboard_MCP_Integrated` (reference): year-in-review
- `Vindettobkb/CodeGraphy-Desktop` (reference): print-safe chart patterns
- `Vindettobkb/CodeGraphy-Desktop` (reference): year-in-review
- `meshtastic/web` (reference): pattern only


## Top actionable (adopt or adapt, spread across groups)


## App gaps (zero adopt, adapt, or study)

- `done-depot` (Health and Habits): TickleTodo Tasks
- `fifa-wc-sim` (Home and Gear): WorldCupWizard Predictions
- `humhaven-radio` (Health and Habits): HumHaven Radio

## Reverse search

- Misses fixed (forward pass had already scored most): 0

### Sample rows (ai-path and hub)

- Hub in targets: `hub` (40 apps).
- `emrealtindag/ai-path` → `process-pilot`: **study** — Syllabus roadmap for future Learning-group math and robotics courses; not adoptable scanned content; improves course planning only.
- `emrealtindag/ai-path` → `hub`: **no_fit** — Reviewed: roadmap is for course apps, not navigation or PWA.

## Licence demotions (live GitHub check)

- `wshobson/agents` → `repo-radar` (was adapt): Demoted: GitHub API repo check failed (401).
- `donchitos/claude-code-game-studios` → `rog-game-finder` (was adapt): Demoted: GitHub API repo check failed (401).
- `donchitos/claude-code-game-studios` → `codex-ludus` (was adapt): Demoted: GitHub API repo check failed (401).
- `jakubkrehel/skills` → `builder` (was adapt): Demoted: GitHub API repo check failed (401).
- `googlechrome/lighthouse` → `ts-dash` (was adapt): Demoted: GitHub API repo check failed (401).
- `googlechrome/lighthouse` → `modeltab` (was adapt): Demoted: GitHub API repo check failed (401).
- `googlechrome/lighthouse` → `repo-radar` (was adopt): Demoted: GitHub API repo check failed (401).
- `googlechrome/lighthouse` → `hub` (was adopt): Demoted: GitHub API repo check failed (401).
- `googlechrome/lighthouse` → `builder` (was adopt): Demoted: GitHub API repo check failed (401).
- `nutlope/hallmark` → `builder` (was adapt): Demoted: GitHub API repo check failed (401).
- `block/buzz` → `intelinsight` (was adapt): Demoted: GitHub API repo check failed (401).
- `cathrynlavery/diagram-design` → `hub` (was adapt): Demoted: GitHub API repo check failed (401).
- `cursor/plugins` → `repo-radar` (was adapt): Demoted: GitHub API repo check failed (401).
- `millwright-labs/minto-pyramid-skill` → `intelinsight` (was adapt): Demoted: GitHub API repo check failed (401).
- `kaankiziltug/logo-design-skill` → `modeltab` (was adapt): Demoted: GitHub API repo check failed (401).
- `shadcn/improve` → `repo-radar` (was adapt): Demoted: GitHub API repo check failed (401).
- `microsoft/cuawright` → `builder` (was adapt): Demoted: GitHub API repo check failed (401).
- `ossf/scorecard` → `repo-radar` (was adapt): Demoted: GitHub API repo check failed (401).
- `voltagent/awesome-design-md` → `hub` (was adapt): Demoted: GitHub API repo check failed (401).
- `humanlayer/12-factor-agents` → `repo-radar` (was adapt): Demoted: GitHub API repo check failed (401).
- `google-labs-code/design.md` → `hub` (was adapt): Demoted: GitHub API repo check failed (401).
- `headroomlabs-ai/headroom` → `modeltab` (was adapt): Demoted: GitHub API repo check failed (401).
- `jonimmswordpressdev/claude-dashboard` → `ts-dash` (was adapt): Demoted: GitHub API repo check failed (401).
- `jonimmswordpressdev/claude-dashboard` → `modeltab` (was adapt): Demoted: GitHub API repo check failed (401).
- `nolabs-ai/nono` → `intelinsight` (was adapt): Demoted: GitHub API repo check failed (401).
- … and 219 more

## Duplicate repo basenames

- `skills`: distinct_repos (10 rows)
- `agent-skills`: distinct_repos (3 rows)
- `container`: distinct_repos (2 rows)
- `lumina`: distinct_repos (2 rows)
- `plugins`: distinct_repos (2 rows)
- `flutter`: distinct_repos (2 rows)
- `claude-skills`: distinct_repos (2 rows)
- `server`: distinct_repos (2 rows)
- `orca`: distinct_repos (2 rows)
- `odysseus`: distinct_repos (2 rows)
