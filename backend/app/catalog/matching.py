"""Rule-based product suitability. The AI agent can only choose from these results."""
import re
from datetime import date

from ..models import PetBase
from ..nutrition import constants as c
from ..nutrition.calculator import age_in_months, life_stage
from ..text import normalize
from .schema import Product

CARE_PATTERNS = {
    "care-digestive": r"digest|هضم",
    "care-sensitive": r"stomach|tummy|معد[ةه]",
    "care-urinary": r"urinar|بولي",
}
COAT_PATTERN = r"coat|\bfur\b|\bhair|\bskin|shed|shiny|شعر|فرو|جلد|تساقط|لمعان"


def requested_care(question: str | None) -> set[str]:
    text = normalize(question or "")
    return {pid for pid, pattern in CARE_PATTERNS.items() if re.search(pattern, text)}


def eligible_products(
    pet: PetBase,
    products: list[Product],
    question: str | None = None,
    *,
    allow_all_care: bool = False,
    today: date | None = None,
) -> list[Product]:
    """Suitable products, best default first. Care Line only when the owner asks for it."""
    months = age_in_months(pet.birth_date, today or date.today())
    if months < c.KITTEN_MIN_MONTHS:
        return []
    stage = life_stage(months)
    care = set(CARE_PATTERNS) if allow_all_care else requested_care(question)
    wants_coat = bool(re.search(COAT_PATTERN, normalize(question or "")))

    def suitable(product: Product) -> bool:
        rule = product.eligibility
        if pet.nursing or rule.nursing_only:
            return pet.nursing and rule.nursing_only
        if stage not in rule.life_stages or (rule.neutered_only and not pet.neutered):
            return False
        return product.line == "main" or product.id in care

    def rank(product: Product) -> int:
        if product.line == "care":
            return 0
        if wants_coat and product.id == "hair-skin":
            return 1
        if product.eligibility.neutered_only:
            return 2
        return 4 if product.id == "hair-skin" else 3

    return sorted(filter(suitable, products), key=rank)
