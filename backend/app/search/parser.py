"""Tokenizer + recursive-descent parser for the card query language.

Grammar (lowest to highest precedence):
    expr   := or
    or     := and ( 'or' and )*
    and    := unary ( unary )*        # space-separated terms are AND
    unary  := '-' unary | '(' expr ')' | term
    term   := field op value | bareword

Field terms look like  t:creature  cmc<=3  c:rg  o:"draw a card".
A bareword (no field) matches name / oracle text / type line via FTS.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


# --- AST node types -------------------------------------------------------
@dataclass
class And:
    children: list


@dataclass
class Or:
    children: list


@dataclass
class Not:
    child: object


@dataclass
class Term:
    field: str   # normalized field key, or '_text' for a bareword
    op: str      # one of : = != < <= > >=
    value: str


# --- Tokenizer ------------------------------------------------------------
def tokenize(s: str) -> list[tuple[str, str]]:
    tokens: list[tuple[str, str]] = []
    i, n = 0, len(s)
    while i < n:
        ch = s[i]
        if ch.isspace():
            i += 1
            continue
        if ch == "(":
            tokens.append(("LP", "(")); i += 1; continue
        if ch == ")":
            tokens.append(("RP", ")")); i += 1; continue
        if ch == "-" and i + 1 < n and s[i + 1] == "(":
            tokens.append(("NOT", "-")); i += 1; continue
        # read a term, honoring double-quoted sections (which may hold spaces/parens)
        buf: list[str] = []
        while i < n and not s[i].isspace() and s[i] not in "()":
            if s[i] == '"':
                buf.append('"'); i += 1
                while i < n and s[i] != '"':
                    buf.append(s[i]); i += 1
                if i < n:
                    buf.append('"'); i += 1
            else:
                buf.append(s[i]); i += 1
        term = "".join(buf)
        low = term.lower()
        if low == "or":
            tokens.append(("OR", "or"))
        elif low == "and":
            tokens.append(("AND", "and"))
        else:
            tokens.append(("TERM", term))
    return tokens


# --- Parser ---------------------------------------------------------------
_TERM_RE = re.compile(r"^([a-zA-Z]+)(>=|<=|!=|=|:|<|>)(.*)$", re.DOTALL)

# field aliases -> canonical field key
_FIELD_ALIASES = {
    "color": "c", "colors": "c", "c": "c",
    "identity": "id", "ci": "id", "id": "id",
    "type": "t", "t": "t",
    "oracle": "o", "o": "o", "text": "o",
    "name": "name",
    "mv": "cmc", "manavalue": "cmc", "cmc": "cmc",
    "pow": "pow", "power": "pow",
    "tou": "tou", "toughness": "tou",
    "loy": "loy", "loyalty": "loy",
    "usd": "usd", "price": "usd",
    "usdfoil": "usdfoil", "foilprice": "usdfoil",
    "usdetched": "usdetched",
    "r": "r", "rarity": "r",
    "s": "s", "set": "s", "e": "s", "edition": "s",
    "f": "f", "format": "f", "legal": "f",
    "is": "is",
    "layout": "layout",
}


def _strip_quotes(v: str) -> str:
    if len(v) >= 2 and v[0] == '"' and v[-1] == '"':
        return v[1:-1]
    return v


def _make_term(raw: str):
    if raw.startswith("-") and len(raw) > 1:
        return Not(_make_term(raw[1:]))
    m = _TERM_RE.match(raw)
    if m:
        field_raw, op, value = m.group(1).lower(), m.group(2), m.group(3)
        field = _FIELD_ALIASES.get(field_raw)
        if field is not None:
            return Term(field, op, _strip_quotes(value))
    # unknown prefix or no field -> treat whole thing as a text search
    return Term("_text", ":", _strip_quotes(raw))


class _Parser:
    def __init__(self, tokens):
        self.toks = tokens
        self.pos = 0

    def _peek(self):
        return self.toks[self.pos] if self.pos < len(self.toks) else (None, None)

    def parse(self):
        if not self.toks:
            return None
        return self._parse_or()

    def _parse_or(self):
        left = self._parse_and()
        while self._peek()[0] == "OR":
            self.pos += 1
            right = self._parse_and()
            if isinstance(left, Or):
                left.children.append(right)
            else:
                left = Or([left, right])
        return left

    def _parse_and(self):
        nodes = [self._parse_unary()]
        while True:
            k = self._peek()[0]
            if k in ("TERM", "NOT", "LP"):
                nodes.append(self._parse_unary())
            elif k == "AND":
                self.pos += 1
                nodes.append(self._parse_unary())
            else:
                break
        nodes = [n for n in nodes if n is not None]
        if not nodes:
            return None
        return nodes[0] if len(nodes) == 1 else And(nodes)

    def _parse_unary(self):
        k, v = self._peek()
        if k == "NOT":
            self.pos += 1
            child = self._parse_unary()
            return Not(child) if child is not None else None
        if k == "LP":
            self.pos += 1
            node = self._parse_or()
            if self._peek()[0] == "RP":
                self.pos += 1
            return node
        if k == "TERM":
            self.pos += 1
            return _make_term(v)
        # stray token (e.g. dangling OR/RP) — skip
        self.pos += 1
        return None


def parse(query: str):
    """Parse a query string into an AST (or None for an empty query)."""
    return _Parser(tokenize(query or "")).parse()
