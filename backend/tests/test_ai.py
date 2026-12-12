"""AI behaviour with a fake model: the safeguards must hold whatever the model says."""
from types import SimpleNamespace

import pytest

from app.ai import agent, explain, rag
from app.ai.compare import products_to_compare
from app.ai.guard import guarded_sentences
from app.ai.index import Hit
from app.ai.safety import is_medical
from app.catalog.repository import get_catalog
from app.plans import build_plan


@pytest.mark.parametrize("text", [
    "My cat is vomiting, what should I give her?", "What dose of paracetamol is safe?", "Does she have kidney disease?",
    "قطتي تتقيأ", "وش علاج الإسهال؟", "قطتي ما تاكل من يومين", "كم جرعة المضاد الحيوي؟", "قطتي فيها دم", "القطة مريضة",
])
def test_medical_questions_are_caught(text):
    assert is_medical(text)


@pytest.mark.parametrize("text", [
    "What food suits a nursing mother?", "Which product is for sensitive stomach?", "Is there soy in it?",
    "وش يناسب الأم المرضعة؟", "هل فيه أملاح معدنية؟", "منتج للجهاز البولي", "كيف أحافظ على جسم قطتي؟", "كم نسبة الدهون؟",
])
def test_ordinary_questions_pass(text):
    assert not is_medical(text)


def test_guard_drops_invented_numbers_and_foreign_scripts():
    tokens = ["Protein is 32%. ", "Fat is 99%. ", "很好吃的。\n", "It has 3,985 kcal."]
    assert "".join(guarded_sentences(tokens, {32.0, 3985.0})) == "Protein is 32%. It has 3,985 kcal."


def fake_rag(monkeypatch, reply, hits):
    llm = SimpleNamespace(stream_chat=lambda _: (SimpleNamespace(delta=c) for c in reply))
    monkeypatch.setattr(rag, "require_ollama", lambda: None)
    monkeypatch.setattr(rag, "get_llm", lambda: llm)
    monkeypatch.setattr(rag.index, "retrieve", lambda *_: hits)


def hit(text, score=0.6, product_id="", verbatim=False):
    return Hit(text, score, {"title": "T", "url": "https://horayra.life", "kind": "official",
                             "product_id": product_id, "verbatim": verbatim})


def run(question):
    events = list(rag.answer(question))
    return events, "".join(e["text"] for e in events if e["type"] == "text")


def test_citations_only_point_to_retrieved_sources(monkeypatch):
    fake_rag(monkeypatch, "Protein is 32% [1][7]. [1] Good food.", [hit("Protein 32%")])
    events, text = run("protein?")
    assert text == "Protein is 32% [1]. Good food. [1]"
    assert events[0]["sources"][0]["number"] == 1 and events[-1]["cited"] == [1]


def test_generated_health_claims_are_dropped(monkeypatch):
    fake_rag(monkeypatch, "It cures kidney disease [1]. It has chicken [1].", [hit("Chicken")])
    assert run("what is in it?")[1] == "It has chicken [1]."


def test_unconfirmed_calories_always_carry_a_caveat(monkeypatch):
    fake_rag(monkeypatch, "It has 3985 kcal/kg [1].", [hit("Energy 3985 kcal/kg", product_id="kitten")])
    assert "confirm" in run("calories?")[0][-1]["caveats"][0]


def test_low_similarity_never_reaches_the_model(monkeypatch):
    fake_rag(monkeypatch, "Paris.", [hit("x", score=0.05)])
    events, text = run("capital of France?")
    assert events[-1]["kind"] == "no_answer" and "Paris" not in text


def test_schedules_are_quoted_not_paraphrased(monkeypatch):
    fake_rag(monkeypatch, "garbled", [hit("Title\n- Days 1-2: 25%", verbatim=True)])
    assert run("how to switch?")[1] == "- Days 1-2: 25% [1]"


@pytest.mark.parametrize(("question", "expected"), [
    ("وش الفرق بين طعام القطط المعقمة والقطط البالغة؟", {"adult", "sterilized"}),
    ("Compare Mother & Kitten with Adult", {"adult", "mother-kitten"}),
    ("Is the adult food good?", set()),
    ("What is the difference?", set()),
])
def test_comparisons_come_from_the_catalogue(question, expected):
    assert {p.id for p in products_to_compare(question)} == expected
    if expected:
        events, text = run(question)  # works without the model
        assert events[-1]["cited"] == [1, 2] and "28%" in text


def test_disputed_ingredient_lists_carry_a_caveat(monkeypatch):
    note = get_catalog().get("adult").ingredients.note.en
    fake_rag(monkeypatch, "It has corn [1].", [hit(f"Corn. {note}", product_id="adult")])
    assert run("ingredients?")[0][-1]["caveats"] == [note]


def test_medical_question_gets_the_vet_message():
    events, text = run("قطتي مريضة وش أسوي؟")
    assert events[-1]["kind"] == "vet" and "بيطري" in text


class FakeAgentLLM:
    def __init__(self, calls):
        self.calls = iter(calls)

    def chat_with_tools(self, *_, **__):
        return SimpleNamespace(message=SimpleNamespace(role="assistant"), call=next(self.calls, None))

    def get_tool_calls_from_response(self, response, **_):
        if not response.call:
            return []
        name, args = response.call
        return [SimpleNamespace(tool_name=name, tool_kwargs=args, tool_id="1")]


def recommend(monkeypatch, pet, calls, question=None):
    monkeypatch.setattr(agent, "require_ollama", lambda: None)
    monkeypatch.setattr(agent, "get_llm", lambda: FakeAgentLLM(calls))
    monkeypatch.setattr(agent, "semantic_search", lambda *_, **__: [(p, 1.0) for p in get_catalog().all()])
    return list(agent.recommend(pet, question, "en"))


def test_agent_uses_tools_then_recommends(monkeypatch, make_pet):
    reason = "She is neutered, and this food helps maintain an ideal weight."
    events = recommend(monkeypatch, make_pet(), [
        ("get_pet_profile", {}), ("search_products", {"query": "weight"}),
        ("recommend_product", {"product_id": "sterilized", "reason": reason})])
    assert [e.get("tool") for e in events[:3]] == ["get_pet_profile", "search_products", "recommend_product"]
    assert (events[-1]["decided_by"], events[-1]["reason"]) == ("agent", reason)


@pytest.mark.parametrize("bad_id", ["kitten", "super-salmon-9000"])
def test_agent_cannot_pick_unsuitable_or_invented_products(monkeypatch, make_pet, bad_id):
    events = recommend(monkeypatch, make_pet(), [("recommend_product", {"product_id": bad_id, "reason": "Great."})])
    assert (events[-1]["decided_by"], events[-1]["product"]["id"]) == ("rules", "sterilized")


def test_agent_reason_with_invented_number_is_replaced(monkeypatch, make_pet):
    events = recommend(monkeypatch, make_pet(), [
        ("recommend_product", {"product_id": "adult", "reason": "It contains 75% real salmon protein."})])
    assert events[-1]["product"]["id"] == "adult"
    assert events[-1]["reason_by"] == "rules" and "75" not in events[-1]["reason"]


def test_agent_is_reminded_once_when_it_calls_no_tool(monkeypatch, make_pet):
    pick = ("recommend_product", {"product_id": "adult", "reason": "A good everyday food for her."})
    assert recommend(monkeypatch, make_pet(), [None, pick])[-1]["decided_by"] == "agent"
    assert recommend(monkeypatch, make_pet(), [None, None, pick])[-1]["decided_by"] == "rules"


def test_agent_stops_after_the_step_limit(monkeypatch, make_pet):
    events = recommend(monkeypatch, make_pet(), [("get_pet_profile", {})] * 50)
    assert len([e for e in events if e["type"] == "step"]) == 4 and events[-1]["decided_by"] == "rules"


def test_care_line_request_is_flagged_for_the_vet(monkeypatch, make_pet):
    events = recommend(monkeypatch, make_pet(), [], "food for sensitive stomach")
    assert events[-1]["product"]["id"] == "care-sensitive" and events[-1]["ask_vet"]


@pytest.mark.parametrize(("reply", "shown"), [
    ("Sterilized food helps Lulu stay active.", True),
    ("Give 60 g in every meal.", False),  # a valid number used wrongly
    ("Split it into two meals.", False),
    ("It cures kidney disease.", False),
])
def test_model_never_writes_about_amounts(monkeypatch, make_pet, reply, shown):
    result = build_plan(make_pet(), get_catalog().get("sterilized"))
    llm = SimpleNamespace(chat=lambda _: SimpleNamespace(message=SimpleNamespace(content=reply)))
    monkeypatch.setattr(explain, "require_ollama", lambda: None)
    monkeypatch.setattr(explain, "get_llm", lambda: llm)
    out = explain.explain(result, "en")
    assert "60 g in total for the whole day" in out["text"]
    assert out["ai_text"] == (reply if shown else None)


def test_arabic_remarks_are_off_by_default(monkeypatch, make_pet):
    result = build_plan(make_pet(), get_catalog().get("sterilized"))
    monkeypatch.setattr(explain, "get_llm", lambda: pytest.fail("the model must not be called"))
    out = explain.explain(result, "ar")
    assert out["ai_text"] is None and "في اليوم كله" in out["text"]
    assert agent._checked("سبب طويل بما يكفي للعرض هنا", set(), "ar") is None
