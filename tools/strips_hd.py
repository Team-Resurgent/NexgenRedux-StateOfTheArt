"""Makes strips_hd.png, the word strips at three times their size, from art/strips.png: python tools/strips_hd.py
(needs Pillow; run after tools/extract.py)."""
from pathlib import Path

from PIL import Image, ImageFilter

ASSETS = Path(__file__).resolve().parent.parent / "media" / "sota" / "main" / "asset"
WIDE, HIGH, COUNT = 224, 46, 21

source = Image.open(ASSETS.parents[3] / "art" / "strips.png").convert("RGB")
# Three to a row, as the engine takes no picture over 2048 either way: the 21 of one palette, then of the other.
done = Image.new("RGB", (WIDE * 9, HIGH * 3 * 14))
# The same words in two palettes, side by side: black ground in one, light in the other.
dark, light = source.getpixel((0, 0)), source.getpixel((WIDE, 0))
full = Image.new("RGB", (1, 1), light).convert("L").getpixel((0, 0))


def smooth(value):
    """A soft-edged threshold at half: the letter's edge, wherever the enlarged shades cross it."""
    return min(max(int((value - 128) * 4 + 128), 0), 255)


for number in range(COUNT):
    # How much of each pixel the letter covers, from the first palette's greys.
    cover = source.crop((0, number * HIGH, WIDE, (number + 1) * HIGH)).convert("L")
    cover = cover.point([min(v * 255 // full, 255) for v in range(256)])
    big = cover.resize((WIDE * 12, HIGH * 12), Image.BICUBIC).filter(ImageFilter.GaussianBlur(7))
    edge = big.point(smooth).resize((WIDE * 3, HIGH * 3), Image.LANCZOS)
    for side, (ground, ink) in enumerate(((dark, light), (light, dark))):
        word = Image.composite(Image.new("RGB", edge.size, ink), Image.new("RGB", edge.size, ground), edge)
        line, column = divmod(side * COUNT + number, 3)
        done.paste(word, (column * WIDE * 3, line * HIGH * 3))

done.save(ASSETS / "strips_hd.png")
print("strips_hd.png", done.size)
