"""Pydantic response/request schemas."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class CardFace(BaseModel):
    name: str | None = None
    mana_cost: str | None = None
    type_line: str | None = None
    oracle_text: str | None = None
    power: str | None = None
    toughness: str | None = None
    loyalty: str | None = None
    image: str | None = None


class CardOut(BaseModel):
    id: str
    oracle_id: str | None = None
    name: str
    set_code: str
    set_name: str | None = None
    collector_number: str | None = None
    rarity: str | None = None
    mana_cost: str | None = None
    cmc: float | None = None
    type_line: str | None = None
    oracle_text: str | None = None
    power: str | None = None
    toughness: str | None = None
    loyalty: str | None = None
    colors: list[str] = Field(default_factory=list)
    color_identity: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    legalities: dict = Field(default_factory=dict)
    image_uris: dict | None = None
    prices: dict | None = None
    layout: str | None = None
    released_at: str | None = None
    faces: list[CardFace] | None = None


class SearchResponse(BaseModel):
    total: int
    page: int
    page_size: int
    cards: list[CardOut]


class SetOut(BaseModel):
    code: str
    name: str | None = None
    released_at: str | None = None
    card_count: int


# --- Decks ---------------------------------------------------------------
Board = Literal["main", "side"]


class DeckCreate(BaseModel):
    name: str
    format: str = "freeform"
    enforce_legality: bool = False
    has_sideboard: bool = True
    notes: str | None = None


class DeckUpdate(BaseModel):
    name: str | None = None
    format: str | None = None
    enforce_legality: bool | None = None
    has_sideboard: bool | None = None
    notes: str | None = None


class DeckCardIn(BaseModel):
    card_id: str
    board: Board = "main"
    qty: int = Field(description="Absolute quantity; <= 0 removes the entry")


class DeckSummary(BaseModel):
    id: int
    name: str
    format: str
    enforce_legality: bool
    has_sideboard: bool = True
    notes: str | None = None
    created_at: str | None = None
    updated_at: str | None = None
    main_count: int = 0
    side_count: int = 0


class DeckEntry(BaseModel):
    qty: int
    board: Board
    card: CardOut


class DeckDetail(DeckSummary):
    cards: list[DeckEntry] = Field(default_factory=list)


class ValidationIssue(BaseModel):
    level: Literal["error", "warning"]
    message: str
    card_name: str | None = None


class ValidationResult(BaseModel):
    format: str
    ok: bool
    issues: list[ValidationIssue] = Field(default_factory=list)


class ImportRequest(BaseModel):
    format: Literal["text", "arena"] = "text"
    text: str
    name: str | None = None
    deck_format: str = "freeform"
    enforce_legality: bool = False


class ImportResult(BaseModel):
    deck_id: int
    resolved: int
    unresolved: list[str] = Field(default_factory=list)


# --- Analytics -----------------------------------------------------------
class CurveBucket(BaseModel):
    cmc: int
    count: int


class ColorCount(BaseModel):
    color: str
    count: int


class TypeCount(BaseModel):
    type: str
    count: int


class RarityCount(BaseModel):
    rarity: str
    count: int


class PriceTotal(BaseModel):
    usd: float
    missing: int


class LandOdds(BaseModel):
    k: int
    p_exact: float
    p_at_least: float


class OpeningHand(BaseModel):
    hand_size: int
    lands: list[LandOdds] = Field(default_factory=list)
    expected_lands: float


class AnalysisResult(BaseModel):
    main_count: int
    land_count: int
    nonland_count: int
    curve: list[CurveBucket] = Field(default_factory=list)
    colors: list[ColorCount] = Field(default_factory=list)
    types: list[TypeCount] = Field(default_factory=list)
    rarities: list[RarityCount] = Field(default_factory=list)
    price: PriceTotal
    opening_hand: OpeningHand
