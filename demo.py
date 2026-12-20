"""Собирает пример отчёта по вымышленному ремонту: python demo.py [путь.pdf]"""
import sys
from datetime import date
from pathlib import Path

from sample import photos
from report import Brand, PhotoPair, Report
from report.pdf import build_pdf

OUT = Path("out/demo")


def main(target="examples/primer.pdf"):
    OUT.mkdir(parents=True, exist_ok=True)
    files = {}
    for name in ("wall_before", "wall_after", "floor_before", "floor_after", "bath_before", "bath_after"):
        path = OUT / f"{name}.jpg"
        getattr(photos, name)().save(path, quality=85)
        files[name] = str(path)
    logo = OUT / "logo.png"
    photos.logo().save(logo)

    brand = Brand(name="Бригада «Ровный угол»", phone="+7 (XXX) XXX-XX-XX", logo=str(logo))
    report = Report(
        object_name="ул. Примерная, 12, кв. 48 (вымышленный объект)",
        stage="Черновая отделка: стены, пол, санузел",
        day=date(2026, 12, 12),
        pairs=[
            PhotoPair(files["wall_before"], files["wall_after"],
                      "Кухня. Сбили старую плитку, выровняли стену штукатуркой, покрасили в два слоя."),
            PhotoPair(files["floor_before"], files["floor_after"],
                      "Комната. Вывезли мусор, сделали стяжку, уложили ламинат 33 класса."),
            PhotoPair(files["bath_before"], files["bath_after"],
                      "Санузел. Сняли старую плитку, гидроизоляция, новая плитка и ванна."),
        ],
        comment="Работы по этапу закончены в срок.\n"
                "На следующей неделе начинаем чистовую отделку в коридоре, материалы уже на объекте.",
    )
    Path(target).parent.mkdir(parents=True, exist_ok=True)
    build_pdf(report, brand, target)
    print(f"готово: {target}")


if __name__ == "__main__":
    main(*sys.argv[1:])
