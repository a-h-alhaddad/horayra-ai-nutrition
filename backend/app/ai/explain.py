"""Plan explanation. Amounts are always fixed text; the model may only describe the food.

A small model once wrote "56 g in every meal" when 56 g was the daily total. The number
itself was valid, so checking numbers was not enough: it must not talk about amounts at all.
"""
import logging
import re

from llama_index.core.llms import ChatMessage

from ..catalog.repository import get_catalog
from ..config import get_settings
from ..text import has_arabic, normalize
from . import prompts
from .guard import supported
from .llm import AIUnavailable, get_llm, llm_lock, require_ollama
from .safety import is_medical

log = logging.getLogger(__name__)

_AMOUNT_WORDS = re.compile(
    r"\b(?:grams?|kcal|calori\w*|meals?|portions?|servings?|cups?|daily|per day|twice|half|double|"
    r"one|two|three|four|five|six)\b"
    r"|غرام|جرام|سعر|وجب|حصه|كوب|يوميا|مرتين|نصف|ضعف"
)


def template_text(result: dict, locale: str) -> str:
    c, pet, product = result["calculation"], result["pet"], result["product"]
    if locale == "ar":
        meals = "وجبتين" if c["meals_per_day"] == 2 else f"{c['meals_per_day']} وجبات"
        return (
            f"يحتاج قطك {pet['name']} إلى نحو {c['daily_kcal']} سعرة في اليوم، أي حوالي {c['daily_grams']} غرامًا "
            f"في اليوم كله من {product['name']['ar']}، مقسمة على {meals}. قد يختلف الاحتياج الفعلي بين "
            f"{c['daily_grams_min']} و{c['daily_grams_max']} غرامًا في اليوم، لذا تابع الوزن واستشر الطبيب البيطري."
        )
    return (
        f"{pet['name']} needs about {c['daily_kcal']} kcal a day. That is about {c['daily_grams']} g in total for "
        f"the whole day of {product['name']['en']}, split into {c['meals_per_day']} meals. Actual needs can range "
        f"from {c['daily_grams_min']} to {c['daily_grams_max']} g a day, so keep an eye on weight and ask your vet."
    )


def mentions_amounts(text: str) -> bool:
    return bool(re.search(r"\d", text) or _AMOUNT_WORDS.search(normalize(text)))


def explain(result: dict, locale: str) -> dict:
    """`text` is fixed and always present; `ai_text` is an optional remark about the food."""
    answer = {"text": template_text(result, locale), "ai_text": None, "note": None}
    product = get_catalog().get(result["product"]["id"])
    if locale not in get_settings().ai_text_locales or not product:
        return answer | {"note": "ai_text_off"}
    facts = f"{product.description.get(locale)} {'. '.join(product.benefits.get(locale))}"
    prompt = prompts.EXPLAIN.format(
        language=prompts.LANGUAGE[locale], name=result["pet"]["name"],
        product=product.name.get(locale), facts=facts,
    )
    try:
        require_ollama()
        with llm_lock:
            reply = get_llm().chat([ChatMessage(role="user", content=prompt)])
    except AIUnavailable as error:
        return answer | {"note": error.code}
    except Exception:
        log.exception("explanation failed")
        return answer | {"note": "ai_failed"}
    text = (reply.message.content or "").strip()
    right_language = has_arabic(text) == (locale == "ar")
    if text and right_language and supported(text, set()) and not mentions_amounts(text) and not is_medical(text):
        return answer | {"ai_text": text}
    return answer | {"note": "failed_check"}
