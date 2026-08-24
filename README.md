# MtGDecks

A comprehensive, **FOSS**, offline-first Magic: The Gathering deck builder.
SvelteKit + FastAPI + SQLite, running entirely on your machine.

> **License:** AGPL-3.0-or-later. See [LICENSE](LICENSE).
> **Architecture & roadmap:** see [PLAN.md](PLAN.md).

## Status

| Phase | What | State |
|------|------|-------|
| 1 | Repo scaffold | ✅ done |
| 2 | Data layer (SQLite + FTS5 ingest) | ✅ done |
| 3 | Search backend (query syntax + API) | ✅ done |
| 4 | Browse UI | ✅ done |
| 5 | Decks backend (CRUD, import/export, validation) | ✅ done |
| 6 | Deck editor UI | ✅ done |
| 7 | Analytics (curve, types, probabilities, pricing) | ✅ done |
| 8 | Polish & docs | ⏳ next |

## Prerequisites

- **Python ≥ 3.12** and [**uv**](https://docs.astral.sh/uv/) (`pip install uv`)
- **Node ≥ 20** and **pnpm** (for the frontend, added in Phase 4)
- The Scryfall **Default Cards** bulk JSON (English). Download from
  <https://scryfall.com/docs/api/bulk-data> and place it in `data/`.

## Setup

```bash
# 1. Backend dependencies + virtual env
cd backend
uv sync

# 2. Build the local card database from the bulk file
#    (auto-detects data/*cards*.json, or pass a path explicitly)
uv run python scripts/ingest.py
#    -> writes data/cards.db  (~115k cards, ~840 MB)
```

The ingest is **idempotent**: re-running it on a newer bulk file fully
refreshes card data while leaving any saved decks intact.

## Running (dev)

> Two commands, two terminals. The frontend dev server proxies `/api` to the
> backend, so start the backend first.

```bash
# Terminal 1 — backend API at http://localhost:8000 (docs at /docs)
cd backend
uv run uvicorn app.main:app --reload --port 8000

# Terminal 2 — frontend at http://localhost:5173
cd frontend
pnpm install   # first time
pnpm dev
```

## Project layout

```
backend/    FastAPI app, SQLite ingest, search/deck/analysis logic
frontend/   SvelteKit UI (Phase 4+)
data/       bulk JSON + cards.db   (gitignored)
PLAN.md     full architecture & design decisions
```

## API

Once the backend is running, interactive docs live at <http://localhost:8000/docs>.

| Endpoint | Purpose |
|---|---|
| `GET /api/cards?q=…&page=&page_size=&sort=&unique=` | Search cards |
| `GET /api/cards/{id}` | One card by Scryfall id |
| `GET /api/sets` | All sets (newest first) |
| `GET /api/decks` · `POST /api/decks` | List / create decks |
| `GET·PUT·DELETE /api/decks/{id}` | Read / update / delete a deck |
| `POST /api/decks/{id}/cards` | Add/update/remove a card (qty ≤ 0 removes) |
| `GET /api/decks/{id}/validate` | Legality & construction check |
| `GET /api/decks/{id}/analysis` | Curve, colors, types, rarity, odds, price |
| `POST /api/decks/import` | Import a text/Arena decklist → new deck |
| `GET /api/decks/{id}/export?format=text\|arena\|json` | Export a deck |
| `GET /api/health` | Liveness check |

`unique=cards` (default) returns one row per card; `unique=prints` returns every
printing. `sort` ∈ `name, cmc, cmc_desc, released, rarity, set`.

### Search query syntax

The `q` parameter accepts a Scryfall-style mini-language. A bare word matches
card name / oracle text / type. Combine terms with spaces (AND), `or`, `( )`,
and `-` (negate).

| Token | Meaning | Example |
|---|---|---|
| `c:` / `color:` | colors (`rg`, `c`=colorless, `m`=multi) | `c:rg`, `c<=w`, `c=ur` |
| `id:` | color identity | `id<=wu` |
| `t:` / `type:` | type line contains | `t:creature` |
| `o:` / `oracle:` | oracle text contains | `o:"draw a card"` |
| `cmc:` / `mv:` | mana value (`= != < <= > >=`) | `cmc<=3`, `mv=4` |
| `pow:` / `tou:` | power / toughness | `pow>=4`, `tou<2` |
| `r:` / `rarity:` | rarity | `r:mythic` |
| `s:` / `set:` | set code | `s:mh3` |
| `f:` / `legal:` | format legality | `f:modern` |
| `is:` | flags: `foil, nonfoil, etched, 1face, 2face, dfc, split, land, creature, spell, vanilla, …` | `is:foil`, `is:2face` |

Example: `t:creature c:r cmc<=2 f:modern -o:defender` — red creatures, MV ≤ 2,
Modern-legal, without “defender”.

## Configuration

- `MTGDECKS_DB` — override the SQLite path (default: `data/cards.db`).

## Card images

Images load on demand from Scryfall's CDN via each card's `image_uris`; no
images are stored locally. An internet connection is needed to display card
art (all other functionality is fully offline).

## Credits

- **Card data & images** — [Scryfall](https://scryfall.com) (bulk data + image CDN).
- **Mana / color symbols & card-type icons** — [Mana font](https://github.com/andrewgioia/mana)
  by Andrew Gioia (MIT). Bundled locally, so icons work offline.
- **Set / expansion symbols** — [Keyrune](https://github.com/andrewgioia/keyrune)
  by Andrew Gioia (MIT). Bundled locally.

Magic: The Gathering is © Wizards of the Coast. This is unofficial fan content;
not affiliated with or endorsed by Wizards of the Coast.
