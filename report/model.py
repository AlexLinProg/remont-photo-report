from dataclasses import dataclass, field
from datetime import date


@dataclass
class Brand:
    """Данные бригады для шапки отчёта."""
    name: str
    phone: str = ""
    logo: str | None = None
    color: str = "#1f5fa8"


@dataclass
class PhotoPair:
    before: str | None = None
    after: str | None = None
    caption: str = ""


@dataclass
class Report:
    object_name: str
    stage: str
    pairs: list[PhotoPair] = field(default_factory=list)
    comment: str = ""
    day: date = field(default_factory=date.today)
