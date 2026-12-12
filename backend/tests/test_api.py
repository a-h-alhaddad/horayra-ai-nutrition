import email
from email import policy

import pytest
from sqlmodel import Session

from app.config import get_settings
from app.db import get_engine
from app.models import Pet


def test_pet_crud_and_persistence(client, pet_body):
    pet = client.post("/api/pets", json=pet_body).json()
    with Session(get_engine()) as session:
        assert session.get(Pet, pet["id"]).name == "Lulu"
    changed = client.put(f"/api/pets/{pet['id']}", json=pet_body | {"weight_kg": 5}).json()
    assert changed["weight_kg"] == 5
    client.post(f"/api/pets/{pet['id']}/plans", json={})
    assert client.delete(f"/api/pets/{pet['id']}").status_code == 204
    assert client.get(f"/api/pets/{pet['id']}").json()["detail"]["code"] == "pet_not_found"


@pytest.mark.parametrize(
    "bad",
    [{"weight_kg": 0}, {"weight_kg": 40}, {"birth_date": "2999-01-01"}, {"name": "  "},
     {"owner_email": "nope"}, {"sex": "male", "nursing": True, "neutered": False}],
)
def test_invalid_pets_are_rejected(client, pet_body, bad):
    assert client.post("/api/pets", json=pet_body | bad).status_code == 422


def test_plan_is_saved_as_a_snapshot(client, pet_body):
    pet = client.post("/api/pets", json=pet_body).json()
    plan = client.post(f"/api/pets/{pet['id']}/plans", json={}).json()
    assert plan["product_id"] == "sterilized"
    assert plan["result"]["calculation"]["daily_grams"] == 60
    assert plan["result"]["product"]["energy"]["status"] == "unconfirmed"
    client.put(f"/api/pets/{pet['id']}", json=pet_body | {"weight_kg": 8})
    saved = client.get(f"/api/pets/{pet['id']}/plans").json()[0]
    assert saved["result"]["calculation"]["weight_kg"] == 4


def test_plan_refusals(client, pet_body):
    nursing = client.post("/api/pets", json=pet_body | {"neutered": False, "nursing": True}).json()
    reply = client.post(f"/api/pets/{nursing['id']}/plans", json={})
    assert (reply.status_code, reply.json()["detail"]["code"]) == (422, "nursing")
    adult = client.post("/api/pets", json=pet_body).json()
    reply = client.post(f"/api/pets/{adult['id']}/plans", json={"product_id": "kitten"})
    assert reply.json()["detail"]["code"] == "product_not_suitable"
    assert client.post(f"/api/pets/{adult['id']}/plans", json={"product_id": "care-urinary"}).status_code == 201


@pytest.mark.parametrize(("locale", "words"), [("ar", "خطة الوجبات اليومية"), ("en", "Daily feeding plan")])
def test_email_goes_to_the_outbox_only(client, pet_body, locale, words):
    pet = client.post("/api/pets", json=pet_body | {"name": "<b>Lulu</b>\r\nBcc: x@example.com"}).json()
    plan = client.post(f"/api/pets/{pet['id']}/plans", json={}).json()
    reply = client.post(f"/api/plans/{plan['id']}/email", json={"to": "owner@example.com", "locale": locale}).json()
    assert reply["mode"] == "outbox"
    raw = (get_settings().storage_path / "outbox" / reply["file"]).read_bytes()
    message = email.message_from_bytes(raw, policy=policy.default)
    html = message.get_body(("html",)).get_content()
    assert message["To"] == "owner@example.com" and message["Bcc"] is None
    assert words in html and "60" in html and "<b>Lulu" not in html
    assert words in message.get_body(("plain",)).get_content()


def test_app_still_works_without_ollama(client, pet_body):
    pet = client.post("/api/pets", json=pet_body).json()
    plan = client.post(f"/api/pets/{pet['id']}/plans", json={}).json()
    explained = client.post(f"/api/plans/{plan['id']}/explanation", json={"locale": "en"}).json()
    assert explained["ai_text"] is None and "60 g" in explained["text"]
    found = client.get("/api/products/search", params={"q": "omega coat"}).json()
    assert found["mode"] == "keyword" and found["results"][0]["product"]["id"] == "hair-skin"
    assert '"code": "ollama_offline"' in client.post("/api/assistant", json={"question": "Any soy?"}).text
    assert '"decided_by": "rules"' in client.post(f"/api/pets/{pet['id']}/recommendation", json={}).text


def test_unknown_hosts_are_rejected(client):
    assert client.get("/api/pets", headers={"host": "evil.example"}).status_code == 400
