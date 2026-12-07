"""Makes brite0_hd.png to brite3_hd.png and brown0_hd.png to brown3_hd.png, the half-brite backgrounds at three times
their size, from those in art/: python tools/shades_hd.py (needs numpy and Pillow; run after tools/extract.py).

Enlarged as Scale3x does it, which keeps the one-pixel lines and specks sharp and takes the steps out of slants."""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent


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


for name in (f"{kind}{number}" for kind in ("brite", "brown") for number in range(4)):
    source = Image.open(ROOT / "art" / f"{name}.png")
    done = Image.fromarray(scale3x(np.array(source)), "P")
    done.putpalette(source.getpalette())
    done.save(ROOT / "media" / "sota" / "main" / "asset" / f"{name}_hd.png", optimize=True)
    print(f"{name}_hd.png", done.size)
