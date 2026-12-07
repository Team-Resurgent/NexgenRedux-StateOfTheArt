"""Makes brite0_hd.png to brite3_hd.png and brown0_hd.png to brown3_hd.png, the half-brite backgrounds widened to 16:9
at three times their size, from those in art/: python tools/shades_hd.py (needs numpy and Pillow; run after tools/extract.py).

Enlarged as Scale3x does it, which keeps the one-pixel lines and specks sharp and takes the steps out of slants."""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
# 352 columns and 59 each side make 16:9 as the demo stretches them.
SIDE, FADE = 59, 32


def scale3x(picture):
    around = np.pad(picture, 1, mode="edge")
    high, wide = picture.shape
    a, b, c, d, e, f, g, h, i = (around[y:y + high, x:x + wide] for y in range(3) for x in range(3))
    corner = (b != h) & (d != f)
    out = [e.copy() for _ in range(9)]
    for place, take, value in ((0, d == b, d),
                               (1, ((d == b) & (e != c)) | ((b == f) & (e != a)), b),
                               (2, b == f, f),
                               (3, ((d == b) & (e != g)) | ((d == h) & (e != a)), d),
                               (5, ((b == f) & (e != i)) | ((h == f) & (e != c)), f),
                               (6, d == h, d),
                               (7, ((d == h) & (e != i)) | ((h == f) & (e != g)), h),
                               (8, h == f, f)):
        out[place] = np.where(corner & take, value, e)
    rows = [np.stack(out[k:k + 3], axis=2).reshape(high, wide * 3) for k in (0, 3, 6)]
    return np.stack(rows, axis=1).reshape(high * 3, wide * 3)


def widened(picture):
    """With SIDE more columns each side, taken from further in. Over FADE columns the picture gives way to them a pixel
    here and there, so that no join shows."""
    high, wide = picture.shape
    reach = SIDE + FADE
    out = np.zeros((high, wide + 2 * SIDE), picture.dtype)
    out[:, SIDE:SIDE + wide] = picture
    chance = np.random.default_rng(1992).random((high, reach))
    # From all side filling at the screen's edge to all picture FADE columns into it.
    side = chance >= np.clip((np.arange(reach) - SIDE + 0.5) / FADE, 0, 1)
    left, right = picture[:, wide - 40 - reach:wide - 40], picture[:, 40:40 + reach]
    out[:, :reach] = np.where(side, left, out[:, :reach])
    out[:, -reach:] = np.where(side[:, ::-1], right, out[:, -reach:])
    return out


for name in (f"{kind}{number}" for kind in ("brite", "brown") for number in range(4)):
    source = Image.open(ROOT / "art" / f"{name}.png")
    done = Image.fromarray(scale3x(widened(np.array(source))), "P")
    done.putpalette(source.getpalette())
    done.save(ROOT / "media" / "sota" / "main" / "asset" / f"{name}_hd.png", optimize=True)
    print(f"{name}_hd.png", done.size)
