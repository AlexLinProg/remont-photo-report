from bot import flow
from bot.flow import Step
from report import Report


def go(draft, *items):
    reply = None
    for item in items:
        if item.endswith(".jpg"):
            reply = flow.handle_photo(draft, item)
        else:
            reply = flow.handle_text(draft, item)
    return reply


def test_full_report():
    draft, _ = flow.start()
    reply = go(draft, "кв. 48", "Черновая отделка", "a.jpg", "b.jpg", "стена", flow.DONE, "всё ок")
    assert reply.build
    report = draft.to_report()
    assert report.object_name == "кв. 48"
    assert report.stage == "Черновая отделка"
    assert len(report.pairs) == 1
    assert (report.pairs[0].before, report.pairs[0].after, report.pairs[0].caption) == ("a.jpg", "b.jpg", "стена")
    assert report.comment == "всё ок"


def test_two_pairs_and_skips():
    draft, _ = flow.start()
    go(draft, "дом", "Демонтаж", "a.jpg", "b.jpg", flow.SKIP, flow.MORE, flow.NO_PHOTO, "c.jpg", "пол")
    reply = go(draft, flow.DONE, flow.SKIP)
    assert reply.build
    assert [p.caption for p in draft.pairs] == ["", "пол"]
    assert draft.pairs[1].before is None and draft.pairs[1].after == "c.jpg"
    assert draft.comment == ""


def test_photo_after_pair_starts_new_one():
    draft, _ = flow.start()
    go(draft, "дом", "Демонтаж", "a.jpg", "b.jpg", flow.SKIP, "c.jpg")
    assert draft.step == Step.AFTER
    assert draft.current.before == "c.jpg"


def test_pair_without_photos_is_not_added():
    draft, _ = flow.start()
    reply = go(draft, "дом", "Демонтаж", flow.NO_PHOTO, flow.NO_PHOTO)
    assert draft.step == Step.BEFORE
    assert "хотя бы одно" in reply.text
    assert draft.pairs == []


def test_empty_and_long_text():
    draft, _ = flow.start()
    assert "Пусто" in flow.handle_text(draft, "   ").text
    assert "уложись" in flow.handle_text(draft, "x" * (flow.MAX_SHORT + 1)).text
    assert draft.step == Step.OBJECT


def test_photo_too_early():
    draft, _ = flow.start()
    reply = flow.handle_photo(draft, "a.jpg")
    assert draft.step == Step.OBJECT
    assert "объект" in reply.text


def test_text_instead_of_photo():
    draft, _ = flow.start()
    reply = go(draft, "дом", "Демонтаж", "а где фото")
    assert draft.step == Step.BEFORE
    assert flow.NO_PHOTO in reply.buttons


def test_filename():
    assert flow.filename(Report("ул. Примерная, 12/3", "x")).startswith("Фотоотчёт ул. Примерная, 12 3 ")
    assert flow.filename(Report("///", "x")).endswith(".pdf")
    assert "/" not in flow.filename(Report("a/b\\c", "x"))
