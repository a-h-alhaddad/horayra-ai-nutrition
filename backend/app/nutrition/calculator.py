"""Deterministic feeding calculator. Pure functions: no database, network or LLM."""
from dataclasses import asdict, dataclass, field
from datetime import date

from . import constants as c


class PlanNotAvailable(Exception):
    """Raised when no sourced calculation exists, instead of guessing a number."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason  # nursing | too_young | no_energy_value


@dataclass(frozen=True)
class FeedingPlan:
    age_months: int
    life_stage: str
    weight_kg: float
    rer_kcal: int
    factor: float
    activity_factor: float
    daily_kcal: int
    kcal_per_kg: float
    daily_grams: int
    daily_grams_min: int
    daily_grams_max: int
    meals_per_day: int
    grams_per_meal: list[int]
    constants_used: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def age_in_months(birth_date: date, today: date) -> int:
    months = (today.year - birth_date.year) * 12 + today.month - birth_date.month
    return months - (1 if today.day < birth_date.day else 0)


def life_stage(age_months: int) -> str:
    return "kitten" if age_months < c.KITTEN_MAX_MONTHS else "adult"


def resting_energy(weight_kg: float) -> float:
    if weight_kg <= 0:
        raise ValueError("weight_kg must be positive")
    return c.RER_COEFFICIENT.value * weight_kg**c.RER_EXPONENT.value


def split_meals(total_grams: int, meals: int) -> list[int]:
    """Split whole grams so that the meals always add up to the daily total."""
    base, extra = divmod(total_grams, meals)
    return [base + (1 if i < extra else 0) for i in range(meals)]


def calculate_plan(
    *,
    birth_date: date,
    weight_kg: float,
    activity: str,
    neutered: bool,
    nursing: bool,
    kcal_per_kg: float | None,
    today: date | None = None,
) -> FeedingPlan:
    months = age_in_months(birth_date, today or date.today())
    if nursing:
        raise PlanNotAvailable("nursing")
    if months < c.KITTEN_MIN_MONTHS:
        raise PlanNotAvailable("too_young")
    if not kcal_per_kg:
        raise PlanNotAvailable("no_energy_value")

    stage = life_stage(months)
    if stage == "kitten":
        factor, meals = c.FACTOR_KITTEN, c.MEALS_KITTEN
        # The kitten factor already covers growth, so activity is not stacked on it.
        activity_constant = c.ACTIVITY["medium"]
    else:
        factor = c.FACTOR_NEUTERED if neutered else c.FACTOR_INTACT
        meals = c.MEALS_ADULT
        activity_constant = c.ACTIVITY[activity]

    rer = resting_energy(weight_kg)
    kcal = rer * factor.value * activity_constant.value
    grams = kcal / kcal_per_kg * 1000
    spread = c.INDIVIDUAL_VARIATION.value

    used = [c.RER_COEFFICIENT, c.RER_EXPONENT, factor, c.INDIVIDUAL_VARIATION, meals]
    if activity_constant.value != 1:
        used.append(activity_constant)

    return FeedingPlan(
        age_months=months,
        life_stage=stage,
        weight_kg=weight_kg,
        rer_kcal=round(rer),
        factor=factor.value,
        activity_factor=activity_constant.value,
        daily_kcal=round(kcal),
        kcal_per_kg=kcal_per_kg,
        daily_grams=round(grams),
        daily_grams_min=round(grams * (1 - spread)),
        daily_grams_max=round(grams * (1 + spread)),
        meals_per_day=int(meals.value),
        grams_per_meal=split_meals(round(grams), int(meals.value)),
        constants_used=[asdict(item) for item in used],
    )
