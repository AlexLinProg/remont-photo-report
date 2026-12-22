import json
from pathlib import Path

from .model import Brand


def load_brand(path="brand.json"):
    path = Path(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    return Brand(
        name=data["name"],
        phone=data.get("phone", ""),
        logo=data.get("logo") or None,
        color=data.get("color", "#1f5fa8"),
    )
