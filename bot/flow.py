"""Диалог сборки отчёта. Без телеграма, чтобы можно было гонять тестами."""
from dataclasses import dataclass, field
from enum import Enum, auto

from report import PhotoPair, Report

NO_PHOTO = "Нет фото"
SKIP = "Пропустить"
MORE = "Ещё пара фото"
DONE = "Готово"
MAX_SHORT = 200
MAX_LONG = 1500
STAGES = ["Демонтаж", "Черновая отделка", "Чистовая отделка", "Электрика", "Сантехника"]


class Step(Enum):
    OBJECT = auto()
    STAGE = auto()
    BEFORE = auto()
    AFTER = auto()
    CAPTION = auto()
    MORE = auto()
    COMMENT = auto()
    DONE = auto()


@dataclass
class Draft:
    step: Step = Step.OBJECT
    object_name: str = ""
    stage: str = ""
    pairs: list[PhotoPair] = field(default_factory=list)
    current: PhotoPair = field(default_factory=PhotoPair)
    comment: str = ""

    def to_report(self):
        return Report(object_name=self.object_name, stage=self.stage, pairs=list(self.pairs), comment=self.comment)


@dataclass
class Reply:
    text: str
    buttons: list[str] = field(default_factory=list)
    build: bool = False


def start():
    return Draft(), Reply("Новый отчёт. Какой объект? Адрес или как вы его называете")


def _ask_before(draft, prefix=""):
    draft.step = Step.BEFORE
    draft.current = PhotoPair()
    return Reply(prefix + "Пришли фото ДО", [NO_PHOTO])


def handle_text(draft: Draft, text: str) -> Reply:
    text = text.strip()
    if not text:
        return Reply("Пусто, напиши текстом")
    limit = MAX_LONG if draft.step == Step.COMMENT else MAX_SHORT
    if len(text) > limit:
        return Reply(f"Длинновато, уложись в {limit} символов")

    if draft.step == Step.OBJECT:
        draft.object_name = text
        draft.step = Step.STAGE
        return Reply("Какой этап? Можно выбрать или написать свой", STAGES)

    if draft.step == Step.STAGE:
        draft.stage = text
        return _ask_before(draft)

    if draft.step == Step.BEFORE:
        if text == NO_PHOTO:
            draft.step = Step.AFTER
            return Reply("Ок, без фото до. Пришли фото ПОСЛЕ", [NO_PHOTO])
        return Reply("Жду фото ДО (или нажми «Нет фото»)", [NO_PHOTO])

    if draft.step == Step.AFTER:
        if text == NO_PHOTO:
            return _after_done(draft)
        return Reply("Жду фото ПОСЛЕ (или нажми «Нет фото»)", [NO_PHOTO])

    if draft.step == Step.CAPTION:
        draft.current.caption = "" if text == SKIP else text
        draft.pairs.append(draft.current)
        draft.current = PhotoPair()
        draft.step = Step.MORE
        return Reply(f"Пар в отчёте: {len(draft.pairs)}. Добавить ещё или собираем?", [MORE, DONE])

    if draft.step == Step.MORE:
        if text == MORE:
            return _ask_before(draft)
        if text == DONE:
            draft.step = Step.COMMENT
            return Reply("Короткий комментарий для клиента? Что сделано, что дальше", [SKIP])
        return Reply("Нажми «Ещё пара фото» или «Готово»", [MORE, DONE])

    if draft.step == Step.COMMENT:
        draft.comment = "" if text == SKIP else text
        draft.step = Step.DONE
        return Reply("Собираю PDF...", build=True)

    return Reply("Отчёт уже собран. Новый - /new")


def handle_photo(draft: Draft, path: str) -> Reply:
    if draft.step == Step.MORE:
        # прислали фото без кнопки - значит, начали новую пару
        _ask_before(draft)

    if draft.step == Step.BEFORE:
        draft.current.before = path
        draft.step = Step.AFTER
        return Reply("Есть. Теперь фото ПОСЛЕ", [NO_PHOTO])

    if draft.step == Step.AFTER:
        draft.current.after = path
        return _after_done(draft)

    if draft.step in (Step.OBJECT, Step.STAGE):
        return Reply("Фото чуть позже, сначала " + ("объект" if draft.step == Step.OBJECT else "этап"))

    return Reply("Сейчас фото не жду")


def _after_done(draft):
    if not draft.current.before and not draft.current.after:
        return _ask_before(draft, "В паре нужно хотя бы одно фото. ")
    draft.step = Step.CAPTION
    return Reply("Подпиши пару: что сделали", [SKIP])


def filename(report: Report):
    # клиенту приходит файл с понятным именем, а не otchet.pdf
    name = "".join(ch if ch.isalnum() or ch in " .,-" else " " for ch in report.object_name)
    name = " ".join(name.split())[:60].strip(" .,-")
    parts = ["Фотоотчёт", name, report.day.strftime("%d.%m.%Y")]
    return " ".join(p for p in parts if p) + ".pdf"
