"""Unit tests for deck analytics math (pure functions, no database)."""
from __future__ import annotations

from math import comb

from app.analytics import analyze, hypergeom_at_least


def card(**kw) -> dict:
    base = {
        "name": "X", "mana_cost": "", "cmc": 0, "type_line": "",
        "rarity": "common", "prices": {}, "colors": [],
    }
    base.update(kw)
    return base


def entry(c: dict, qty: int = 1, board: str = "main") -> dict:
    return {"qty": qty, "board": board, "card": c}


def test_curve_excludes_lands_and_buckets_7plus():
    entries = [
        entry(card(type_line="Creature", cmc=1, mana_cost="{R}"), 4),
        entry(card(type_line="Creature", cmc=2, mana_cost="{1}{R}"), 4),
        entry(card(type_line="Sorcery", cmc=8, mana_cost="{8}"), 2),
        entry(card(type_line="Basic Land — Mountain"), 20),
    ]
    a = analyze(entries)
    curve = {b["cmc"]: b["count"] for b in a["curve"]}
    assert curve[1] == 4 and curve[2] == 4
    assert curve[7] == 2  # an 8-drop is bucketed into 7+
    assert a["land_count"] == 20 and a["nonland_count"] == 10


def test_color_pips_count_hybrids():
    entries = [
        entry(card(mana_cost="{R}{R}", type_line="Instant"), 3),
        entry(card(mana_cost="{W/U}", type_line="Instant"), 1),
    ]
    colors = {c["color"]: c["count"] for c in analyze(entries)["colors"]}
    assert colors["R"] == 6  # 2 pips * 3 copies
    assert colors["W"] == 1 and colors["U"] == 1  # hybrid counts both colors


def test_types_and_rarities():
    entries = [
        entry(card(type_line="Legendary Creature — Elf", rarity="rare"), 2),
        entry(card(type_line="Artifact — Equipment", rarity="uncommon"), 1),
    ]
    a = analyze(entries)
    types = {t["type"]: t["count"] for t in a["types"]}
    assert types["Creature"] == 2 and types["Artifact"] == 1
    rar = {r["rarity"]: r["count"] for r in a["rarities"]}
    assert rar["rare"] == 2 and rar["uncommon"] == 1


def test_price_total_and_missing():
    entries = [
        entry(card(prices={"usd": "1.50"}), 4),
        entry(card(prices={"usd": None, "usd_foil": "2.00"}), 1),  # falls back to foil
        entry(card(prices={}), 3),  # missing
    ]
    a = analyze(entries)
    assert a["price"]["usd"] == 8.0  # 4*1.50 + 1*2.00
    assert a["price"]["missing"] == 3


def test_opening_hand_expected_lands():
    # 60-card deck, 24 lands -> E[lands in 7] = 7 * 24/60 = 2.8
    entries = [
        entry(card(type_line="Basic Land — Forest"), 24),
        entry(card(type_line="Creature", cmc=2, mana_cost="{1}{G}"), 36),
    ]
    oh = analyze(entries)["opening_hand"]
    assert abs(oh["expected_lands"] - 2.8) < 0.01
    assert abs(oh["lands"][0]["p_at_least"] - 1.0) < 1e-9
    assert abs(sum(land["p_exact"] for land in oh["lands"]) - 1.0) < 1e-9


def test_hypergeom_known_value():
    # P(>=1 of 4 copies in opening 7 of 60) = 1 - C(56,7)/C(60,7)
    expected = 1 - comb(56, 7) / comb(60, 7)
    assert abs(hypergeom_at_least(60, 4, 7, 1) - expected) < 1e-9
    assert hypergeom_at_least(60, 0, 7, 1) == 0.0  # no successes
    assert hypergeom_at_least(60, 4, 7, 0) == 1.0  # at-least-0 is certain


def test_small_deck_has_no_opening_hand():
    a = analyze([entry(card(type_line="Creature"), 3)])
    assert a["opening_hand"]["lands"] == []
