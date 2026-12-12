"""Deterministic medical guardrail. Runs before any model call."""
import re

from ..text import normalize

_EN = re.compile(
    r"\b(?:vomit\w*|throw(?:ing|s)? up|diarrh\w*|bleed\w*|blood\w*|seizure\w*|limp(?:ing|s)?|letharg\w*|"
    r"infect\w*|disease\w*|kidney\w*|diabet\w*|cancer\w*|tumou?r\w*|fever\w*|medic(?:ine|ines|ation|ations|al)|"
    r"dos(?:e|es|age)|antibiotic\w*|paracetamol|ibuprofen|aspirin|painkiller\w*|insulin|worm(?:s|er|ing)?|deworm\w*|"
    r"flea\w*|diagnos\w*|treatment\w*|cure[sd]?|prescri\w*|poison\w*|sick|illness\w*|vaccin\w*|symptom\w*|"
    r"not eating|won'?t eat|stopped eating|refus\w+ (?:to eat|food)|can'?t (?:pee|urinate)|stones?|crystals?|surgery)\b"
)
# Short Arabic words need whole-word matching: "مرض" (illness) is inside "المرضعة" (nursing).
_AR = re.compile(
    r"(?<!\w)[وفبلك]{0,2}(?:ال|ل)?(?:مرض|مريض|مريضه|امراض|مرضت|دم|دماء|سم|سموم|حمي|علاج|علاجه|علاجها|دواء|دوا|ادويه|"
    r"جرعه|جرعات|سكري|حصوات|حصوه|ورم|سرطان|عدوي|التهاب|التهابات|تشنج|تشنجات|تسمم|تسممت|لقاح|لقاحات|كلي)(?!\w)"
    r"|يتقي|تتقي|تقيؤ|استفراغ|يستفرغ|تستفرغ|قاعده? [يت]رجع|ترجيع|اسهال|نزيف|ينزف|تنزف|مضاد حيوي|مضادات حيويه|تشخيص|"
    r"تطعيم|فشل كلوي|باراسيتامول|بنادول|مسكنات|مسكن الم|انسولين|ديدان|براغيث|اعراض|خامل|"
    r"(?:ما|لا|مو|رافض\w*)\s(?:قاعده?\s)?(?:ياكل|تاكل|يتبول|تتبول)(?!\w)"
)

VET_MESSAGE = {
    "ar": "هذا سؤال صحي يحتاج إلى طبيب بيطري، ولا أستطيع تقديم تشخيص أو نصيحة دوائية. "
    "تواصل مع طبيبك البيطري، وإذا كانت الحالة عاجلة فتوجه إلى أقرب عيادة الآن. "
    "أستطيع مساعدتك في منتجات هريرة ومكوناتها وخطة الوجبات اليومية.",
    "en": "This is a health question for a veterinarian. I can't give a diagnosis or medication advice. "
    "Please contact your vet, and if it seems urgent, go to the nearest clinic now. "
    "I can help with Horayra products, their ingredients and daily feeding plans.",
}


def is_medical(text: str) -> bool:
    value = normalize(text)
    return bool(_EN.search(value) or _AR.search(value))
