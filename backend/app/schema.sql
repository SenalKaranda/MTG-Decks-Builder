-- MtGDecks SQLite schema
-- Card columns are promoted from the Scryfall card object for fast filtering;
-- the full original object is retained in `cards.data` so nothing is lost.

PRAGMA journal_mode = WAL;
-- Foreign keys are managed per-connection (see db.connect). They are turned OFF
-- around a re-ingest so dropping `cards` doesn't cascade into `deck_cards`.

----------------------------------------------------------------------
-- Cards
----------------------------------------------------------------------
DROP TABLE IF EXISTS cards;
CREATE TABLE cards (
  rowid            INTEGER PRIMARY KEY,
  id               TEXT UNIQUE NOT NULL,   -- scryfall id
  oracle_id        TEXT,
  name             TEXT NOT NULL,
  set_code         TEXT NOT NULL,
  set_name         TEXT,
  collector_number TEXT,
  rarity           TEXT,
  lang             TEXT,
  mana_cost        TEXT,
  cmc              REAL,
  type_line        TEXT,
  oracle_text      TEXT,
  power            TEXT,                    -- text: '*', '1+*' exist
  toughness        TEXT,
  loyalty          TEXT,
  colors           TEXT,                    -- json array
  color_identity   TEXT,                    -- json array
  keywords         TEXT,                    -- json array
  legalities       TEXT,                    -- json object
  image_uris       TEXT,                    -- json object (may be null for DFCs)
  prices           TEXT,                    -- json object
  released_at      TEXT,
  layout           TEXT,
  full_art         INTEGER,                 -- 1 if the card has a full-art treatment
  border_color     TEXT,                    -- black/white/borderless/silver/gold
  textless         INTEGER,                 -- 1 if the printing has no rules text
  faces_text       TEXT,                    -- concatenated card_faces names+text for FTS
  faces            TEXT,                    -- compact json array of per-face display fields (or null)
  finishes         TEXT,                    -- json array of available finishes: foil/nonfoil/etched
  data             TEXT                     -- full original json
);
CREATE INDEX idx_cards_name ON cards(name);
CREATE INDEX idx_cards_set  ON cards(set_code);
CREATE INDEX idx_cards_cmc  ON cards(cmc);
CREATE INDEX idx_cards_rarity ON cards(rarity);

----------------------------------------------------------------------
-- Full-text search (external content over cards)
----------------------------------------------------------------------
DROP TABLE IF EXISTS cards_fts;
CREATE VIRTUAL TABLE cards_fts USING fts5(
  name, oracle_text, type_line, faces_text,
  content='cards', content_rowid='rowid'
);

----------------------------------------------------------------------
-- Sets (derived during ingest)
----------------------------------------------------------------------
DROP TABLE IF EXISTS sets;
CREATE TABLE sets (
  code        TEXT PRIMARY KEY,
  name        TEXT,
  released_at TEXT,
  card_count  INTEGER
);

----------------------------------------------------------------------
-- Decks
----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS decks (
  id               INTEGER PRIMARY KEY,
  name             TEXT NOT NULL,
  format           TEXT DEFAULT 'freeform',
  enforce_legality INTEGER DEFAULT 0,
  has_sideboard    INTEGER NOT NULL DEFAULT 1,
  notes            TEXT,
  created_at       TEXT,
  updated_at       TEXT
);

CREATE TABLE IF NOT EXISTS deck_cards (
  deck_id INTEGER NOT NULL REFERENCES decks(id) ON DELETE CASCADE,
  card_id TEXT NOT NULL REFERENCES cards(id),
  board   TEXT NOT NULL,                    -- 'main' | 'side'
  qty     INTEGER NOT NULL,
  PRIMARY KEY (deck_id, card_id, board)
);
