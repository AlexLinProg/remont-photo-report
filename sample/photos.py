"""Рисованные «фото» для примера, чтобы не таскать в репо чужие снимки."""
import random

from PIL import Image, ImageDraw, ImageFilter

SIZE = (1200, 900)


def _finish(img, seed):
    # шум и лёгкое размытие, чтобы было похоже на снимок с телефона, а не на заливку
    noise = Image.effect_noise(img.size, 18).convert("RGB")
    img = Image.blend(img, noise, 0.06)
    vignette = Image.new("L", img.size, 0)
    d = ImageDraw.Draw(vignette)
    w, h = img.size
    d.ellipse((-w * 0.2, -h * 0.25, w * 1.2, h * 1.25), fill=255)
    vignette = vignette.filter(ImageFilter.GaussianBlur(120))
    dark = Image.new("RGB", img.size, (30, 30, 30))
    img = Image.composite(img, dark, vignette)
    return img.filter(ImageFilter.GaussianBlur(0.8))


def wall_before(seed=1):
    rnd = random.Random(seed)
    img = Image.new("RGB", SIZE, (150, 146, 138))
    d = ImageDraw.Draw(img)
    for _ in range(400):
        x, y = rnd.randrange(SIZE[0]), rnd.randrange(SIZE[1])
        r = rnd.randrange(10, 60)
        c = rnd.randrange(120, 175)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(c, c - 4, c - 10))
    # остатки старой плитки
    for row in range(3):
        for col in range(4):
            if rnd.random() < 0.6:
                x, y = 80 + col * 150, 520 + row * 110
                d.rectangle((x, y, x + 140, y + 100), fill=(110, 150, 140), outline=(90, 90, 90), width=4)
    # трещины
    for _ in range(5):
        x, y = rnd.randrange(300, 1100), rnd.randrange(50, 400)
        for _ in range(12):
            nx, ny = x + rnd.randrange(-40, 40), y + rnd.randrange(10, 40)
            d.line((x, y, nx, ny), fill=(60, 58, 55), width=3)
            x, y = nx, ny
    d.rectangle((0, 820, SIZE[0], SIZE[1]), fill=(95, 90, 85))
    return _finish(img, seed)


def wall_after(seed=2):
    img = Image.new("RGB", SIZE, (226, 214, 192))
    d = ImageDraw.Draw(img)
    # плинтус и розетка
    d.rectangle((0, 800, SIZE[0], 830), fill=(245, 245, 240))
    d.rectangle((0, 830, SIZE[0], SIZE[1]), fill=(170, 130, 95))
    d.rounded_rectangle((820, 600, 900, 680), 10, fill=(250, 250, 250), outline=(200, 200, 200), width=3)
    d.ellipse((842, 628, 852, 638), fill=(80, 80, 80))
    d.ellipse((868, 628, 878, 638), fill=(80, 80, 80))
    # свет из окна сбоку
    light = Image.new("RGB", SIZE, (255, 248, 235))
    mask = Image.linear_gradient("L").rotate(90).resize(SIZE)
    img = Image.composite(img, light, mask.point(lambda v: 150 + v // 3))
    return _finish(img, seed)


def floor_before(seed=3):
    rnd = random.Random(seed)
    img = Image.new("RGB", SIZE, (128, 124, 118))
    d = ImageDraw.Draw(img)
    for _ in range(1500):
        x, y = rnd.randrange(SIZE[0]), rnd.randrange(SIZE[1])
        c = rnd.randrange(90, 160)
        d.point((x, y), fill=(c, c, c))
    # мусор и мешок
    for _ in range(40):
        x, y = rnd.randrange(SIZE[0]), rnd.randrange(300, SIZE[1])
        s = rnd.randrange(8, 30)
        d.polygon([(x, y), (x + s, y + 3), (x + s // 2, y + s)], fill=(rnd.randrange(60, 200),) * 3)
    d.rounded_rectangle((760, 180, 1050, 520), 40, fill=(215, 205, 185), outline=(160, 150, 130), width=5)
    d.line((100, 700, 600, 520), fill=(70, 70, 70), width=5)
    return _finish(img, seed)


def floor_after(seed=4):
    rnd = random.Random(seed)
    img = Image.new("RGB", SIZE, (190, 150, 110))
    d = ImageDraw.Draw(img)
    plank_h = 90
    for i, y in enumerate(range(0, SIZE[1], plank_h)):
        shift = (i * 370) % 900
        base = rnd.randrange(165, 200)
        x = -shift
        while x < SIZE[0]:
            tone = base + rnd.randrange(-12, 12)
            d.rectangle((x, y, x + 900, y + plank_h), fill=(tone, int(tone * 0.78), int(tone * 0.56)),
                        outline=(120, 90, 60), width=2)
            for _ in range(6):
                yy = y + rnd.randrange(8, plank_h - 8)
                d.line((x + 20, yy, x + 880, yy + rnd.randrange(-4, 4)), fill=(tone - 18, int(tone * 0.7), int(tone * 0.5)))
            x += 900
    return _finish(img, seed)


def bath_before(seed=5):
    rnd = random.Random(seed)
    img = Image.new("RGB", SIZE, (70, 110, 95))
    d = ImageDraw.Draw(img)
    for row in range(0, SIZE[1], 100):
        for col in range(0, SIZE[0], 100):
            if rnd.random() < 0.25:
                d.rectangle((col, row, col + 100, row + 100), fill=(140, 135, 125))
            else:
                g = rnd.randrange(95, 125)
                d.rectangle((col + 3, row + 3, col + 97, row + 97), fill=(60, g, 90))
    d.rectangle((150, 650, 1050, SIZE[1]), fill=(230, 228, 215), outline=(150, 150, 140), width=6)
    d.ellipse((560, 700, 620, 740), fill=(120, 90, 60))
    return _finish(img, seed)


def bath_after(seed=6):
    img = Image.new("RGB", SIZE, (200, 200, 198))
    d = ImageDraw.Draw(img)
    for row in range(0, SIZE[1], 150):
        for col in range(0, SIZE[0], 75):
            d.rectangle((col + 2, row + 2, col + 73, row + 148), fill=(244, 244, 242))
    d.rectangle((150, 650, 1050, SIZE[1]), fill=(255, 255, 255), outline=(210, 210, 210), width=6)
    d.rounded_rectangle((880, 250, 960, 420), 20, fill=(190, 195, 200))
    d.line((920, 420, 920, 600), fill=(170, 175, 180), width=12)
    return _finish(img, seed)


def logo():
    img = Image.new("RGBA", (400, 400), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((10, 10, 390, 390), 60, fill=(31, 95, 168))
    d.polygon([(200, 60), (340, 190), (60, 190)], fill=(255, 255, 255))
    d.rectangle((95, 190, 305, 330), fill=(255, 255, 255))
    d.rectangle((95, 300, 305, 330), fill=(255, 190, 40))
    d.line((130, 300, 270, 200), fill=(31, 95, 168), width=14)
    return img
