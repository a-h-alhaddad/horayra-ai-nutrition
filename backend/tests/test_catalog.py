from datetime import date

import pytest

from app.catalog.matching import eligible_products
from app.catalog.repository import get_catalog
from app.config import BACKEND_DIR


def ids(pet, question=None, **options):
    return [p.id for p in eligible_products(pet, get_catalog().all(), question, **options)]


def test_every_nutrition_value_has_a_source_and_non_official_ones_a_note():
    products = get_catalog().all()
    assert len(products) == 8
    for product in products:
        for value in (product.energy, *vars(product.analysis).values()):
            assert value.source_url.startswith("https://horayra.life/")
            assert value.status == "official" or value.note
        assert (BACKEND_DIR.parent / "frontend/public" / product.image.lstrip("/")).is_file()


def test_unpublished_calories_are_marked_demo():
    assert {p.id for p in get_catalog().all() if p.energy.status == "demo"} == {
        "care-digestive", "care-sensitive", "care-urinary"}


def test_values_that_conflict_with_the_bag_are_not_called_official():
    conflicts = {(p.id, name) for p in get_catalog().all()
                 for name, value in vars(p.analysis).items() if value.status == "unconfirmed"}
    assert conflicts == {("kitten", "fat"), ("hair-skin", "protein"),
                         ("mother-kitten", "protein"), ("mother-kitten", "fat")}


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({}, ["sterilized", "adult", "hair-skin"]),
        ({"neutered": False}, ["adult", "hair-skin"]),
        ({"neutered": False, "nursing": True}, ["mother-kitten"]),
        ({"birth_date": date(2026, 7, 1)}, ["kitten"]),
        ({"birth_date": date(2026, 11, 20)}, []),
    ],
)
def test_suitable_products(make_pet, changes, expected):
    assert ids(make_pet(**changes), today=date(2026, 12, 12)) == expected


def test_care_line_only_on_request(make_pet):
    assert ids(make_pet(), "something for sensitive stomach")[0] == "care-sensitive"
    assert ids(make_pet(), "أبغى أكل للجهاز البولي")[0] == "care-urinary"
    assert ids(make_pet(), "شعرها يتساقط")[0] == "hair-skin"
    assert not any(i.startswith("care") for i in ids(make_pet(), "everyday food"))
