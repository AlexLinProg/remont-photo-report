import logging
from pathlib import Path

from PIL import Image
from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from .model import Brand, PhotoPair, Report
from .photos import prepare

log = logging.getLogger(__name__)

FONTS_DIR =Path(__file__).resolve().parent.parent / "fonts"
FONT = "DejaVu"
FONT_BOLD = "DejaVu-Bold"

PAGE_W, PAGE_H = A4
MARGIN = 15 * mm
HEADER_H = 24 * mm
GRAY = HexColor("#666666")
LIGHT = HexColor("#eeeeee")
PHOTO_H = 72 * mm
GAP = 6 * mm
BOTTOM = MARGIN + 10 * mm

MONTHS = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля",
          "августа", "сентября", "октября", "ноября", "декабря"]


def register_fonts():
    if FONT in pdfmetrics.getRegisteredFontNames():
        return
    pdfmetrics.registerFont(TTFont(FONT, str(FONTS_DIR / "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont(FONT_BOLD, str(FONTS_DIR / "DejaVuSans-Bold.ttf")))


def format_day(d):
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


class _NumberedCanvas(canvas.Canvas):
    """Откладывает страницы до save(), чтобы написать «стр. N из M»."""

    def __init__(self, *args, footer="", **kwargs):
        super().__init__(*args, **kwargs)
        self._footer = footer
        self._pages = []

    def showPage(self):
        self._pages.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._pages)
        for num, state in enumerate(self._pages, 1):
            self.__dict__.update(state)
            self.setFillColor(GRAY)
            self.setFont(FONT, 8)
            self.drawString(MARGIN, MARGIN, self._footer)
            self.drawRightString(PAGE_W - MARGIN, MARGIN, f"стр. {num} из {total}")
            super().showPage()
        super().save()


class _Builder:
    def __init__(self, report: Report, brand: Brand, out):
        register_fonts()
        self.report = report
        self.brand = brand
        self.color = HexColor(brand.color)
        footer = " · ".join(x for x in (brand.name, brand.phone) if x)
        self.c = _NumberedCanvas(out, pagesize=A4, footer=footer)
        self.c.setTitle(f"Фотоотчёт: {report.object_name}")
        self.c.setAuthor(brand.name)
        self.width = PAGE_W - 2 * MARGIN
        self.y = 0

    def build(self):
        self._new_page()
        self._info()
        for pair in self.report.pairs:
            self._pair(pair)
        if self.report.comment.strip():
            self._comment()
        self.c.showPage()
        self.c.save()

    def _new_page(self):
        if self.y:
            self.c.showPage()
        self._header()
        self.y = PAGE_H - HEADER_H - 10 * mm

    def _header(self):
        c = self.c
        c.setFillColor(self.color)
        c.rect(0, PAGE_H - HEADER_H, PAGE_W, HEADER_H, stroke=0, fill=1)
        text_x = MARGIN
        if self.brand.logo:
            logo = ImageReader(self.brand.logo)
            box = HEADER_H - 8 * mm
            iw, ih = logo.getSize()
            scale = min(box / iw, box / ih)
            w, h = iw * scale, ih * scale
            c.setFillColor(white)
            c.roundRect(MARGIN - 1 * mm, PAGE_H - HEADER_H + 3 * mm, w + 2 * mm, box + 2 * mm, 2 * mm,
                        stroke=0, fill=1)
            c.drawImage(logo, MARGIN, PAGE_H - HEADER_H + 4 * mm + (box - h) / 2, w, h, mask="auto")
            text_x = MARGIN + w + 6 * mm
        c.setFillColor(white)
        c.setFont(FONT_BOLD, 15)
        c.drawString(text_x, PAGE_H - 12 * mm, self.brand.name)
        if self.brand.phone:
            c.setFont(FONT, 10)
            c.drawString(text_x, PAGE_H - 18 * mm, self.brand.phone)

    def _info(self):
        c = self.c
        c.setFillColor(self.color)
        c.setFont(FONT_BOLD, 20)
        c.drawString(MARGIN, self.y, "Фотоотчёт")
        self.y -= 10 * mm
        rows = [("Объект", self.report.object_name),
                ("Этап", self.report.stage),
                ("Дата", format_day(self.report.day))]
        label_w = 22 * mm
        for label, value in rows:
            c.setFillColor(GRAY)
            c.setFont(FONT, 10)
            c.drawString(MARGIN, self.y, label)
            c.setFillColor(HexColor("#222222"))
            c.setFont(FONT, 11)
            for line in simpleSplit(value, FONT, 11, self.width - label_w):
                c.drawString(MARGIN + label_w, self.y, line)
                self.y -= 5.5 * mm
            self.y -= 1.5 * mm
        self.y -= 4 * mm

    def _ensure(self, height):
        if self.y - height < BOTTOM:
            self._new_page()

    def _pair(self, pair: PhotoPair):
        c = self.c
        col_w = (self.width - GAP) / 2
        caption = simpleSplit(pair.caption, FONT, 10, self.width) if pair.caption else []
        self._ensure(7 * mm + PHOTO_H + len(caption) * 5 * mm + 8 * mm)
        for i, (label, path) in enumerate((("До", pair.before), ("После", pair.after))):
            x = MARGIN + i * (col_w + GAP)
            c.setFillColor(self.color)
            c.setFont(FONT_BOLD, 11)
            c.drawString(x, self.y, label)
            self._photo(path, x, self.y - 3 * mm - PHOTO_H, col_w, PHOTO_H)
        self.y -= 3 * mm + PHOTO_H + 6 * mm
        c.setFillColor(HexColor("#222222"))
        c.setFont(FONT, 10)
        for line in caption:
            c.drawString(MARGIN, self.y, line)
            self.y -= 5 * mm
        self.y -= 6 * mm

    def _placeholder(self, text, x, y, w, h):
        c = self.c
        c.setFillColor(LIGHT)
        c.rect(x, y, w, h, stroke=0, fill=1)
        c.setFillColor(GRAY)
        c.setFont(FONT, 10)
        c.drawCentredString(x + w / 2, y + h / 2, text)

    def _photo(self, path, x, y, w, h):
        if not path:
            self._placeholder("нет фото", x, y, w, h)
            return
        try:
            img = prepare(path)
        except (OSError, ValueError, Image.DecompressionBombError) as e:
            # один битый файл не должен ронять весь отчёт
            log.warning("не открылось фото %s: %s", path, e)
            self._placeholder("фото не открылось", x, y, w, h)
            return
        c = self.c
        iw, ih = img.getSize()
        scale = min(w / iw, h / ih)
        dw, dh = iw * scale, ih * scale
        c.drawImage(img, x + (w - dw) / 2, y + (h - dh) / 2, dw, dh)

    def _comment(self):
        c = self.c
        lines = []
        for par in self.report.comment.strip().splitlines():
            lines += simpleSplit(par, FONT, 11, self.width) or [""]
        self._ensure(8 * mm + 6 * mm * min(len(lines), 3))
        c.setFillColor(self.color)
        c.setFont(FONT_BOLD, 12)
        c.drawString(MARGIN, self.y, "Комментарий")
        self.y -= 7 * mm
        for line in lines:
            self._ensure(6 * mm)
            c.setFillColor(HexColor("#222222"))
            c.setFont(FONT, 11)
            c.drawString(MARGIN, self.y, line)
            self.y -= 6 * mm


def build_pdf(report: Report, brand: Brand, out):
    """out - путь к файлу или файловый объект (BytesIO)."""
    _Builder(report, brand, out).build()
