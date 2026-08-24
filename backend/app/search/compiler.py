"""Compile a query AST into a parameterized SQL WHERE clause.

Everything user-supplied is passed as a bound parameter (never string-
interpolated), so the compiler is injection-safe. The only values placed
directly into SQL are validated against fixed allowlists (format names).
"""
from __future__ import annotations

from .parser import And, Not, Or, Term, parse

WUBRG = "WUBRG"
_COLOR_LETTERS = set("wubrg")

# Numeric comparison operators -> SQL
_NUM_OPS = {":": "=", "=": "=", "!=": "!=", "<": "<", "<=": "<=", ">": ">", ">=": ">="}

# Allowlist of format keys present in Scryfall `legalities`. Validated before
# being interpolated into a json path (so it can't be used for injection).
_FORMATS = {
    "standard", "future", "historic", "timeless", "gladiator", "pioneer",
    "explorer", "modern", "legacy", "pauper", "vintage", "penny", "commander",
    "oathbreaker", "standardbrawl", "brawl", "alchemy", "paupercommander",
    "duel", "oldschool", "premodern", "predh",
}

_IS_FLAGS = {
    "dfc": "layout IN ('transform','modal_dfc')",
    "transform": "layout = 'transform'",
    "mdfc": "layout = 'modal_dfc'",
    "split": "layout = 'split'",
    "flip": "layout = 'flip'",
    "token": "layout = 'token'",
    "land": "type_line LIKE '%Land%'",
    "creature": "type_line LIKE '%Creature%'",
    "spell": "type_line NOT LIKE '%Land%'",
    "permanent": ("type_line NOT LIKE '%Instant%' AND type_line NOT LIKE '%Sorcery%'"),
    "vanilla": "(oracle_text IS NULL OR oracle_text = '')",
    # finishes (json array stored in the `finishes` column)
    "foil": "finishes LIKE '%\"foil\"%'",
    "nonfoil": "finishes LIKE '%\"nonfoil\"%'",
    "single": "finishes LIKE '%\"nonfoil\"%'",
    "etched": "finishes LIKE '%\"etched\"%'",
    # face count (the `faces` column is null only for single-faced cards)
    "1face": "faces IS NULL",
    "singleface": "faces IS NULL",
    "2face": "faces IS NOT NULL",
    "multiface": "faces IS NOT NULL",
    # art / frame treatment
    "fullart": "full_art = 1",
    "halfart": "full_art = 0",
    "borderless": "border_color = 'borderless'",
    "bordered": "(border_color IS NOT NULL AND border_color != 'borderless')",
    "textless": "textless = 1",
    "hastext": "textless = 0",
}

_FALSE = ("0 = 1", [])


def _fts_phrase(value: str) -> str:
    """Quote a value as an FTS5 phrase, escaping embedded double-quotes."""
    return '"' + value.replace('"', '""') + '"'


def _fts(match: str) -> tuple[str, list]:
    return ("rowid IN (SELECT rowid FROM cards_fts WHERE cards_fts MATCH ?)", [match])


def _color(column: str, op: str, value: str) -> tuple[str, list]:
    v = value.lower()
    if v in ("c", "colorless"):
        return (f"{column} = '[]'", [])
    if v in ("m", "multicolor", "multicolored"):
        # 2+ colors: a json array with at least one comma
        return (f"{column} LIKE '%,%'", [])
    letters = [c for c in v if c in _COLOR_LETTERS]
    if not letters:
        return _FALSE
    upper = [c.upper() for c in letters]
    if op in (":", ">=", ">"):              # contains all of these colors
        conds = " AND ".join(f"{column} LIKE ?" for _ in upper)
        return (conds, [f'%"{c}"%' for c in upper])
    if op == "=":                            # exactly these colors
        canon = "".join(sorted(set(upper), key=WUBRG.index))
        arr = "[" + ",".join(f'"{c}"' for c in canon) + "]"
        return (f"{column} = ?", [arr])
    if op in ("<=", "<"):                    # subset: no colors outside the set
        others = [c for c in WUBRG if c not in upper]
        conds = " AND ".join(f"{column} NOT LIKE ?" for _ in others)
        return (conds, [f'%"{c}"%' for c in others])
    return _FALSE


def _numeric(column: str, op: str, value: str, cast: bool = False) -> tuple[str, list]:
    try:
        num = float(value)
    except ValueError:
        return _FALSE
    sqlop = _NUM_OPS.get(op)
    if sqlop is None:
        return _FALSE
    if cast:
        # only compare rows whose value is actually numeric ('*' etc. excluded)
        return (f"({column} GLOB '*[0-9]*' AND CAST({column} AS REAL) {sqlop} ?)", [num])
    return (f"{column} {sqlop} ?", [num])


def _compile_term(t: Term) -> tuple[str, list]:
    f, op, val = t.field, t.op, t.value
    if f == "_text":
        return _fts(_fts_phrase(val))
    if f == "name":
        return _fts("name:" + _fts_phrase(val))
    if f == "o":
        return _fts("{oracle_text faces_text}:" + _fts_phrase(val))
    if f == "t":
        return ("type_line LIKE ?", [f"%{val}%"])
    if f == "c":
        return _color("colors", op, val)
    if f == "id":
        return _color("color_identity", op, val)
    if f == "cmc":
        return _numeric("cmc", op, val)
    if f == "pow":
        return _numeric("power", op, val, cast=True)
    if f == "tou":
        return _numeric("toughness", op, val, cast=True)
    if f == "loy":
        return _numeric("loyalty", op, val, cast=True)
    if f == "usd":
        # price lives in the prices json; cards without a usd price won't match
        return _numeric("json_extract(prices, '$.usd')", op, val, cast=True)
    if f == "usdfoil":
        return _numeric("json_extract(prices, '$.usd_foil')", op, val, cast=True)
    if f == "usdetched":
        return _numeric("json_extract(prices, '$.usd_etched')", op, val, cast=True)
    if f == "r":
        return ("rarity = ?", [val.lower()])
    if f == "s":
        return ("set_code = ?", [val.lower()])
    if f == "layout":
        return ("layout = ?", [val.lower()])
    if f == "f":
        fmt = val.lower()
        if fmt not in _FORMATS:
            return _FALSE
        return (f"json_extract(legalities, '$.{fmt}') = ?", ["legal"])
    if f == "is":
        return (_IS_FLAGS.get(val.lower(), "0 = 1"), [])
    return _FALSE


def _compile(node) -> tuple[str, list]:
    if node is None:
        return ("1 = 1", [])
    if isinstance(node, And):
        parts = [_compile(c) for c in node.children]
        sql = " AND ".join(f"({s})" for s, _ in parts)
        params = [p for _, ps in parts for p in ps]
        return (sql or "1 = 1", params)
    if isinstance(node, Or):
        parts = [_compile(c) for c in node.children]
        sql = " OR ".join(f"({s})" for s, _ in parts)
        params = [p for _, ps in parts for p in ps]
        return (sql or "1 = 1", params)
    if isinstance(node, Not):
        s, p = _compile(node.child)
        return (f"NOT ({s})", p)
    if isinstance(node, Term):
        return _compile_term(node)
    return ("1 = 1", [])


def compile_query(query: str) -> tuple[str, list]:
    """Return (where_sql, params) for a query string. Empty query -> match all."""
    return _compile(parse(query))
