"""HTTP routes. They stay thin: validation in, service call, response out."""
from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, EmailStr, Field
from sqlmodel import Session, col, select

from ..ai import agent, explain, index, saved, search
from ..ai.llm import ollama_status
from ..catalog.matching import eligible_products
from ..catalog.repository import Catalog, get_catalog
from ..catalog.schema import Product
from ..config import get_settings
from ..db import get_session
from ..emailing.render import render_plan_email
from ..emailing.sender import EmailError, get_sender
from ..models import Locale, Pet, PetInput, Plan
from ..nutrition.calculator import PlanNotAvailable
from ..plans import build_plan
from .streaming import sse

router = APIRouter(prefix="/api")
Db = Annotated[Session, Depends(get_session)]
Products = Annotated[Catalog, Depends(get_catalog)]


def _pet(pet_id: int, db: Db) -> Pet:
    if pet := db.get(Pet, pet_id):
        return pet
    raise HTTPException(404, {"code": "pet_not_found"})


def _plan(plan_id: int, db: Db) -> Plan:
    if plan := db.get(Plan, plan_id):
        return plan
    raise HTTPException(404, {"code": "plan_not_found"})


CurrentPet = Annotated[Pet, Depends(_pet)]
CurrentPlan = Annotated[Plan, Depends(_plan)]


@router.get("/health")
def health() -> dict:
    ollama = ollama_status()
    documents = index.index_count()
    return {
        "status": "ok",
        "ai_ready": ollama["online"] and not ollama["missing_models"] and documents > 0,
        "ollama": ollama,
        "indexed_documents": documents,
        "email_mode": get_settings().email_mode,
    }


# --- Pets ------------------------------------------------------------------
@router.get("/pets")
def list_pets(db: Db) -> list[Pet]:
    return list(db.exec(select(Pet).order_by(col(Pet.id).desc())))


@router.post("/pets", status_code=201)
def create_pet(body: PetInput, db: Db) -> Pet:
    pet = Pet(**body.model_dump())
    db.add(pet)
    db.commit()
    db.refresh(pet)
    return pet


@router.get("/pets/{pet_id}")
def get_pet(pet: CurrentPet) -> Pet:
    return pet


@router.put("/pets/{pet_id}")
def update_pet(pet: CurrentPet, body: PetInput, db: Db) -> Pet:
    pet.sqlmodel_update(body.model_dump())
    pet.updated_at = datetime.now(timezone.utc)
    db.add(pet)
    db.commit()
    db.refresh(pet)
    return pet


@router.delete("/pets/{pet_id}", status_code=204)
def delete_pet(pet: CurrentPet, db: Db) -> None:
    for plan in db.exec(select(Plan).where(Plan.pet_id == pet.id)):
        db.delete(plan)
    db.flush()
    db.delete(pet)
    db.commit()


# --- Products --------------------------------------------------------------
@router.get("/products")
def list_products(catalog: Products) -> list[Product]:
    return catalog.all()


@router.get("/products/search")
def search_products(q: Annotated[str, Query(min_length=2, max_length=200)]) -> dict:
    return search.search(q)


@router.get("/pets/{pet_id}/products")
def products_for_pet(pet: CurrentPet, catalog: Products) -> list[Product]:
    return eligible_products(pet, catalog.all())


# --- Plans -----------------------------------------------------------------
class PlanInput(BaseModel):
    product_id: str | None = None


@router.post("/pets/{pet_id}/plans", status_code=201)
def create_plan(pet: CurrentPet, body: PlanInput, db: Db, catalog: Products) -> Plan:
    suitable = eligible_products(pet, catalog.all(), allow_all_care=bool(body.product_id))
    if not suitable:
        raise HTTPException(422, {"code": "too_young"})
    product = suitable[0]
    if body.product_id:
        if not catalog.get(body.product_id):
            raise HTTPException(404, {"code": "product_not_found"})
        product = next((p for p in suitable if p.id == body.product_id), None)
        if not product:
            raise HTTPException(422, {"code": "product_not_suitable"})
    try:
        result = build_plan(pet, product)
    except PlanNotAvailable as error:
        raise HTTPException(422, {"code": error.reason}) from error
    plan = Plan(pet_id=pet.id, product_id=product.id, result=result)
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan


@router.get("/pets/{pet_id}/plans")
def list_plans(pet: CurrentPet, db: Db) -> list[Plan]:
    return list(db.exec(select(Plan).where(Plan.pet_id == pet.id).order_by(col(Plan.id).desc())))


class ExplainInput(BaseModel):
    locale: Locale = Locale.ar


@router.post("/plans/{plan_id}/explanation")
def explain_plan(plan: CurrentPlan, body: ExplainInput) -> dict:
    return explain.explain(plan.result, body.locale)


class EmailInput(BaseModel):
    to: EmailStr
    locale: Locale = Locale.ar


@router.post("/plans/{plan_id}/email")
def email_plan(plan: CurrentPlan, body: EmailInput) -> dict:
    try:
        sender = get_sender()
        file = sender.send(render_plan_email(plan.result, body.to, body.locale))
    except EmailError as error:
        raise HTTPException(502, {"code": str(error)}) from error
    return {"mode": sender.mode, "file": file}


# --- AI --------------------------------------------------------------------
class AskInput(BaseModel):
    question: str = Field(min_length=2, max_length=500)


@router.post("/assistant")
def ask(body: AskInput) -> StreamingResponse:
    return sse(saved.answer(body.question))


class RecommendInput(BaseModel):
    question: str | None = Field(default=None, max_length=300)
    locale: Locale = Locale.ar


@router.post("/pets/{pet_id}/recommendation")
def recommend(pet: CurrentPet, body: RecommendInput) -> StreamingResponse:
    detached = Pet(**pet.model_dump())  # the stream outlives the database session
    return sse(agent.recommend(detached, body.question, body.locale))
