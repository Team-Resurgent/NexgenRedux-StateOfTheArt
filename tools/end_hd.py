"""Makes end_hd.png, the closing picture at three times its size with smooth-edged lettering, from art/end.png:
python tools/end_hd.py (needs Pillow; run after tools/extract.py)."""
from pathlib import Path

from PIL import Image, ImageFilter

ASSETS = Path(__file__).resolve().parent.parent / "media" / "sota" / "main" / "asset"

source = Image.open(ASSETS.parents[3] / "art" / "end.png").convert("RGB")
wide, high = source.size
# A stray line in the bottom right corner is left out.
source.paste((255, 255, 255), (wide - 20, high - 2, wide, high))
done = Image.new("RGB", (wide * 3, high * 3), (255, 255, 255))
# Each ink by itself: where it is, enlarged, softened and cut at half, then averaged down for a smooth edge.
for ink in ((0, 0, 0), (170, 187, 238)):
    where = Image.new("L", source.size)
    where.putdata([255 if pixel == ink else 0 for pixel in source.getdata()])
    big = where.resize((wide * 12, high * 12), Image.BICUBIC).filter(ImageFilter.GaussianBlur(3.5))
    edge = big.point(lambda v: min(max((v - 120) * 6 + 128, 0), 255)).resize(done.size, Image.LANCZOS)
    done.paste(ink, (0, 0), edge)

done.save(ASSETS / "end_hd.png", optimize=True)
print("end_hd.png", done.size)
