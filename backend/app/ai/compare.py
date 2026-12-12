"""Side-by-side product comparisons, built from the catalogue without the model.

A small model claimed two foods had different protein levels when both have 28%.
"""
import re

from ..catalog.repository import get_catalog
from ..catalog.schema import Product
from ..text import normalize
from .index import value_text

_COMPARE = re.compile(r"\b(?:differen\w*|compar\w*|versus|vs)\b|فرق|قارن|مقارن|يختلف|اختلاف")
_NAMES = {  # patterns for normalized text
    "adult": r"\badult|بالغ", "kitten": r"\bkitten|صغير", "sterilized": r"\bsterili[sz]ed|\bneutered|\bspayed|معقم",
    "hair-skin": r"\bhair|\bskin|شعر|جلد", "mother-kitten": r"\bmother|\bnursing|مرضع",
    "care-digestive": r"\bdigestive|هضم", "care-sensitive": r"\bsensitive|حساس", "care-urinary": r"\burinary|بول",
}


def products_to_compare(question: str) -> list[Product]:
    """The products named in a comparison question, or an empty list if it isn't one."""
    text = normalize(question)
    if not _COMPARE.search(text):
        return []
    found = [i for i, pattern in _NAMES.items() if re.search(pattern, text)]
    if "mother-kitten" in found and "kitten" in found and len(found) > 2:
        found.remove("kitten")  # "Mother & Kitten" is one product
    products = [p for i in found if (p := get_catalog().get(i))]
    return products if len(products) > 1 else []


def comparison_text(products: list[Product], locale: str) -> str:
    blocks = []
    for number, p in enumerate(products, 1):
        a = p.analysis
        protein, fat, fiber = (value_text(v, locale) for v in (a.protein, a.fat, a.fiber))
        if locale == "ar":
            facts = f"بروتين {protein}، دهون {fat}، ألياف {fiber}."
            benefits = f"المميزات: {'، '.join(p.benefits.ar)}."
        else:
            facts = f"Protein {protein}, fat {fat}, fiber {fiber}."
            benefits = f"Benefits: {', '.join(p.benefits.en)}."
        blocks.append(f"{p.name.get(locale)}\n{p.description.get(locale)}\n{facts}\n{benefits} [{number}]")
    return "\n\n".join(blocks)
