"""Deck legality & construction rules for the supported constructed formats.

All six supported formats share the same structural rules (60-card minimum main,
15-card maximum sideboard, four-of limit). They differ in per-card legality and
in Vintage's restricted list. `freeform` (or any unknown format) is unrestricted.
"""
from __future__ import annotations

# Keep in sync with ingest.SUPPORTED_FORMATS.
CONSTRUCTED = {"standard", "pioneer", "modern", "legacy", "vintage", "pauper"}

MIN_MAIN = 60
MAX_SIDE = 15
MAX_COPIES = 4


def _issue(level: str, message: str, card_name: str | None = None) -> dict:
    return {"level": level, "message": message, "card_name": card_name}


def _is_unlimited(card: dict) -> bool:
    """Basic lands and 'any number'-cards are exempt from the four-of limit."""
    if "Basic" in (card.get("type_line") or ""):
        return True
    return "any number of cards named" in (card.get("oracle_text") or "").lower()


def validate(fmt: str, entries: list[dict]) -> list[dict]:
    """Return a list of issue dicts. entries: [{qty, board, card}]."""
    issues: list[dict] = []
    if fmt not in CONSTRUCTED:
        return issues  # freeform / unknown — no enforced rules

    main = sum(e["qty"] for e in entries if e["board"] == "main")
    side = sum(e["qty"] for e in entries if e["board"] == "side")
    if main < MIN_MAIN:
        issues.append(_issue("error", f"Main deck has {main} cards; needs at least {MIN_MAIN}."))
    if side > MAX_SIDE:
        issues.append(_issue("error", f"Sideboard has {side} cards; maximum is {MAX_SIDE}."))

    # Copy counts are combined across main + sideboard, per card name.
    totals: dict[str, int] = {}
    cards: dict[str, dict] = {}
    for e in entries:
        nm = e["card"]["name"]
        totals[nm] = totals.get(nm, 0) + e["qty"]
        cards[nm] = e["card"]

    for nm, total in sorted(totals.items()):
        card = cards[nm]
        status = (card.get("legalities") or {}).get(fmt)
        if status not in ("legal", "restricted"):
            verb = "banned" if status == "banned" else "not legal"
            issues.append(_issue("error", f"{nm} is {verb} in {fmt}.", nm))
        if fmt == "vintage" and status == "restricted":
            if total > 1:
                issues.append(_issue(
                    "error", f"{nm} is restricted in vintage (max 1); deck has {total}.", nm))
        elif not _is_unlimited(card) and total > MAX_COPIES:
            issues.append(_issue(
                "error", f"{nm}: {total} copies, but the maximum is {MAX_COPIES}.", nm))

    return issues
