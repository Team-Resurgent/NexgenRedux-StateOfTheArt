"""Makes pattern_hd.png, the ring pattern with smooth circles, as finely as a picture 2048 a side holds, from art/pattern.png:
python tools/pattern_hd.py (needs numpy and Pillow; run after tools/extract.py)."""
from pathlib import Path

import numpy as np
from PIL import Image

ASSETS = Path(__file__).resolve().parent.parent / "media" / "sota" / "main" / "asset"
# The pattern fills 768 of the picture's 1024 columns; its rings are circles about this point.
USED, CENTRE_X, CENTRE_Y, STEP = 768, 383.5, 255.5, 0.25

bits = np.array(Image.open(ASSETS.parents[3] / "art" / "pattern.png"))[:, :USED].astype(float)

# How often a pixel is set at each distance from the centre: where that passes a half, a ring begins or ends.
y, x = np.mgrid[0:512, 0:USED]
at = (np.hypot(x - CENTRE_X, y - CENTRE_Y) / STEP).astype(int).ravel()
count = np.bincount(at)
known = np.nonzero(count)[0]
profile = np.bincount(at, bits.ravel())[known] / count[known]

# 2048 a side for the 768 by 512 used: each pixel drawn as 4 by 4 and averaged for the smooth edges, a band at a time.
SIZE, FINE = 2048, 4
fx = (np.arange(SIZE * FINE, dtype=np.float32) + 0.5) * USED / (SIZE * FINE) - 0.5 - CENTRE_X
done = np.zeros((SIZE, SIZE), np.uint8)
for top in range(0, SIZE, 128):
    fy = (np.arange(top * FINE, (top + 128) * FINE, dtype=np.float32) + 0.5) * 512 / (SIZE * FINE) - 0.5 - CENTRE_Y
    rings = np.interp(np.hypot(fx[None, :], fy[:, None]), (known + 0.5) * STEP, profile) > 0.5
    done[top:top + 128] = np.round(rings.reshape(128, FINE, SIZE, FINE).mean((1, 3)) * 255)

Image.fromarray(done).convert("RGB").save(ASSETS / "pattern_hd.png", optimize=True)
print("pattern_hd.png", done.shape[::-1])
