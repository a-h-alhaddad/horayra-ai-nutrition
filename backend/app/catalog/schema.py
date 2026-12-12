"""Typed catalogue. Every nutrition value carries its own provenance."""
from enum import StrEnum

from pydantic import BaseModel, model_validator


class DataStatus(StrEnum):
    official = "official"  # published by Horayra
    unconfirmed = "unconfirmed"  # published, but sources conflict
    demo = "demo"  # placeholder, not published anywhere
    unavailable = "unavailable"


class Localized(BaseModel):
    ar: str
    en: str

    def get(self, locale: str) -> str:
        return self.ar if locale == "ar" else self.en


class LocalizedList(BaseModel):
    ar: list[str]
    en: list[str]

    def get(self, locale: str) -> list[str]:
        return self.ar if locale == "ar" else self.en


class SourcedValue(BaseModel):
    value: float
    unit: str
    status: DataStatus
    source_url: str
    note: Localized | None = None

    @model_validator(mode="after")
    def explain_non_official(self) -> "SourcedValue":
        if self.status is not DataStatus.official and self.note is None:
            raise ValueError("values that are not official need a note")
        return self


class Analysis(BaseModel):
    protein: SourcedValue
    fat: SourcedValue
    fiber: SourcedValue
    ash: SourcedValue


class Ingredients(BaseModel):
    text: Localized | None
    status: DataStatus
    source_url: str | None
    note: Localized


class Eligibility(BaseModel):
    life_stages: list[str]
    neutered_only: bool = False
    nursing_only: bool = False


class Product(BaseModel):
    id: str
    line: str  # main | care
    name: Localized
    flavor: Localized | None
    tagline: Localized
    description: Localized
    benefits: LocalizedList
    key_ingredients: list[Localized]
    ingredients: Ingredients
    sizes: list[str]
    analysis: Analysis
    energy: SourcedValue
    eligibility: Eligibility
    needs: list[str]
    color: str
    image: str
    source_url: Localized
    data_notes: list[Localized]
