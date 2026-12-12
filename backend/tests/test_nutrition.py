from datetime import date

import pytest

from app.nutrition import constants
from app.nutrition.calculator import PlanNotAvailable, age_in_months, calculate_plan, split_meals

TODAY = date(2026, 12, 12)
BASE = dict(birth_date=date(2022, 1, 1), weight_kg=4.0, activity="medium", neutered=True,
            nursing=False, kcal_per_kg=3985.0, today=TODAY)


@pytest.mark.parametrize(
    ("changes", "kcal", "grams"),
    [
        # 70 x 4^0.75 = 197.99 kcal at rest
        ({}, 238, 60),  # x 1.2 = 237.59 kcal / 3.985 = 59.6 g
        ({"neutered": False}, 277, 70),  # x 1.4 = 277.19 / 3.985 = 69.6 g
        ({"activity": "high"}, 261, 66),  # 237.59 x 1.1 = 261.35 / 3.985 = 65.6 g
        ({"activity": "low"}, 214, 54),  # 237.59 x 0.9 = 213.83 / 3.985 = 53.7 g
        # kitten, 2 kg: 70 x 2^0.75 = 117.73 x 2.5 = 294.31 / 3.985 = 73.9 g
        ({"birth_date": date(2026, 7, 1), "weight_kg": 2.0}, 294, 74),
    ],
)
def test_hand_calculated_plans(changes, kcal, grams):
    plan = calculate_plan(**(BASE | changes))
    assert (plan.daily_kcal, plan.daily_grams) == (kcal, grams)
    assert sum(plan.grams_per_meal) == plan.daily_grams
    assert plan.daily_grams_min < plan.daily_grams < plan.daily_grams_max


def test_kitten_activity_does_not_change_the_plan():
    kitten = BASE | {"birth_date": date(2026, 7, 1), "weight_kg": 2.0}
    assert calculate_plan(**(kitten | {"activity": "high"})) == calculate_plan(**(kitten | {"activity": "low"}))


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"nursing": True, "neutered": False}, "nursing"),
        ({"birth_date": date(2026, 11, 1)}, "too_young"),
        ({"kcal_per_kg": None}, "no_energy_value"),
    ],
)
def test_refuses_instead_of_guessing(changes, reason):
    with pytest.raises(PlanNotAvailable) as error:
        calculate_plan(**(BASE | changes))
    assert error.value.reason == reason


def test_age_and_meal_edges():
    assert age_in_months(date(2026, 10, 13), TODAY) == 1
    assert age_in_months(date(2026, 10, 12), TODAY) == 2
    assert split_meals(74, 4) == [19, 19, 18, 18]


def test_every_constant_is_sourced_or_marked_as_assumption():
    found = [v for v in vars(constants).values() if isinstance(v, constants.Constant)]
    found += constants.ACTIVITY.values()
    assert len(found) >= 10
    assert all(bool(c.source_url) != c.is_assumption for c in found)


def test_calculator_does_not_depend_on_ai():
    from pathlib import Path

    for file in Path(constants.__file__).parent.glob("*.py"):
        text = file.read_text(encoding="utf-8")
        assert "llama_index" not in text and "from ..ai" not in text
