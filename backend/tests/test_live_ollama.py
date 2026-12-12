"""Slow checks against the real local models: pytest -m ollama"""
import pytest

from app.ai import index, rag
from app.ai.agent import recommend
from app.ai.search import semantic_search

pytestmark = pytest.mark.ollama


@pytest.fixture(scope="module", autouse=True)
def built_index():
    index.build_index()  # in the temporary test storage


@pytest.mark.parametrize("question", ["Does Horayra food contain soy?", "كم نسبة البروتين في طعام القطط الصغيرة؟"])
def test_answers_cite_sources(question):
    events = list(rag.answer(question))
    assert events[0]["type"] == "sources"
    assert events[-1]["kind"] == "answer" and events[-1]["cited"]


def test_search_works_across_languages():
    assert semantic_search("قطتي شعرها يتساقط")[0][0].id == "hair-skin"
    assert semantic_search("food for a spayed cat that gains weight")[0][0].id == "sterilized"


def test_agent_recommends_a_suitable_product(make_pet):
    result = list(recommend(make_pet(), None, "en"))[-1]
    assert result["product"]["id"] in {"sterilized", "adult", "hair-skin"}
