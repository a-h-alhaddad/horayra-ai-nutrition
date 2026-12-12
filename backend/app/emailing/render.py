"""Renders a saved plan as an Arabic or English email."""
from email.message import EmailMessage
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from ..config import get_settings

_env = Environment(
    loader=FileSystemLoader(Path(__file__).parent / "templates"), autoescape=select_autoescape(["html"])
)

TEXT = {
    "ar": {
        "subject": "خطة وجبات {name} اليومية من هريرة", "title": "خطة الوجبات اليومية", "food": "الطعام",
        "kcal": "السعرات اليومية", "grams": "الكمية اليومية", "range": "النطاق المتوقع", "meals": "الوجبات",
        "switch": "الانتقال إلى الطعام الجديد", "days": "اليوم", "unit": "غرام", "kcal_unit": "سعرة",
        "calc": "الأرقام محسوبة وفق دليل ميرك البيطري، وليست جدول تغذية رسميًا من هريرة.",
        "vet": "هذه الخطة إرشادية ولا تغني عن استشارة الطبيب البيطري.", "energy": "ملاحظة عن السعرات",
    },
    "en": {
        "subject": "{name}'s daily feeding plan from Horayra", "title": "Daily feeding plan", "food": "Food",
        "kcal": "Daily calories", "grams": "Daily amount", "range": "Expected range", "meals": "Meals",
        "switch": "Switching to the new food", "days": "Days", "unit": "g", "kcal_unit": "kcal",
        "calc": "Calculated from the Merck Veterinary Manual. This is not an official Horayra feeding table.",
        "vet": "This plan is guidance only and does not replace your veterinarian.", "energy": "About the calories",
    },
}


def render_plan_email(result: dict, to: str, locale: str) -> EmailMessage:
    labels = TEXT[locale]
    context = {
        "t": labels, "locale": str(locale), "dir": "rtl" if locale == "ar" else "ltr", **result,
        "energy_note": (result["product"]["energy"].get("note") or {}).get(locale),
    }
    message = EmailMessage()
    # Collapsing whitespace also blocks header injection through the pet's name.
    message["Subject"] = " ".join(labels["subject"].format(name=result["pet"]["name"]).split())
    message["From"] = get_settings().email_from
    message["To"] = to
    message.set_content(_env.get_template("plan.txt").render(context))
    message.add_alternative(_env.get_template("plan.html").render(context), subtype="html")
    return message
