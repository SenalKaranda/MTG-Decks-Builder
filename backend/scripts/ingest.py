"""Stream a Scryfall bulk JSON file into SQLite.

Usage:
    uv run python scripts/ingest.py [path/to/en-cards-*.json]

The file is a flat JSON array of card objects. It is far too large to load
with json.load(), so we stream it with ijson and insert in batched
transactions. The script is idempotent: it drops and rebuilds the card/set/FTS
tables on every run, so pointing it at a newer bulk file fully refreshes the
data while leaving any saved decks intact.
"""
from __future__ import annotations

import glob
import json
import sys
import time
from pathlib import Path

import ijson

# Allow running as `python scripts/ingest.py` from the backend/ dir.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.db import REPO_ROOT, apply_schema, connect, db_path  # noqa: E402

BATCH = 5000

# Non-playable card objects — tokens, emblems, art cards, and special-format
# pieces (Planechase planes, Archenemy schemes, Vanguard avatars) that can't go
# in a constructed deck — plus "Card"/"Card // Card" placeholders (Jumpstart
# front cards, World Championship bios, scene boxes). These are skipped at
# ingest so the searchable pool is real, deck-usable cards. Set
# EXCLUDE_NONPLAYABLE = False to keep everything (and re-run the ingest).
EXCLUDE_NONPLAYABLE = True

# Source of truth: a card belongs in this app only if it can legally go in a
# deck for one of the formats we support. If it is not legal (or restricted) in
# ANY of these, it is non-playable here and is skipped at ingest. This single
# rule subsumes tokens / emblems / planes / schemes / placeholders (all
# `not_legal` everywhere) as well as un-set, digital-only Alchemy, playtest,
# ante, and conspiracy cards.
# NOTE: keep SUPPORTED_FORMATS in sync with the deck formats the app supports.
SUPPORTED_FORMATS = ("standard", "pioneer", "modern", "legacy", "vintage", "pauper")
_PLAYABLE_STATUSES = {"legal", "restricted"}


def _is_nonplayable(card: dict) -> bool:
    legalities = card.get("legalities") or {}
    return not any(legalities.get(f) in _PLAYABLE_STATUSES for f in SUPPORTED_FORMATS)

COLUMNS = [
    "id", "oracle_id", "name", "set_code", "set_name", "collector_number",
    "rarity", "lang", "mana_cost", "cmc", "type_line", "oracle_text",
    "power", "toughness", "loyalty", "colors", "color_identity", "keywords",
    "legalities", "image_uris", "prices", "released_at", "layout",
    "full_art", "border_color", "textless",
    "faces_text", "faces", "finishes", "data",
]
_PLACEHOLDERS = ", ".join("?" for _ in COLUMNS)
_INSERT = f"INSERT OR REPLACE INTO cards ({', '.join(COLUMNS)}) VALUES ({_PLACEHOLDERS})"

# json-encoded columns: stored as TEXT containing JSON
_JSON_FIELDS = {"colors", "color_identity", "keywords", "legalities",
                "image_uris", "prices", "finishes"}


def _faces_text(card: dict) -> str:
    """Concatenate face names + oracle text so FTS hits both sides of DFCs."""
    faces = card.get("card_faces")
    if not faces:
        return ""
    parts: list[str] = []
    for face in faces:
        for key in ("name", "type_line", "oracle_text"):
            val = face.get(key)
            if val:
                parts.append(val)
    return "\n".join(parts)


def _faces(card: dict) -> list[dict] | None:
    """Compact per-face display data (name, cost, text, image) for two-faced cards."""
    faces = card.get("card_faces")
    if not faces:
        return None
    out: list[dict] = []
    for f in faces:
        img = f.get("image_uris") or {}
        out.append({
            "name": f.get("name"),
            "mana_cost": f.get("mana_cost"),
            "type_line": f.get("type_line"),
            "oracle_text": f.get("oracle_text"),
            "power": f.get("power"),
            "toughness": f.get("toughness"),
            "loyalty": f.get("loyalty"),
            "image": img.get("normal") or img.get("large"),
        })
    return out


def _row(card: dict) -> tuple:
    out: list = []
    for col in COLUMNS:
        if col == "set_code":
            out.append(card.get("set"))
        elif col == "faces_text":
            out.append(_faces_text(card))
        elif col == "faces":
            faces = _faces(card)
            out.append(json.dumps(faces, separators=(",", ":")) if faces else None)
        elif col == "data":
            out.append(json.dumps(card, separators=(",", ":")))
        elif col == "image_uris":
            # Double-faced cards carry no top-level image; use the front face.
            val = card.get("image_uris")
            if val is None:
                faces = card.get("card_faces") or []
                if faces and faces[0].get("image_uris"):
                    val = faces[0]["image_uris"]
            out.append(json.dumps(val, separators=(",", ":")) if val is not None else None)
        elif col in _JSON_FIELDS:
            val = card.get(col)
            out.append(json.dumps(val, separators=(",", ":")) if val is not None else None)
        elif col in ("full_art", "textless"):
            out.append(1 if card.get(col) else 0)
        else:
            out.append(card.get(col))
    return tuple(out)


def find_bulk_file(arg: str | None) -> Path:
    if arg:
        return Path(arg)
    matches = sorted(glob.glob(str(REPO_ROOT / "data" / "*cards*.json")))
    if not matches:
        sys.exit("No bulk file found in data/. Pass a path explicitly.")
    return Path(matches[-1])


def main() -> None:
    src = find_bulk_file(sys.argv[1] if len(sys.argv) > 1 else None)
    if not src.exists():
        sys.exit(f"File not found: {src}")

    print(f"Ingesting {src}  ({src.stat().st_size / 1e6:.0f} MB)")
    conn = connect()
    # Dropping `cards` would otherwise cascade-delete `deck_cards` rows (saved
    # decks). Disable FK enforcement for the rebuild; the same card ids are
    # recreated from the bulk file, so deck references remain valid afterward.
    conn.execute("PRAGMA foreign_keys = OFF")
    apply_schema(conn)

    sets: dict[str, dict] = {}
    batch: list[tuple] = []
    total = 0
    skipped = 0
    t0 = time.time()

    with open(src, "rb") as fh:
        for card in ijson.items(fh, "item", use_float=True):
            if EXCLUDE_NONPLAYABLE and _is_nonplayable(card):
                skipped += 1
                continue
            batch.append(_row(card))
            code = card.get("set")
            if code and code not in sets:
                sets[code] = {"name": card.get("set_name"),
                              "released_at": card.get("released_at")}
            if len(batch) >= BATCH:
                conn.executemany(_INSERT, batch)
                conn.commit()
                total += len(batch)
                batch.clear()
                print(f"  {total:,} cards...", end="\r", flush=True)

    if batch:
        conn.executemany(_INSERT, batch)
        conn.commit()
        total += len(batch)

    # Rebuild FTS from the populated content table.
    print(f"\n  {total:,} cards inserted. Building FTS index...")
    conn.execute("INSERT INTO cards_fts(cards_fts) VALUES('rebuild');")

    # Populate sets with per-set counts.
    print("  Building set list...")
    conn.execute("DELETE FROM sets;")
    counts = dict(conn.execute(
        "SELECT set_code, COUNT(*) FROM cards GROUP BY set_code").fetchall())
    conn.executemany(
        "INSERT INTO sets(code, name, released_at, card_count) VALUES (?,?,?,?)",
        [(c, s["name"], s["released_at"], counts.get(c, 0)) for c, s in sets.items()],
    )
    conn.commit()
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA optimize;")
    conn.close()

    dt = time.time() - t0
    note = f" (skipped {skipped:,} non-playable)" if skipped else ""
    print(f"Done: {total:,} cards, {len(sets):,} sets in {dt:.1f}s{note} -> {db_path()}")


if __name__ == "__main__":
    main()
