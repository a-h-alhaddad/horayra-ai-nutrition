"""Tests never touch real data: storage is temporary and Ollama is reported offline."""
import os
import tempfile

os.environ["STORAGE_DIR"] = tempfile.mkdtemp(prefix="horayra-test-")
os.environ["EMAIL_MODE"] = "outbox"

from datetime import date  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlmodel import Session, SQLModel  # noqa: E402

from app.ai import llm  # noqa: E402
from app.db import get_engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Pet, Plan, SavedAnswer  # noqa: E402


@pytest.fixture(autouse=True)
def offline(request, monkeypatch):
    if "ollama" not in request.keywords:
        monkeypatch.setattr(llm, "ollama_status", lambda: {"online": False, "missing_models": []})


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client
    with Session(get_engine()) as session:  # only the temporary test database
        for table in (Plan, Pet, SavedAnswer):
            session.exec(SQLModel.metadata.tables[table.__tablename__].delete())
        session.commit()


def years_ago(years: int) -> date:
    return date(date.today().year - years, 1, 1)


@pytest.fixture
def pet_body() -> dict:
    return {
        "name": "Lulu", "sex": "female", "birth_date": years_ago(4).isoformat(), "weight_kg": 4.0,
        "activity": "medium", "breed": "Persian", "neutered": True, "nursing": False,
        "owner_email": "owner@example.com",
    }


@pytest.fixture
def make_pet():
    def make(**changes) -> Pet:
        values = dict(name="Lulu", sex="female", birth_date=years_ago(4), weight_kg=4.0,
                      activity="medium", neutered=True, nursing=False)
        return Pet(**(values | changes))

    return make
