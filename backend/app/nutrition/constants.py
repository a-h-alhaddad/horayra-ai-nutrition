"""Every number used by the feeding calculator, with where it came from.

Do not add a number here without a source, or without marking it an assumption.
"""
from dataclasses import dataclass

MERCK_FORMULA_URL = (
    "https://www.merckvetmanual.com/management-and-nutrition/"
    "nutrition-small-animals/nutritional-requirements-of-small-animals"
)
MERCK_TABLE_URL = (
    "https://www.merckvetmanual.com/multimedia/table/"
    "daily-maintenance-energy-requirements-for-dogs-and-cats"
)


@dataclass(frozen=True)
class Constant:
    key: str
    value: float
    source_title: str
    source_url: str | None  # None means a prototype assumption
    is_assumption: bool = False


_FORMULA = "Merck Veterinary Manual: Nutritional Requirements of Small Animals"
_TABLE = "Merck Veterinary Manual: Daily Maintenance Energy Requirements for Dogs and Cats"
_ASSUMPTION = "Prototype assumption, not an official value"

# Resting energy requirement: RER (kcal/day) = 70 x weight_kg ^ 0.75
RER_COEFFICIENT = Constant("rer_coefficient", 70.0, _FORMULA, MERCK_FORMULA_URL)
RER_EXPONENT = Constant("rer_exponent", 0.75, _FORMULA, MERCK_FORMULA_URL)

# Maintenance multipliers of RER for healthy cats
FACTOR_NEUTERED = Constant("neutered_adult", 1.2, _TABLE, MERCK_TABLE_URL)
FACTOR_INTACT = Constant("intact_adult", 1.4, _TABLE, MERCK_TABLE_URL)
FACTOR_KITTEN = Constant("kitten", 2.5, _TABLE, MERCK_TABLE_URL)

# "as much as 30% more or less" than the calculated value for an individual animal
INDIVIDUAL_VARIATION = Constant("individual_variation", 0.30, _FORMULA, MERCK_FORMULA_URL)

# No published activity multiplier was found for cats, so these stay small and labelled.
ACTIVITY = {
    "low": Constant("activity_low", 0.9, _ASSUMPTION, None, True),
    "medium": Constant("activity_medium", 1.0, _ASSUMPTION, None, True),
    "high": Constant("activity_high", 1.1, _ASSUMPTION, None, True),
}

# Horayra Kitten is described as "from 2 to 12 months old".
KITTEN_MIN_MONTHS = 2
KITTEN_MAX_MONTHS = 12

# Meal split for display. Assumption, not a feeding guideline.
MEALS_KITTEN = Constant("meals_kitten", 4, _ASSUMPTION, None, True)
MEALS_ADULT = Constant("meals_adult", 2, _ASSUMPTION, None, True)
