"""Builds a feeding plan snapshot from a pet, a product and the calculator."""
from datetime import date

from .catalog.schema import Product
from .models import Pet
from .nutrition.calculator import calculate_plan

TRANSITION = {
    "source_url": "https://horayra.life/wp-content/uploads/2026/10/horayra-hq-adult-all-feeding.webp",
    "steps": [
        {"days": "1-2", "new_percent": 25},
        {"days": "3-4", "new_percent": 50},
        {"days": "5-6", "new_percent": 75},
        {"days": "7+", "new_percent": 100},
    ],
}


def build_plan(pet: Pet, product: Product, today: date | None = None) -> dict:
    """Raises PlanNotAvailable when there is no sourced way to calculate."""
    plan = calculate_plan(
        birth_date=pet.birth_date,
        weight_kg=pet.weight_kg,
        activity=pet.activity,
        neutered=pet.neutered,
        nursing=pet.nursing,
        kcal_per_kg=product.energy.value,
        today=today,
    )
    return {
        "pet": {"name": pet.name, "breed": pet.breed, "neutered": pet.neutered, "activity": str(pet.activity)},
        "product": {
            "id": product.id,
            "name": product.name.model_dump(),
            "image": product.image,
            "source_url": product.source_url.model_dump(),
            "energy": product.energy.model_dump(mode="json"),
        },
        "calculation": plan.to_dict(),
        "transition": TRANSITION,
    }
