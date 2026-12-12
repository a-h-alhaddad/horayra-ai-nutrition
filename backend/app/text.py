"""Small shared text helpers for Arabic and English."""
import re

_DIACRITICS = re.compile(r"[ً-ٰٟـ]")
_LETTERS = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه"})
_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩٫", "0123456789.")


def normalize(text: str) -> str:
    """Lower-case, drop Arabic diacritics and unify letter and digit variants."""
    return _DIACRITICS.sub("", text).translate(_LETTERS).translate(_DIGITS).lower()


def has_arabic(text: str) -> bool:
    return bool(re.search(r"[؀-ۿ]", text))


def has_foreign_script(text: str) -> bool:
    """Small multilingual models sometimes slip into Chinese, Cyrillic and so on."""
    return bool(re.search(r"[Ѐ-ӿ฀-๿぀-ヿ㐀-鿿가-힯]", text))


def numbers_in(text: str) -> set[float]:
    """Numbers mentioned in a text, ignoring [1] citation marks and list numbering."""
    clean = text.translate(_DIGITS).replace("٬", ",")
    clean = re.sub(r"\[\d+(?:\s*,\s*\d+)*\]", " ", clean)
    clean = re.sub(r"(?m)^\s*\d+[.)\-]\s", " ", clean)
    clean = re.sub(r"(?<=\d),(?=\d{3}\b)", "", clean)
    return {float(n) for n in re.findall(r"\d+(?:\.\d+)?", clean)}
