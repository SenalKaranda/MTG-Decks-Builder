"""Unit tests for the query parser + SQL compiler (no database needed)."""
from __future__ import annotations

from app.search import compile_query
from app.search.parser import And, Not, Or, Term, parse


# --- parser structure -----------------------------------------------------
def test_empty_query():
    assert parse("") is None
    where, params = compile_query("")
    assert where == "1 = 1" and params == []


def test_bareword_is_text_term():
    node = parse("bolt")
    assert isinstance(node, Term) and node.field == "_text" and node.value == "bolt"


def test_implicit_and():
    node = parse("t:creature cmc<=3")
    assert isinstance(node, And) and len(node.children) == 2


def test_or_grouping():
    node = parse("t:goblin or t:elf")
    assert isinstance(node, Or) and len(node.children) == 2


def test_parens_and_negation():
    node = parse("-t:land (c:r or c:g)")
    assert isinstance(node, And)
    assert isinstance(node.children[0], Not)
    assert isinstance(node.children[1], Or)


def test_quoted_phrase():
    node = parse('o:"draw a card"')
    assert isinstance(node, Term) and node.value == "draw a card"


# --- compiler output ------------------------------------------------------
def test_type_term_uses_like():
    where, params = compile_query("t:creature")
    assert "type_line LIKE ?" in where
    assert params == ["%creature%"]


def test_cmc_numeric_compare():
    where, params = compile_query("cmc<=3")
    assert "cmc <= ?" in where
    assert params == [3.0]


def test_power_casts_and_guards():
    where, params = compile_query("pow>=4")
    assert "CAST(power AS REAL) >= ?" in where
    assert "GLOB" in where  # numeric guard so '*' power is excluded
    assert params == [4.0]


def test_usd_price_field():
    where, params = compile_query("usd<=10")
    assert "CAST(json_extract(prices, '$.usd') AS REAL) <= ?" in where
    assert params == [10.0]
    # 'price' is an alias for usd
    assert "json_extract(prices, '$.usd')" in compile_query("price>=1")[0]


def test_foil_and_etched_price_fields():
    assert "json_extract(prices, '$.usd_foil')" in compile_query("usdfoil<=5")[0]
    assert "json_extract(prices, '$.usd_etched')" in compile_query("usdetched>=1")[0]


def test_color_contains_all():
    where, params = compile_query("c:rg")
    assert where.count("colors LIKE ?") == 2
    assert params == ['%"R"%', '%"G"%']


def test_color_exact():
    where, params = compile_query("c=rg")
    assert "colors = ?" in where
    assert params == ['["R","G"]']  # canonical WUBRG order


def test_color_subset():
    where, params = compile_query("id<=wu")
    # subset => excludes the other three colors
    assert where.count("color_identity NOT LIKE ?") == 3
    assert set(params) == {'%"B"%', '%"R"%', '%"G"%'}


def test_colorless():
    where, _ = compile_query("c:c")
    assert "colors = '[]'" in where


def test_format_legality_allowlisted():
    where, params = compile_query("f:modern")
    assert "json_extract(legalities, '$.modern')" in where
    assert params == ["legal"]


def test_unknown_format_matches_nothing():
    where, _ = compile_query("f:notaformat")
    assert "0 = 1" in where


def test_rarity_and_set():
    where, params = compile_query("r:mythic s:MH3")
    assert "rarity = ?" in where and "set_code = ?" in where
    assert "mythic" in params and "mh3" in params  # set lowercased


def test_text_term_is_fts_phrase():
    where, params = compile_query("bolt")
    assert "cards_fts MATCH ?" in where
    assert params == ['"bolt"']


def test_negation_wraps_not():
    where, _ = compile_query("-t:land")
    assert where.startswith("NOT (")


def test_is_finish_flags():
    assert '"foil"' in compile_query("is:foil")[0]
    assert '"nonfoil"' in compile_query("is:nonfoil")[0]
    assert '"nonfoil"' in compile_query("is:single")[0]  # 'single' aliases nonfoil
    assert '"etched"' in compile_query("is:etched")[0]


def test_is_face_count_flags():
    assert "faces IS NULL" in compile_query("is:1face")[0]
    assert "faces IS NOT NULL" in compile_query("is:2face")[0]


def test_is_art_flags():
    assert "full_art = 1" in compile_query("is:fullart")[0]
    assert "full_art = 0" in compile_query("is:halfart")[0]
    assert "border_color = 'borderless'" in compile_query("is:borderless")[0]
    assert "border_color" in compile_query("is:bordered")[0]
    assert "textless = 1" in compile_query("is:textless")[0]
    assert "textless = 0" in compile_query("is:hastext")[0]


def test_injection_is_parameterized():
    # A nasty value must never reach SQL as literal text.
    where, params = compile_query('name:"; DROP TABLE cards;--"')
    assert "DROP TABLE" not in where
    assert params and "DROP TABLE" in params[0]  # safely bound, escaped as phrase
