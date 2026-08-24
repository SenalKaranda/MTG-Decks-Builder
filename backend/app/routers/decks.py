"""Deck CRUD, card editing, validation, and import/export endpoints."""
from __future__ import annotations

import json
import sqlite3

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import PlainTextResponse

from ..analytics import analyze
from ..db import connect
from ..deckrules import validate
from ..decklists import (
    export_arena,
    export_json,
    export_text,
    parse_decklist,
    resolve,
)
from ..models import (
    AnalysisResult,
    DeckCardIn,
    DeckCreate,
    DeckDetail,
    DeckSummary,
    DeckUpdate,
    ImportRequest,
    ImportResult,
    ValidationResult,
)
from .cards import _FIELDS, _JSON_FIELDS, _NULLABLE_JSON

router = APIRouter(prefix="/api", tags=["decks"])

_CARD_COLS = ", ".join(f"c.{f}" for f in _FIELDS)


# --- helpers -------------------------------------------------------------
def _require_deck(conn: sqlite3.Connection, deck_id: int) -> dict:
    row = conn.execute("SELECT * FROM decks WHERE id = ?", [deck_id]).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Deck not found")
    return dict(row)


def _entries(conn: sqlite3.Connection, deck_id: int) -> list[dict]:
    rows = conn.execute(
        f"SELECT dc.qty AS _qty, dc.board AS _board, {_CARD_COLS} "
        f"FROM deck_cards dc JOIN cards c ON c.id = dc.card_id "
        f"WHERE dc.deck_id = ? "
        f"ORDER BY dc.board ASC, c.cmc, c.name COLLATE NOCASE",
        [deck_id],
    ).fetchall()
    out: list[dict] = []
    for r in rows:
        d = dict(r)
        qty = d.pop("_qty")
        board = d.pop("_board")
        for f in _JSON_FIELDS:
            v = d.get(f)
            d[f] = json.loads(v) if v else (None if f in _NULLABLE_JSON else [])
        out.append({"qty": qty, "board": board, "card": d})
    return out


def _summary(row: dict, main_count: int, side_count: int) -> dict:
    return {
        "id": row["id"],
        "name": row["name"],
        "format": row["format"],
        "enforce_legality": bool(row["enforce_legality"]),
        "has_sideboard": bool(row["has_sideboard"]),
        "notes": row["notes"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "main_count": main_count,
        "side_count": side_count,
    }


def _detail(conn: sqlite3.Connection, deck_id: int) -> dict:
    deck = _require_deck(conn, deck_id)
    entries = _entries(conn, deck_id)
    main = sum(e["qty"] for e in entries if e["board"] == "main")
    side = sum(e["qty"] for e in entries if e["board"] == "side")
    return {**_summary(deck, main, side), "cards": entries}


def _touch(conn: sqlite3.Connection, deck_id: int) -> None:
    conn.execute("UPDATE decks SET updated_at = datetime('now') WHERE id = ?", [deck_id])


# --- CRUD ----------------------------------------------------------------
@router.get("/decks", response_model=list[DeckSummary])
def list_decks():
    conn = connect()
    try:
        rows = conn.execute(
            "SELECT d.*, "
            "COALESCE(SUM(CASE WHEN dc.board='main' THEN dc.qty END), 0) AS main_count, "
            "COALESCE(SUM(CASE WHEN dc.board='side' THEN dc.qty END), 0) AS side_count "
            "FROM decks d LEFT JOIN deck_cards dc ON dc.deck_id = d.id "
            "GROUP BY d.id ORDER BY d.updated_at DESC"
        ).fetchall()
    finally:
        conn.close()
    return [_summary(dict(r), r["main_count"], r["side_count"]) for r in rows]


@router.post("/decks", response_model=DeckDetail)
def create_deck(body: DeckCreate):
    conn = connect()
    try:
        cur = conn.execute(
            "INSERT INTO decks (name, format, enforce_legality, has_sideboard, notes, "
            "created_at, updated_at) VALUES (?, ?, ?, ?, ?, datetime('now'), datetime('now'))",
            [body.name, body.format, int(body.enforce_legality),
             int(body.has_sideboard), body.notes],
        )
        conn.commit()
        return _detail(conn, cur.lastrowid)
    finally:
        conn.close()


@router.get("/decks/{deck_id}", response_model=DeckDetail)
def get_deck(deck_id: int):
    conn = connect()
    try:
        return _detail(conn, deck_id)
    finally:
        conn.close()


@router.put("/decks/{deck_id}", response_model=DeckDetail)
def update_deck(deck_id: int, body: DeckUpdate):
    conn = connect()
    try:
        _require_deck(conn, deck_id)
        fields = body.model_dump(exclude_unset=True)
        for boolcol in ("enforce_legality", "has_sideboard"):
            if boolcol in fields:
                fields[boolcol] = int(fields[boolcol])
        if fields:
            cols = ", ".join(f"{k} = ?" for k in fields)
            conn.execute(f"UPDATE decks SET {cols}, updated_at = datetime('now') WHERE id = ?",
                         [*fields.values(), deck_id])
            conn.commit()
        return _detail(conn, deck_id)
    finally:
        conn.close()


@router.delete("/decks/{deck_id}", status_code=204)
def delete_deck(deck_id: int):
    conn = connect()
    try:
        _require_deck(conn, deck_id)
        conn.execute("DELETE FROM decks WHERE id = ?", [deck_id])
        conn.commit()
    finally:
        conn.close()


# --- card editing --------------------------------------------------------
@router.post("/decks/{deck_id}/cards", response_model=DeckDetail)
def set_card(deck_id: int, entry: DeckCardIn):
    conn = connect()
    try:
        _require_deck(conn, deck_id)
        if not conn.execute("SELECT 1 FROM cards WHERE id = ?", [entry.card_id]).fetchone():
            raise HTTPException(status_code=404, detail="Card not found")
        if entry.qty <= 0:
            conn.execute(
                "DELETE FROM deck_cards WHERE deck_id = ? AND card_id = ? AND board = ?",
                [deck_id, entry.card_id, entry.board],
            )
        else:
            conn.execute(
                "INSERT INTO deck_cards (deck_id, card_id, board, qty) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(deck_id, card_id, board) DO UPDATE SET qty = excluded.qty",
                [deck_id, entry.card_id, entry.board, entry.qty],
            )
        _touch(conn, deck_id)
        conn.commit()
        return _detail(conn, deck_id)
    finally:
        conn.close()


# --- validation ----------------------------------------------------------
@router.get("/decks/{deck_id}/validate", response_model=ValidationResult)
def validate_deck(deck_id: int):
    conn = connect()
    try:
        deck = _require_deck(conn, deck_id)
        issues = validate(deck["format"], _entries(conn, deck_id))
    finally:
        conn.close()
    ok = not any(i["level"] == "error" for i in issues)
    return ValidationResult(format=deck["format"], ok=ok, issues=issues)


@router.get("/decks/{deck_id}/analysis", response_model=AnalysisResult)
def deck_analysis(deck_id: int):
    conn = connect()
    try:
        _require_deck(conn, deck_id)
        entries = _entries(conn, deck_id)
    finally:
        conn.close()
    return analyze(entries)


# --- import / export -----------------------------------------------------
@router.post("/decks/import", response_model=ImportResult)
def import_deck(req: ImportRequest):
    parsed = parse_decklist(req.text)
    conn = connect()
    try:
        cur = conn.execute(
            "INSERT INTO decks (name, format, enforce_legality, notes, created_at, updated_at) "
            "VALUES (?, ?, ?, NULL, datetime('now'), datetime('now'))",
            [req.name or "Imported deck", req.deck_format, int(req.enforce_legality)],
        )
        deck_id = cur.lastrowid
        unresolved: list[str] = []
        agg: dict[tuple[str, str], int] = {}
        for e in parsed:
            cid = resolve(conn, e["name"], e["set"], e["collector"])
            if not cid:
                unresolved.append(f"{e['qty']} {e['name']}")
                continue
            key = (cid, e["board"])
            agg[key] = agg.get(key, 0) + e["qty"]
        for (cid, board), qty in agg.items():
            conn.execute(
                "INSERT INTO deck_cards (deck_id, card_id, board, qty) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(deck_id, card_id, board) DO UPDATE SET qty = qty + excluded.qty",
                [deck_id, cid, board, qty],
            )
        conn.commit()
        return ImportResult(
            deck_id=deck_id,
            resolved=len(parsed) - len(unresolved),
            unresolved=unresolved,
        )
    finally:
        conn.close()


@router.get("/decks/{deck_id}/export")
def export_deck(deck_id: int, format: str = Query("text", pattern="^(text|arena|json)$")):
    conn = connect()
    try:
        deck = _require_deck(conn, deck_id)
        entries = _entries(conn, deck_id)
    finally:
        conn.close()
    if format == "text":
        return PlainTextResponse(export_text(entries))
    if format == "arena":
        return PlainTextResponse(export_arena(entries))
    return PlainTextResponse(export_json(deck, entries), media_type="application/json")
