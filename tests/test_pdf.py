from datetime import date

import pytest
from PIL import Image

from report import Brand, PhotoPair, Report
from report.pdf import build_pdf, format_day
from report.photos import prepare


@pytest.fixture
def photo(tmp_path):
    path = tmp_path / "a.jpg"
    Image.new("RGB", (800, 600), "#808080").save(path)
    return str(path)


def pages(pdf_bytes):
    return pdf_bytes.count(b"/Type /Page\n") or pdf_bytes.count(b"/Type /Page ")


def test_builds_pdf(tmp_path, photo):
    out = tmp_path / "r.pdf"
    report = Report("кв. 48", "Черновая", [PhotoPair(photo, photo, "стена")], "ok", date(2026, 12, 12))
    build_pdf(report, Brand("Бригада", "+7 (XXX) XXX-XX-XX"), str(out))
    data = out.read_bytes()
    assert data.startswith(b"%PDF")
    assert pages(data) == 1


def test_many_pairs_go_to_next_pages(tmp_path, photo):
    out = tmp_path / "r.pdf"
    report = Report("кв. 48", "Черновая", [PhotoPair(photo, photo)] * 7)
    build_pdf(report, Brand("Бригада"), str(out))
    assert pages(out.read_bytes()) >= 3


def test_missing_and_broken_photos_dont_crash(tmp_path, photo):
    bad = tmp_path / "bad.jpg"
    bad.write_text("не картинка")
    out = tmp_path / "r.pdf"
    report = Report("кв. 48", "Черновая", [PhotoPair(None, photo), PhotoPair(str(bad), None)])
    build_pdf(report, Brand("Бригада"), str(out))
    assert out.read_bytes().startswith(b"%PDF")


def test_logo_in_header(tmp_path):
    logo = tmp_path / "logo.png"
    Image.new("RGBA", (200, 100), (255, 0, 0, 128)).save(logo)
    out = tmp_path / "r.pdf"
    build_pdf(Report("кв. 48", "Черновая"), Brand("Бригада", logo=str(logo)), str(out))
    assert out.stat().st_size > 0


def test_long_comment_wraps_to_next_page(tmp_path):
    out = tmp_path / "r.pdf"
    build_pdf(Report("кв. 48", "Черновая", comment="очень длинный комментарий " * 600), Brand("Бригада"), str(out))
    assert pages(out.read_bytes()) >= 2


def test_prepare_rotates_and_shrinks(tmp_path):
    path = tmp_path / "big.jpg"
    img = Image.new("RGB", (4000, 3000))
    exif = img.getexif()
    exif[0x0112] = 6  # телефон держали вертикально
    img.save(path, exif=exif)
    assert prepare(str(path)).getSize() == (1200, 1600)


def test_format_day():
    assert format_day(date(2026, 3, 1)) == "1 марта 2026"
