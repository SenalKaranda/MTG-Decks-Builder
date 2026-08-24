"""Parse and format decklists: plain text, MTG Arena, and native JSON.

A parsed line is a dict: {qty, name, set, collector, board}. Resolution of a
name/printing to a concrete card id happens against the database in resolve().
"""
from __future__ import annotations

import json
import re
import sqlite3

# Optional leading "4 " / "4x ", a name, then an optional Arena "(SET) NUM" tail.
_CARD_RE = re.compile(
    r"^(?:(\d+)\s*[xX]?\s+)?(.+?)(?:\s+\(([0-9A-Za-z]+)\)\s+([0-9A-Za-z\-★]+))?$"
)
_SIDE_RE = re.compile(r"^(?://\s*)?(sideboard|sb)\b", re.IGNORECASE)
_MAIN_RE = re.compile(r"^(deck|maindeck|main)\b", re.IGNORECASE)
# Lines that are section headers we treat as "skip" (not cards).
_SKIP_RE = re.compile(r"^(commander|companion|about|name\s)", re.IGNORECASE)


def parse_decklist(text: str) -> list[dict]:
    """Parse text/Arena decklist lines into structured entries."""
    entries: list[dict] = []
    board = "main"
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if _SIDE_RE.match(line):
            board = "side"
            continue
        if _MAIN_RE.match(line) and not _CARD_RE.match(line).group(1):
            # a bare "Deck" header (no quantity) — switch board, don't add a card
            board = "main"
            continue
        if _SKIP_RE.match(line):
            continue
        m = _CARD_RE.match(line)
        if not m:
            continue
        qty = int(m.group(1)) if m.group(1) else 1
        name = m.group(2).strip()
        entries.append({
            "qty": qty,
            "name": name,
            "set": (m.group(3) or "").lower() or None,
            "collector": m.group(4) or None,
            "board": board,
        })
    return entries


def resolve(conn: sqlite3.Connection, name: str, set_code: str | None,
            collector: str | None) -> str | None:
    """Resolve a (name, set, collector) to a concrete card id, or None."""
    if set_code and collector:
        r = conn.execute(
            "SELECT id FROM cards WHERE set_code = ? AND collector_number = ? LIMIT 1",
            [set_code, collector],
        ).fetchone()
        if r:
            return r["id"]
    # Match the full name, or a double-faced card by its front face. Prefer the
    # newest printing so imported lists get a current, legal-where-possible card.
    r = conn.execute(
        "SELECT id FROM cards WHERE name = ? OR name LIKE ? "
        "ORDER BY released_at DESC LIMIT 1",
        [name, name + " // %"],
    ).fetchone()
    return r["id"] if r else None


def _front(name: str) -> str:
    return name.split(" // ")[0]


def export_text(entries: list[dict]) -> str:
    """entries: [{qty, board, card}] where card has a 'name'."""
    main = [e for e in entries if e["board"] == "main"]
    side = [e for e in entries if e["board"] == "side"]
    lines = [f"{e['qty']} {_front(e['card']['name'])}" for e in main]
    if side:
        lines.append("")
        lines.append("Sideboard")
        lines += [f"{e['qty']} {_front(e['card']['name'])}" for e in side]
    return "\n".join(lines)


def export_arena(entries: list[dict]) -> str:
    main = [e for e in entries if e["board"] == "main"]
    side = [e for e in entries if e["board"] == "side"]

    def fmt(e: dict) -> str:
        c = e["card"]
        return (f"{e['qty']} {_front(c['name'])} "
                f"({(c['set_code'] or '').upper()}) {c.get('collector_number') or ''}".rstrip())

    lines = ["Deck"] + [fmt(e) for e in main]
    if side:
        lines += ["", "Sideboard"] + [fmt(e) for e in side]
    return "\n".join(lines)


def export_json(deck: dict, entries: list[dict]) -> str:
    payload = {
        "name": deck["name"],
        "format": deck["format"],
        "enforce_legality": bool(deck["enforce_legality"]),
        "notes": deck.get("notes"),
        "main": [
            {"card_id": e["card"]["id"], "name": e["card"]["name"], "qty": e["qty"]}
            for e in entries if e["board"] == "main"
        ],
        "side": [
            {"card_id": e["card"]["id"], "name": e["card"]["name"], "qty": e["qty"]}
            for e in entries if e["board"] == "side"
        ],
    }
    return json.dumps(payload, indent=2)
