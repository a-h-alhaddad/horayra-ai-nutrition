"""Recommendation agent: the model picks with tools, code decides what is allowed."""
import json
import logging
from collections.abc import Iterator
from datetime import date

from llama_index.core.llms import ChatMessage
from llama_index.core.tools import FunctionTool

from ..catalog.matching import eligible_products, requested_care
from ..catalog.repository import get_catalog
from ..catalog.schema import Product
from ..config import get_settings
from ..models import Pet
from ..nutrition.calculator import PlanNotAvailable, age_in_months
from ..plans import build_plan
from ..text import has_arabic, numbers_in
from . import prompts
from .guard import supported
from .llm import AIUnavailable, get_llm, llm_lock, require_ollama
from .safety import VET_MESSAGE, is_medical
from .search import semantic_search

log = logging.getLogger(__name__)


class Toolbox:
    """Tools for one pet. Every product they return has already passed the rules."""

    def __init__(self, pet: Pet, eligible: list[Product], locale: str):
        self.pet, self.locale = pet, locale
        self.eligible = {p.id: p for p in eligible}

    def get_pet_profile(self) -> dict:
        """Get the cat's age, weight, activity, breed and neutered status."""
        pet = self.pet
        return {
            "name": pet.name, "age_months": age_in_months(pet.birth_date, date.today()),
            "weight_kg": pet.weight_kg, "activity": str(pet.activity), "breed": pet.breed or "unknown",
            "neutered": pet.neutered, "nursing": pet.nursing,
        }

    def search_products(self, query: str) -> list[dict]:
        """Search the Horayra products that are suitable for this cat. Describe the need in a few words."""
        order = [p.id for p, _ in semantic_search(query, limit=8)]
        found = [self.eligible[i] for i in order if i in self.eligible]
        return [
            {"product_id": p.id, "name": p.name.get(self.locale), "description": p.description.get(self.locale)}
            for p in found[:4]
        ]

    def get_product(self, product_id: str) -> dict:
        """Get the benefits and analysis of one product by product_id."""
        product = self.eligible.get(product_id)
        if not product:
            return {"error": "unknown or unsuitable product_id"}
        return {
            "product_id": product.id, "benefits": product.benefits.get(self.locale),
            "protein_percent": product.analysis.protein.value, "fat_percent": product.analysis.fat.value,
            "sizes": product.sizes,
        }

    def calculate_feeding_plan(self, product_id: str) -> dict:
        """Calculate daily calories and grams of one product for this cat."""
        product = self.eligible.get(product_id)
        if not product:
            return {"error": "unknown or unsuitable product_id"}
        try:
            plan = build_plan(self.pet, product)["calculation"]
        except PlanNotAvailable as error:
            return {"error": error.reason}
        return {"daily_kcal": plan["daily_kcal"], "daily_grams": plan["daily_grams"]}

    def recommend_product(self, product_id: str, reason: str) -> dict:
        """Give the final recommendation: one product_id and a short reason."""
        return {"accepted": product_id in self.eligible}

    def tools(self) -> list[FunctionTool]:
        return [
            FunctionTool.from_defaults(fn=fn)
            for fn in (self.get_pet_profile, self.search_products, self.get_product,
                       self.calculate_feeding_plan, self.recommend_product)
        ]


class _NoDecision(Exception):
    """The model did not finish with a valid choice."""


def template_reason(product: Product, locale: str) -> str:
    benefits = product.benefits.get(locale)[:2]
    if locale == "ar":
        return f"{product.description.ar} أبرز المميزات: {'، '.join(benefits)}."
    return f"{product.description.en} Highlights: {', '.join(benefits)}."


def _result(product: Product, locale: str, decided_by: str, reason: str | None = None) -> dict:
    return {
        "type": "result", "product": product.model_dump(mode="json"), "decided_by": decided_by,
        "reason": reason or template_reason(product, locale), "reason_by": "ai" if reason else "rules",
        "ask_vet": product.line == "care",
    }


def recommend(pet: Pet, question: str | None, locale: str) -> Iterator[dict]:
    """Yield events: step..., then result, refused or none_suitable."""
    if question and is_medical(question):
        yield {"type": "refused", "text": VET_MESSAGE[locale]}
        return
    eligible = eligible_products(pet, get_catalog().all(), question)
    if not eligible:
        yield {"type": "none_suitable"}
        return
    if requested_care(question) and eligible[0].line == "care":
        # An explicit Care Line request is honoured by rule, without model judgement.
        yield _result(eligible[0], locale, "rules")
        return
    try:
        require_ollama()
        with llm_lock:
            yield from _run(Toolbox(pet, eligible, locale), question, locale)
            return
    except AIUnavailable as error:
        log.info("agent skipped: %s", error.code)
    except _NoDecision:
        log.info("agent made no valid choice; using rules")
    except Exception:
        log.exception("agent failed; using rules")
    yield _result(eligible[0], locale, "rules")


def _run(box: Toolbox, question: str | None, locale: str) -> Iterator[dict]:
    llm = get_llm()
    tools = {t.metadata.name: t for t in box.tools()}
    language = prompts.LANGUAGE[locale]
    history = [
        ChatMessage(role="system", content=prompts.AGENT_SYSTEM.format(language=language)),
        ChatMessage(role="user", content=question or "Which everyday food suits my cat best?"),
    ]
    facts: set[float] = set()
    reminded = False
    for _ in range(get_settings().agent_max_steps):
        response = llm.chat_with_tools(list(tools.values()), chat_history=history)
        calls = llm.get_tool_calls_from_response(response, error_on_no_tool_call=False)
        history.append(response.message)
        if not calls:
            if reminded:
                break
            # Small models sometimes chat instead of calling the next tool.
            reminded = True
            options = "; ".join(f"{p.id} = {p.name.en}" for p in box.eligible.values())
            history.append(ChatMessage(role="user", content=prompts.AGENT_REMINDER.format(options=options)))
            continue
        for call in calls:
            name, args = call.tool_name, call.tool_kwargs or {}
            if name == "recommend_product":
                product = box.eligible.get(str(args.get("product_id", "")))
                if not product:
                    raise _NoDecision
                yield {"type": "step", "tool": name}
                yield _result(product, locale, "agent", _checked(args.get("reason"), facts, locale))
                return
            if name in tools:
                try:
                    output = getattr(box, name)(**args)
                except TypeError:
                    output = {"error": "wrong arguments"}
                yield {"type": "step", "tool": name}
            else:
                output = {"error": "unknown tool"}
            content = json.dumps(output, ensure_ascii=False)
            facts |= numbers_in(content)
            history.append(
                ChatMessage(role="tool", content=content,
                            additional_kwargs={"name": name, "tool_call_id": call.tool_id})
            )
    raise _NoDecision


def _checked(reason: object, facts: set[float], locale: str) -> str | None:
    """Keep the model's wording only if it is safe, sourced and in the right language."""
    if locale not in get_settings().ai_text_locales:
        return None
    if not isinstance(reason, str) or not 15 <= len(reason.strip()) <= 500:
        return None
    ok = supported(reason, facts) and not is_medical(reason) and has_arabic(reason) == (locale == "ar")
    return reason.strip() if ok else None
