"""Small helpers shared by backend and UI."""
from backend.config import CROP_EMOJI

PRETTY = {"kidneybeans": "Kidney Beans", "pigeonpeas": "Pigeon Peas", "mothbeans": "Moth Beans",
          "mungbean": "Mung Bean", "blackgram": "Black Gram"}


def pretty(crop: str) -> str:
    c = str(crop).lower()
    return PRETTY.get(c, c.title())


def emoji(crop: str) -> str:
    return CROP_EMOJI.get(str(crop).lower(), "🌱")


def level(value: float, low: float, high: float) -> str:
    return "Low" if value < low else ("High" if value > high else "Medium")


def ph_class(ph: float) -> str:
    if ph < 5.5:
        return "Strongly acidic"
    if ph < 6.5:
        return "Slightly acidic"
    if ph <= 7.5:
        return "Neutral"
    if ph <= 8.5:
        return "Alkaline"
    return "Strongly alkaline"
