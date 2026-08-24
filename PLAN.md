# MtGDecks — Architecture & Build Plan

A comprehensive, FOSS, offline-first Magic: The Gathering deck-builder.

> **Status:** Plan for review. No application code written yet.
> Review this doc; once approved we build in the phased order below.

---

## 1. Goals & non-goals

**Goals**
- Local-first web app: runs entirely on your machine, no accounts, no external server required (except Scryfall's image CDN on demand).
- Powerful card browsing/search over the full English card pool (the 526 MB Scryfall *Default Cards* bulk file).
- Deck building & editing for **60-card constructed** formats with optional legality validation.
- "Comprehensive" analytics: mana curve, color/type/rarity breakdowns, opening-hand probabilities, deck pricing.
- Import/export: plain text, MTG Arena, native JSON.

**Non-goals (for now)**
- Commander/EDH, Limited, multiplayer, online sync, user accounts.
- Local image hosting (we use Scryfall CDN URLs; offline-image cache is a later option).
- Realtime price feeds (we use prices baked into the bulk file; refreshed on re-import).

---

## 2. Tech stack

| Layer | Choice |
|---|---|
| Frontend | **SvelteKit** (TypeScript), Vite |
| Backend | **FastAPI** (Python 3.12+), Uvicorn |
| Data store | **SQLite** with **FTS5** full-text index |
| Python tooling | **uv** (deps, venv, locking) |
| JS tooling | **pnpm** |
| Repo | Monorepo |
| License | **AGPL-3.0** |
| Card images | Scryfall CDN URLs (`image_uris`), loaded on demand |

---

## 3. Monorepo layout

```
MtGDecks/
├─ LICENSE                      # AGPL-3.0
├─ README.md
├─ PLAN.md                      # this file
├─ .gitignore                   # incl. .claude/, venvs, node_modules, *.db, bulk json
├─ data/
│  └─ en-cards-*.json           # Scryfall bulk file (gitignored)
├─ backend/
│  ├─ pyproject.toml            # uv-managed
│  ├─ uv.lock
│  ├─ app/
│  │  ├─ main.py                # FastAPI app + CORS for local dev
│  │  ├─ db.py                  # SQLite connection, pragmas
│  │  ├─ models.py             # Pydantic response/request schemas
│  │  ├─ search/
│  │  │  ├─ parser.py           # Scryfall-style query -> AST
│  │  │  └─ compiler.py         # AST -> parameterized SQL
│  │  ├─ routers/
│  │  │  ├─ cards.py            # /cards, /cards/{id}, /sets
│  │  │  ├─ decks.py            # CRUD, import/export
│  │  │  └─ analysis.py         # curve, probabilities, pricing
│  │  ├─ deckrules.py           # per-format legality validation
│  │  └─ analytics.py           # hypergeometric math, aggregations
│  ├─ scripts/
│  │  └─ ingest.py              # stream 526MB JSON -> SQLite (+FTS5)
│  └─ tests/
└─ frontend/
   ├─ package.json              # pnpm
   ├─ svelte.config.js
   ├─ vite.config.ts            # proxy /api -> FastAPI in dev
   └─ src/
      ├─ lib/
      │  ├─ api.ts              # typed fetch client
      │  ├─ stores/             # decks, search state (Svelte stores)
      │  └─ components/         # CardTile, CardGrid, DeckPanel, CurveChart, FilterBar, QueryBox...
      └─ routes/
         ├─ +page.svelte        # search/browse
         ├─ decks/+page.svelte  # deck list
         └─ decks/[id]/+page.svelte  # deck editor + analytics
```

A small root script (`make`/`justfile` or `npm`-style scripts) will run ingest + both dev servers.

---

## 4. Data ingestion

The bulk file is a flat JSON array — **one entry per *printing*** (English-preferred), so reprints appear multiple times (~116k printings of ~31k unique cards). We ingest every printing, then **deduplicate at query time** via the `unique` param (`cards` = one representative/newest printing per `oracle_id`, the default; `prints` = every printing). 526 MB is too large for `json.load`, so:

- **Stream-parse** with `ijson` (`ijson.items(f, 'item')`) — constant memory.
- Insert in batched transactions (e.g. 5k rows) for speed.
- Idempotent: ingest drops & rebuilds tables, so re-running on a newer bulk file just refreshes everything.
- Runs as `uv run python scripts/ingest.py data/en-cards-*.json`.
- **Skips non-playable objects** (`EXCLUDE_NONPLAYABLE` in `ingest.py`). The
  rule is the app's source of truth: a card is kept only if it is `legal` or
  `restricted` in at least one **supported deck format** (standard, pioneer,
  modern, legacy, vintage, pauper). This single check removes tokens, emblems,
  planes, schemes, and `Card` placeholders (all `not_legal` everywhere) *and*
  silver-bordered un-set, digital-only Alchemy, playtest, ante, and conspiracy
  cards — while keeping Commander-only cards (Legacy/Vintage-legal), restricted
  cards (Black Lotus), and eternal-legal Unfinity reprints. ~10.2k of ~116k rows
  filtered → ~105.6k kept. Keep `SUPPORTED_FORMATS` in sync with the deck rules.

### Card fields we extract (others kept in a raw JSON blob)
Promoted to typed columns for fast filtering/sorting:
`id, oracle_id, name, set, set_name, collector_number, rarity, lang,
mana_cost, cmc, type_line, oracle_text, power, toughness, loyalty,
colors (json), color_identity (json), keywords (json),
legalities (json), image_uris (json), prices (json), released_at, layout`

Plus `data` = the full original card object (so nothing is lost; double-faced cards' `card_faces` stay accessible).

> **Double-faced/split cards:** `card_faces[]` text is indexed into FTS so searches hit both faces. A compact `faces` column stores per-face display data (name, cost, type, text, P/T, image). The UI then: shows a **flip button** for cards whose two faces have distinct images (transform, modal DFC, double-faced token, reversible, art series), and renders **both faces' text** for single-image multi-face cards (split, adventure, flip). Cards with no faces render normally.

---

## 5. Database schema (SQLite)

```sql
-- core
CREATE TABLE cards (
  id            TEXT PRIMARY KEY,         -- scryfall id
  oracle_id     TEXT,
  name          TEXT NOT NULL,
  set_code      TEXT NOT NULL,
  set_name      TEXT,
  collector_number TEXT,
  rarity        TEXT,
  mana_cost     TEXT,
  cmc           REAL,
  type_line     TEXT,
  oracle_text   TEXT,
  power         TEXT,                     -- text: '*', '1+*' exist
  toughness     TEXT,
  loyalty       TEXT,
  colors        TEXT,                     -- json array
  color_identity TEXT,                    -- json array
  keywords      TEXT,                     -- json array
  legalities    TEXT,                     -- json object
  image_uris    TEXT,                     -- json object
  prices        TEXT,                     -- json object
  released_at   TEXT,
  layout        TEXT,
  data          TEXT                      -- full original json
);
CREATE INDEX idx_cards_name ON cards(name);
CREATE INDEX idx_cards_set  ON cards(set_code);
CREATE INDEX idx_cards_cmc  ON cards(cmc);

-- full text search (external-content FTS5 over name + oracle_text + type_line)
CREATE VIRTUAL TABLE cards_fts USING fts5(
  name, oracle_text, type_line, content='cards', content_rowid='rowid'
);

-- sets (derived during ingest)
CREATE TABLE sets (code TEXT PRIMARY KEY, name TEXT, released_at TEXT, card_count INT);

-- decks
CREATE TABLE decks (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  format TEXT,                            -- 'standard'|'modern'|... or 'freeform'
  enforce_legality INTEGER DEFAULT 0,     -- per-deck validation toggle
  notes TEXT,
  created_at TEXT, updated_at TEXT
);
CREATE TABLE deck_cards (
  deck_id INTEGER REFERENCES decks(id) ON DELETE CASCADE,
  card_id TEXT REFERENCES cards(id),
  board   TEXT NOT NULL,                  -- 'main' | 'side'
  qty     INTEGER NOT NULL,
  PRIMARY KEY (deck_id, card_id, board)
);
```

---

## 6. Search — both modes share one compiler

A SvelteKit **FilterBar** (dropdowns/sliders) and a **QueryBox** (text) both produce the same internal filter representation, compiled to parameterized SQL. Power users can type; everyone else can click.

### Scryfall-style query syntax (subset, extensible)
| Token | Meaning | Example |
|---|---|---|
| bare word | name/oracle text (FTS) | `bolt` |
| `c:` / `color:` | colors (`rg`, `w`, `colorless`) | `c:rg` |
| `id:` | color identity | `id<=rg` |
| `t:` / `type:` | type line contains | `t:creature` |
| `o:` / `oracle:` | oracle text contains | `o:"draw a card"` |
| `cmc` / `mv` | mana value compare | `cmc<=3`, `mv=4` |
| `pow` / `tou` | power/toughness compare | `pow>=4` |
| `r:` / `rarity:` | rarity | `r:mythic` |
| `s:` / `set:` | set code | `s:mh3` |
| `f:` / `legal:` | format legality | `f:modern` |
| `is:` | flags (`is:split`, `is:dfc`) | `is:dfc` |
| `-` prefix | negation | `-t:land` |
| `or`, `( )` | boolean grouping | `t:goblin or t:elf` |

Implemented as: **tokenizer → recursive-descent parser → AST → SQL compiler** with bound parameters (no string interpolation; injection-safe). Comparison ops (`< <= = >= >`) supported on numeric fields. Unknown tokens fall back to FTS name/text match.

---

## 7. Deck building & validation

**Formats supported:** `standard, pioneer, modern, legacy, vintage, pauper` (+ `freeform`).

`enforce_legality` is **per-deck**. When on, `deckrules.py` checks:
- **Deck size:** main ≥ 60; sideboard ≤ 15.
- **Copy limit:** ≤ 4 of any card by name, except basic lands (and cards whose text says "any number").
- **Format legality:** every card's `legalities[format]` must be `legal` (not `banned`/`not_legal`/`restricted`). Vintage restricted = max 1.
- Results returned as a structured list of warnings/errors; UI shows them live. When off, building is unrestricted (brewing mode).

---

## 8. Analytics

All computed server-side from a deck's resolved cards; rendered as charts/tables in the editor.

- **Mana curve:** count by `cmc` bucket (0,1,2,3,4,5,6,7+), excluding lands. Color breakdown via pip counts parsed from `mana_cost`.
- **Type / rarity distribution:** group by primary type (Creature/Instant/…); rarity mix.
- **Opening-hand probabilities:** hypergeometric distribution — odds of drawing *k* of a chosen group (e.g. lands, a named card) in the opening 7 and by turn *N* (on the play/draw). Pure-Python `math.comb`, no deps.
  - `P(X≥k) = 1 − Σ hypergeom(deck_size, successes, hand_size, i) for i<k`
- **Pricing totals:** sum `prices.usd` (and `usd_foil`) across the deck; flag cards with missing prices. Note prices reflect the bulk file's snapshot date.

---

## 9. Import / export

| Format | Import | Export | Notes |
|---|---|---|---|
| **Plain text** | ✅ | ✅ | `4 Lightning Bolt`, blank line / `Sideboard` separates boards. Name→card_id resolved against DB (prefers a printing; reports ambiguous/unknown). |
| **MTG Arena** | ✅ | ✅ | `4 Lightning Bolt (2X2) 117` — uses set code + collector number for exact printing. |
| **Native JSON** | ✅ | ✅ | Full-fidelity round-trip of a deck (ids, qty, board, format, notes). |

---

## 10. Backend API (FastAPI)

```
GET  /api/cards?q=<query>&page=&page_size=&sort=     # unified search (filters or syntax)
GET  /api/cards/{id}                                  # full card
GET  /api/sets                                        # set list
GET  /api/decks                                       # list
POST /api/decks                                       # create
GET  /api/decks/{id}                                  # deck + resolved cards
PUT  /api/decks/{id}                                  # update (name/format/toggle/notes)
POST /api/decks/{id}/cards                            # add/update/remove entries
GET  /api/decks/{id}/validate                         # legality report
GET  /api/decks/{id}/analysis                         # curve, types, probs, price
POST /api/decks/import                                # body: {format, text}  -> deck
GET  /api/decks/{id}/export?format=text|arena|json
```
Pydantic models for all responses; auto OpenAPI docs at `/docs`. CORS allows the SvelteKit dev origin; in a packaged build FastAPI can also serve the built frontend.

---

## 11. Frontend (SvelteKit)

- **Browse page:** FilterBar + QueryBox → CardGrid (virtualized for large result sets) → CardTile (Scryfall CDN image, lazy-loaded) → click for detail + "add to deck".
- **Deck editor:** mainboard/sideboard columns with quantity steppers, live validation banner (if toggle on), analytics sidebar (curve chart, type pie, probability calculator, price total), import/export buttons.
- **State:** Svelte stores for active deck and search; typed `api.ts` client.
- **Images:** `<img loading="lazy" src={card.image_uris.normal}>` straight from Scryfall — zero local storage.

---

## 12. Tooling & dev workflow

```bash
# one-time
uv sync                        # backend deps (in backend/)
pnpm install                   # frontend deps (in frontend/)
uv run python backend/scripts/ingest.py data/en-cards-*.json   # build cards.db

# dev (two terminals or one script)
uv run uvicorn app.main:app --reload --port 8000   # backend
pnpm --dir frontend dev                             # frontend (proxies /api -> :8000)
```

`.gitignore` includes: `.claude/`, `.venv/`, `node_modules/`, `*.db`, `data/*.json`, build output.

---

## 13. Phased roadmap

1. **Repo scaffold** — monorepo, `uv`/`pnpm` init, LICENSE (AGPL-3.0), `.gitignore`, README, `git init`.
2. **Data layer** — SQLite schema + `ingest.py`; verify card counts & a few sample queries. *(Provable milestone.)*
3. **Search backend** — query parser/compiler + `/api/cards` + `/api/sets`; tests for the grammar.
4. **Browse UI** — FilterBar/QueryBox + CardGrid + detail; end-to-end search working.
5. **Decks backend** — CRUD, deck_cards, import/export, validation.
6. **Deck editor UI** — build/edit, boards, live validation toggle.
7. **Analytics** — curve/types/probabilities/pricing endpoints + charts.
8. **Polish** — README/setup docs, packaging (optional single-command run), tests.

---

## 14. Open questions for you

1. **Charts:** any preference for the charting lib (e.g. lightweight `LayerChart`/`d3` vs. a prebuilt lib), or leave to my discretion?
2. **Single-command run:** want a `justfile`/`make`-style task runner, or plain documented commands?
3. **Bulk-file location:** OK to move `en-cards-*.json` into `data/` (gitignored), or keep it at repo root?
4. **Re-import/refresh:** want a small "check Scryfall for a newer bulk file" helper later, or is manual re-download fine?
5. **Packaging:** is "run two dev commands" acceptable, or do you want a single packaged app (FastAPI serving the built Svelte) as an end goal?
```
