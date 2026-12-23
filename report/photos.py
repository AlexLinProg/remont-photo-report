from io import BytesIO

from PIL import Image, ImageOps
from reportlab.lib.utils import ImageReader

MAX_SIDE = 1600


def prepare(path, max_side=MAX_SIDE):
    """Открывает фото, разворачивает по EXIF и ужимает, отдаёт готовое для reportlab."""
    with Image.open(path) as img:
        img = ImageOps.exif_transpose(img)
        img = img.convert("RGB")
        img.thumbnail((max_side, max_side))
        buf = BytesIO()
        img.save(buf, "JPEG", quality=82)
    buf.seek(0)
    return ImageReader(buf)
