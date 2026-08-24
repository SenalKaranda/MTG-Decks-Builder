"""Integration tests against the built cards.db via the FastAPI app.

Skipped automatically if the database hasn't been ingested yet.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.db import db_path
from app.main import app

pytestmark = pytest.mark.skipif(
    not db_path().exists(), reason="cards.db not built (run scripts/ingest.py)"
)

client = TestClient(app)


def test_health():
    assert client.get("/api/health").json() == {"status": "ok"}


def test_search_name():
    r = client.get("/api/cards", params={"q": 'name:"Lightning Bolt"', "page_size": 5})
    assert r.status_code == 200
    body = r.json()
    assert body["total"] >= 1
    assert all("Lightning Bolt" in c["name"] for c in body["cards"])


def test_search_combined_filters():
    r = client.get("/api/cards", params={"q": "t:creature c:r cmc<=2 f:modern", "page_size": 10})
    assert r.status_code == 200
    for c in r.json()["cards"]:
        assert "Creature" in (c["type_line"] or "")
        assert "R" in c["colors"]
        assert (c["cmc"] or 0) <= 2
        assert c["legalities"].get("modern") == "legal"


def test_negation_excludes():
    r = client.get("/api/cards", params={"q": "burn -t:land", "page_size": 10})
    assert r.status_code == 200
    assert all("Land" not in (c["type_line"] or "") for c in r.json()["cards"])


def test_pagination_shape():
    r = client.get("/api/cards", params={"q": "t:creature", "page": 2, "page_size": 25})
    body = r.json()
    assert body["page"] == 2 and body["page_size"] == 25
    assert len(body["cards"]) <= 25


def test_sets_endpoint():
    r = client.get("/api/sets")
    assert r.status_code == 200
    sets = r.json()
    assert len(sets) > 100
    assert all({"code", "name", "card_count"} <= set(s) for s in sets)


def test_card_by_id_roundtrip():
    first = client.get("/api/cards", params={"q": "t:creature", "page_size": 1}).json()["cards"][0]
    r = client.get(f"/api/cards/{first['id']}")
    assert r.status_code == 200
    assert r.json()["id"] == first["id"]


def test_unknown_card_404():
    assert client.get("/api/cards/not-a-real-id").status_code == 404


def test_dfc_returns_two_faces_with_images():
    r = client.get("/api/cards", params={"q": 'name:"Delver of Secrets" is:transform', "page_size": 1})
    card = r.json()["cards"][0]
    assert card["faces"] and len(card["faces"]) == 2
    # each face of a transform card has its own image -> flippable in the UI
    assert all(f["image"] for f in card["faces"])
    assert card["faces"][0]["name"] != card["faces"][1]["name"]


def test_single_face_card_has_no_faces():
    r = client.get("/api/cards", params={"q": 'name:"Llanowar Elves"', "page_size": 1})
    card = r.json()["cards"][0]
    assert card["faces"] is None


def test_finish_filters():
    foil = client.get("/api/cards", params={"q": "is:foil", "page_size": 1}).json()
    nonfoil = client.get("/api/cards", params={"q": "is:nonfoil", "page_size": 1}).json()
    assert foil["total"] > 0 and nonfoil["total"] > 0
    # the universe of foil + nonfoil-only should not exceed total cards twice over
    assert foil["total"] != nonfoil["total"]  # different populations


def test_face_count_filters():
    two = client.get("/api/cards", params={"q": "is:2face", "page_size": 5}).json()
    one = client.get("/api/cards", params={"q": "is:1face", "page_size": 5}).json()
    assert all(c["faces"] for c in two["cards"])  # every 2-face result has faces
    assert all(c["faces"] is None for c in one["cards"])  # every 1-face result has none


def test_price_filter():
    cheap = client.get("/api/cards", params={"q": "usd<=1", "page_size": 5}).json()
    pricey = client.get("/api/cards", params={"q": "usd>=20", "page_size": 5}).json()
    assert cheap["total"] > 0 and pricey["total"] > 0
    for c in cheap["cards"]:
        usd = (c.get("prices") or {}).get("usd")
        if usd:
            assert float(usd) <= 1


def test_art_treatment_filters():
    full = client.get("/api/cards", params={"q": "is:fullart", "page_size": 1}).json()
    half = client.get("/api/cards", params={"q": "is:halfart", "page_size": 1}).json()
    assert full["total"] > 0 and half["total"] > full["total"]  # most cards aren't full-art
    assert client.get("/api/cards", params={"q": "is:borderless", "page_size": 1}).json()["total"] > 0
    assert client.get("/api/cards", params={"q": "is:textless", "page_size": 1}).json()["total"] > 0


def test_unique_cards_dedupes_reprints():
    q = 'name:"Lightning Bolt"'
    cards = client.get("/api/cards", params={"q": q, "unique": "cards"}).json()
    prints = client.get("/api/cards", params={"q": q, "unique": "prints"}).json()
    # Far fewer unique cards than printings (Lightning Bolt alone has ~70 prints).
    assert cards["total"] >= 1
    assert prints["total"] > cards["total"] * 10
