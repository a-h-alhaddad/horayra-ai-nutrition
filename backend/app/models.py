"""Database tables and the request/response shapes that mirror them."""
from datetime import date, datetime, timezone
from enum import StrEnum
from typing import Any

from pydantic import EmailStr, field_validator, model_validator
from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel


class Species(StrEnum):
    cat = "cat"  # Horayra's range is cat food only; add "dog" with Kulaib products.


class Sex(StrEnum):
    male = "male"
    female = "female"


class Activity(StrEnum):
    low = "low"
    medium = "medium"
    high = "high"


class Locale(StrEnum):
    ar = "ar"
    en = "en"


def _now() -> datetime:
    return datetime.now(timezone.utc)


class PetBase(SQLModel):
    name: str = Field(min_length=1, max_length=60)
    species: Species = Species.cat
    sex: Sex
    birth_date: date
    weight_kg: float = Field(ge=0.3, le=15)
    activity: Activity
    breed: str | None = Field(default=None, max_length=80)
    neutered: bool
    nursing: bool = False
    owner_email: str | None = None


class PetInput(PetBase):
    owner_email: EmailStr | None = None

    @field_validator("name", "breed", "owner_email", mode="before")
    @classmethod
    def strip_text(cls, value: Any) -> Any:
        if isinstance(value, str):
            return value.strip() or None
        return value

    @model_validator(mode="after")
    def check_consistency(self) -> "PetInput":
        today = date.today()
        if self.birth_date > today:
            raise ValueError("birth_date cannot be in the future")
        if today.year - self.birth_date.year > 30:
            raise ValueError("birth_date is more than 30 years ago")
        if self.nursing and (self.sex is not Sex.female or self.neutered):
            raise ValueError("only an intact female can be nursing")
        return self


class Pet(PetBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class SavedAnswer(SQLModel, table=True):
    """An assistant answer kept for repeated questions. See ai/saved.py."""

    key: str = Field(primary_key=True)
    events: list[dict[str, Any]] = Field(sa_column=Column(JSON, nullable=False))
    created_at: datetime = Field(default_factory=_now)


class Plan(SQLModel, table=True):
    """A saved snapshot: later edits to the pet or catalogue never change it."""

    id: int | None = Field(default=None, primary_key=True)
    pet_id: int = Field(foreign_key="pet.id", index=True)
    product_id: str
    created_at: datetime = Field(default_factory=_now)
    result: dict[str, Any] = Field(sa_column=Column(JSON, nullable=False))
