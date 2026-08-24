"""Deck analytics: mana curve, color/type/rarity breakdown, opening-hand
hypergeometric probabilities, and pricing. Pure functions over resolved deck
entries (no DB, no deps beyond the stdlib) so they are easy to test."""
from __future__ import annotations

import re
from math import comb

_PIP_RE = re.compile(r"\{([^}]+)\}")
COLORS = ["W", "U", "B", "R", "G"]
# Priority order for assigning a card to a single primary type.
TYPE_ORDER = [
    "Creature", "Planeswalker", "Instant", "Sorcery",
    "Artifact", "Enchantment", "Battle", "Land",
]
HAND_SIZE = 7


def _is_land(card: dict) -> bool:
    return "Land" in (card.get("type_line") or "")


def _primary_type(card: dict) -> str:
    tl = card.get("type_line") or ""
    for t in TYPE_ORDER:
        if t in tl:
            return t
    return "Other"


def _color_pips(mana_cost: str | None) -> dict[str, int]:
    """Count colored pips; hybrid/phyrexian symbols count for each color they show."""
    counts = {c: 0 for c in COLORS}
    for sym in _PIP_RE.findall(mana_cost or ""):
        for c in COLORS:
            if c in sym:
                counts[c] += 1
    return counts


def _price(card: dict) -> float | None:
    prices = card.get("prices") or {}
    for key in ("usd", "usd_foil", "usd_etched"):
        v = prices.get(key)
        if v:
            try:
                return float(v)
            except (TypeError, ValueError):
                pass
    return None


def hypergeom_at_least(N: int, K: int, n: int, k: int) -> float:
    """P(X >= k): draw n from a deck of N with K successes."""
    if k <= 0:
        return 1.0
    if K <= 0 or n <= 0 or N <= 0:
        return 0.0
    total = comb(N, n)
    if total == 0:
        return 0.0
    hits = sum(comb(K, i) * comb(N - K, n - i) for i in range(k, min(n, K) + 1))
    return hits / total


def analyze(entries: list[dict]) -> dict:
    """entries: [{qty, board, card}] with card carrying mana_cost, cmc,
    type_line, rarity, prices."""
    main = [e for e in entries if e["board"] == "main"]

    curve = {i: 0 for i in range(8)}  # 0..6, with 7 meaning "7+"
    colors = {c: 0 for c in COLORS}
    types: dict[str, int] = {}
    rarities: dict[str, int] = {}
    main_count = 0
    land_count = 0

    for e in main:
        card, qty = e["card"], e["qty"]
        main_count += qty
        if _is_land(card):
            land_count += qty
        else:
            cmc = int(card.get("cmc") or 0)
            curve[min(cmc, 7)] += qty
        pips = _color_pips(card.get("mana_cost"))
        for c in COLORS:
            colors[c] += pips[c] * qty
        t = _primary_type(card)
        types[t] = types.get(t, 0) + qty
        r = card.get("rarity") or "unknown"
        rarities[r] = rarities.get(r, 0) + qty

    # Price over the whole deck (main + side).
    price_total = 0.0
    missing = 0
    for e in entries:
        p = _price(e["card"])
        if p is None:
            missing += e["qty"]
        else:
            price_total += p * e["qty"]

    # Opening-hand land distribution (on the play, 7 cards).
    lands: list[dict] = []
    expected = 0.0
    denom = comb(main_count, HAND_SIZE) if main_count >= HAND_SIZE else 0
    if denom:
        for k in range(0, min(HAND_SIZE, land_count) + 1):
            p_exact = comb(land_count, k) * comb(main_count - land_count, HAND_SIZE - k) / denom
            lands.append({
                "k": k,
                "p_exact": p_exact,
                "p_at_least": hypergeom_at_least(main_count, land_count, HAND_SIZE, k),
            })
            expected += k * p_exact

    return {
        "main_count": main_count,
        "land_count": land_count,
        "nonland_count": main_count - land_count,
        "curve": [{"cmc": i, "count": curve[i]} for i in range(8)],
        "colors": [{"color": c, "count": colors[c]} for c in COLORS],
        "types": [
            {"type": t, "count": n}
            for t, n in sorted(types.items(), key=lambda kv: -kv[1])
        ],
        "rarities": [{"rarity": r, "count": n} for r, n in rarities.items()],
        "price": {"usd": round(price_total, 2), "missing": missing},
        "opening_hand": {
            "hand_size": HAND_SIZE,
            "lands": lands,
            "expected_lands": round(expected, 2),
        },
    }
