import json
import re
from pathlib import Path

from .model import Brand

COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


class BrandError(ValueError):
    pass


def load_brand(path="brand.json"):
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise BrandError(f"нет файла {path}, скопируй brand.example.json и впиши свою бригаду") from None
    except json.JSONDecodeError as e:
        raise BrandError(f"{path}: ошибка в json, строка {e.lineno}") from None

    name = str(data.get("name", "")).strip()
    if not name:
        raise BrandError("в brand.json не указано название бригады (name)")

    color = str(data.get("color") or "#1f5fa8").strip()
    if not COLOR_RE.match(color):
        raise BrandError(f"цвет нужен вида #1f5fa8, а сейчас {color!r}")

    logo = str(data.get("logo") or "").strip() or None
    if logo:
        logo_path = Path(logo)
        if not logo_path.is_absolute():
            # путь считаем от папки, где лежит brand.json
            logo_path = path.parent / logo_path
        if not logo_path.is_file():
            raise BrandError(f"не нашёл логотип: {logo_path}")
        logo = str(logo_path)

    return Brand(name=name, phone=str(data.get("phone") or "").strip(), logo=logo, color=color)
