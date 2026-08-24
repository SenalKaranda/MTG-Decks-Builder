"""Card search & lookup endpoints."""
from __future__ import annotations

import json
import sqlite3

from fastapi import APIRouter, HTTPException, Query

from ..db import connect
from ..models import CardOut, SearchResponse, SetOut
from ..search import compile_query

router = APIRouter(prefix="/api", tags=["cards"])

# Columns returned for each card, in select order.
_FIELDS = [
    "id", "oracle_id", "name", "set_code", "set_name", "collector_number",
    "rarity", "mana_cost", "cmc", "type_line", "oracle_text", "power",
    "toughness", "loyalty", "colors", "color_identity", "keywords",
    "legalities", "image_uris", "prices", "layout", "released_at", "faces",
]
_SELECT = ", ".join(_FIELDS)
_JSON_FIELDS = {"colors", "color_identity", "keywords", "legalities",
                "image_uris", "prices", "faces"}
_NULLABLE_JSON = {"image_uris", "prices", "faces"}

# Safe, fixed sort expressions (never interpolate user input here).
_SORTS = {
    "name": "name COLLATE NOCASE ASC",
    "cmc": "cmc ASC, name COLLATE NOCASE ASC",
    "cmc_desc": "cmc DESC, name COLLATE NOCASE ASC",
    "released": "released_at DESC, name COLLATE NOCASE ASC",
    "rarity": ("CASE rarity WHEN 'common' THEN 0 WHEN 'uncommon' THEN 1 "
               "WHEN 'rare' THEN 2 WHEN 'mythic' THEN 3 ELSE 4 END DESC, "
               "name COLLATE NOCASE ASC"),
    "set": "set_code ASC, collector_number ASC",
}


def _row_to_card(row: sqlite3.Row) -> dict:
    d = dict(row)
    for f in _JSON_FIELDS:
        v = d.get(f)
        d[f] = json.loads(v) if v else (None if f in _NULLABLE_JSON else [])
    return d


@router.get("/cards", response_model=SearchResponse)
def search_cards(
    q: str = Query("", description="Query string (filters or Scryfall-style syntax)"),
    page: int = Query(1, ge=1),
    page_size: int = Query(60, ge=1, le=250),
    sort: str = Query("name"),
    unique: str = Query("cards", pattern="^(cards|prints)$",
                        description="'cards' = one row per card; 'prints' = every printing"),
):
    where, params = compile_query(q)
    order = _SORTS.get(sort, _SORTS["name"])
    if unique == "prints":
        count_sql = f"SELECT COUNT(*) FROM cards WHERE {where}"
        rows_sql = (f"SELECT {_SELECT} FROM cards WHERE {where} "
                    f"ORDER BY {order} LIMIT ? OFFSET ?")
    else:
        # Collapse reprints to one representative row (the newest printing) per
        # oracle_id. SQLite's bare-column + MAX() rule yields the max row's
        # columns. COALESCE keeps oracle-less cards (e.g. tokens) distinct.
        count_sql = (f"SELECT COUNT(*) FROM "
                     f"(SELECT 1 FROM cards WHERE {where} GROUP BY COALESCE(oracle_id, id))")
        rows_sql = (
            f"SELECT {_SELECT} FROM "
            f"(SELECT {_SELECT}, MAX(released_at) AS _mx FROM cards WHERE {where} "
            f" GROUP BY COALESCE(oracle_id, id)) "
            f"ORDER BY {order} LIMIT ? OFFSET ?"
        )
    conn = connect()
    try:
        total = conn.execute(count_sql, params).fetchone()[0]
        rows = conn.execute(
            rows_sql, [*params, page_size, (page - 1) * page_size]
        ).fetchall()
    except sqlite3.OperationalError as e:
        # Most likely a malformed FTS expression from a weird query.
        raise HTTPException(status_code=400, detail=f"Bad query: {e}") from e
    finally:
        conn.close()
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "cards": [_row_to_card(r) for r in rows],
    }


@router.get("/cards/{card_id}", response_model=CardOut)
def get_card(card_id: str):
    conn = connect()
    try:
        row = conn.execute(
            f"SELECT {_SELECT} FROM cards WHERE id = ?", [card_id]
        ).fetchone()
    finally:
        conn.close()
    if row is None:
        raise HTTPException(status_code=404, detail="Card not found")
    return _row_to_card(row)


@router.get("/sets", response_model=list[SetOut])
def list_sets():
    conn = connect()
    try:
        rows = conn.execute(
            "SELECT code, name, released_at, card_count FROM sets "
            "ORDER BY released_at DESC"
        ).fetchall()
    finally:
        conn.close()
    return [dict(r) for r in rows]
