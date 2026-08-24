"""Integration tests for deck CRUD, editing, validation, and import/export."""
from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from app.db import db_path
from app.main import app

pytestmark = pytest.mark.skipif(
    not db_path().exists(), reason="cards.db not built (run scripts/ingest.py)"
)

client = TestClient(app)


@pytest.fixture(scope="session", autouse=True)
def _migrate():
    # TestClient doesn't run the app lifespan, so apply DB migrations ourselves.
    from app.db import connect, migrate

    conn = connect()
    migrate(conn)
    conn.close()


def cid(name: str, extra: str = "") -> str:
    """Card id for an EXACT card name (name: FTS also matches substrings, so
    filter to the exact match — e.g. 'Mountain' must not return a card whose
    name merely contains 'Mountain')."""
    r = client.get("/api/cards", params={"q": f'name:"{name}" {extra}'.strip(), "page_size": 75})
    cards = r.json()["cards"]
    exact = [c for c in cards if c["name"] == name]
    assert exact, f"no exact card found for {name!r}"
    return exact[0]["id"]


@pytest.fixture
def make_deck():
    created: list[int] = []

    def _make(**kw):
        body = {"name": "Test Deck", "format": "freeform", "enforce_legality": False}
        body.update(kw)
        deck = client.post("/api/decks", json=body).json()
        created.append(deck["id"])
        return deck

    yield _make
    for i in created:
        client.delete(f"/api/decks/{i}")


# --- CRUD ----------------------------------------------------------------
def test_deck_crud(make_deck):
    deck = make_deck(name="My Deck", format="modern")
    did = deck["id"]
    assert deck["name"] == "My Deck" and deck["format"] == "modern"

    got = client.get(f"/api/decks/{did}").json()
    assert got["id"] == did

    assert any(d["id"] == did for d in client.get("/api/decks").json())

    upd = client.put(f"/api/decks/{did}", json={"name": "Renamed", "enforce_legality": True}).json()
    assert upd["name"] == "Renamed" and upd["enforce_legality"] is True

    assert client.delete(f"/api/decks/{did}").status_code == 204
    assert client.get(f"/api/decks/{did}").status_code == 404


def test_add_update_remove_cards(make_deck):
    did = make_deck(format="modern")["id"]
    bolt = cid("Lightning Bolt")

    d = client.post(f"/api/decks/{did}/cards", json={"card_id": bolt, "board": "main", "qty": 4}).json()
    assert d["main_count"] == 4
    assert d["cards"][0]["card"]["name"] == "Lightning Bolt" and d["cards"][0]["qty"] == 4

    d = client.post(f"/api/decks/{did}/cards", json={"card_id": bolt, "board": "main", "qty": 2}).json()
    assert d["main_count"] == 2  # absolute set, not additive

    d = client.post(f"/api/decks/{did}/cards", json={"card_id": bolt, "board": "main", "qty": 0}).json()
    assert d["main_count"] == 0 and d["cards"] == []


def test_sideboard_option(make_deck):
    # default includes a sideboard
    assert make_deck(name="WithSB")["has_sideboard"] is True
    # can opt out at creation
    no_sb = client.post("/api/decks", json={"name": "NoSB", "has_sideboard": False}).json()
    try:
        assert no_sb["has_sideboard"] is False
        # ...and toggle it back on later
        upd = client.put(f"/api/decks/{no_sb['id']}", json={"has_sideboard": True}).json()
        assert upd["has_sideboard"] is True
    finally:
        client.delete(f"/api/decks/{no_sb['id']}")


def test_unknown_card_and_deck_404(make_deck):
    did = make_deck()["id"]
    assert client.post(f"/api/decks/{did}/cards",
                       json={"card_id": "nope", "board": "main", "qty": 1}).status_code == 404
    assert client.post("/api/decks/999999/cards",
                       json={"card_id": cid("Forest"), "board": "main", "qty": 1}).status_code == 404


# --- validation ----------------------------------------------------------
def test_validation_rules(make_deck):
    did = make_deck(format="modern")["id"]
    bolt = cid("Lightning Bolt")
    mountain = cid("Mountain", "is:land")

    # 5 Bolts (over the 4-of limit) + only 5 cards total (under 60)
    client.post(f"/api/decks/{did}/cards", json={"card_id": bolt, "board": "main", "qty": 5})
    res = client.get(f"/api/decks/{did}/validate").json()
    assert res["ok"] is False
    msgs = " ".join(i["message"] for i in res["issues"])
    assert "at least 60" in msgs
    assert "maximum is 4" in msgs

    # basics are exempt from the 4-of rule
    client.post(f"/api/decks/{did}/cards", json={"card_id": mountain, "board": "main", "qty": 30})
    res = client.get(f"/api/decks/{did}/validate").json()
    assert not any("Mountain" in (i["card_name"] or "") for i in res["issues"])


def test_validation_legality(make_deck):
    did = make_deck(format="modern")["id"]
    lotus = cid("Black Lotus")  # not legal in modern
    client.post(f"/api/decks/{did}/cards", json={"card_id": lotus, "board": "main", "qty": 1})
    res = client.get(f"/api/decks/{did}/validate").json()
    assert any("Black Lotus" in (i["card_name"] or "") and "legal" in i["message"]
               for i in res["issues"])


def test_validation_freeform_has_no_rules(make_deck):
    did = make_deck(format="freeform")["id"]
    client.post(f"/api/decks/{did}/cards", json={"card_id": cid("Lightning Bolt"), "board": "main", "qty": 99})
    res = client.get(f"/api/decks/{did}/validate").json()
    assert res["ok"] is True and res["issues"] == []


# --- import / export -----------------------------------------------------
def test_import_text_and_export_roundtrip():
    text = "4 Lightning Bolt\n20 Mountain\n\nSideboard\n2 Pyroblast"
    res = client.post("/api/decks/import",
                      json={"format": "text", "text": text, "name": "Burn", "deck_format": "modern"}).json()
    did = res["deck_id"]
    try:
        assert res["resolved"] == 3 and res["unresolved"] == []
        detail = client.get(f"/api/decks/{did}").json()
        assert detail["main_count"] == 24 and detail["side_count"] == 2

        as_text = client.get(f"/api/decks/{did}/export", params={"format": "text"}).text
        assert "4 Lightning Bolt" in as_text and "Sideboard" in as_text and "2 Pyroblast" in as_text

        as_arena = client.get(f"/api/decks/{did}/export", params={"format": "arena"}).text
        assert as_arena.startswith("Deck") and "Lightning Bolt (" in as_arena

        as_json = json.loads(client.get(f"/api/decks/{did}/export", params={"format": "json"}).text)
        assert as_json["format"] == "modern"
        assert sum(e["qty"] for e in as_json["main"]) == 24
    finally:
        client.delete(f"/api/decks/{did}")


def test_import_arena_with_set_codes():
    text = "Deck\n4 Lightning Bolt (2X2) 117\n\nSideboard\n3 Forest (BLB) 280"
    res = client.post("/api/decks/import", json={"format": "arena", "text": text, "name": "Arena"}).json()
    did = res["deck_id"]
    try:
        assert res["resolved"] == 2
        detail = client.get(f"/api/decks/{did}").json()
        names = {e["card"]["name"] for e in detail["cards"]}
        assert "Lightning Bolt" in names and "Forest" in names
    finally:
        client.delete(f"/api/decks/{did}")


def test_import_reports_unresolved():
    res = client.post("/api/decks/import",
                      json={"format": "text", "text": "3 Definitely Not A Real Card", "name": "x"}).json()
    did = res["deck_id"]
    try:
        assert res["resolved"] == 0
        assert any("Definitely Not A Real Card" in u for u in res["unresolved"])
    finally:
        client.delete(f"/api/decks/{did}")
