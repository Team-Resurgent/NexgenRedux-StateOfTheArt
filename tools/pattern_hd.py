"""Makes pattern_hd.png, the ring pattern at twice its size with smooth circles, from art/pattern.png:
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

# Drawn four times as fine as the result's pixels are, then averaged down for the smooth edges.
fine = 8
y, x = np.mgrid[0:512 * fine, 0:USED * fine].astype(np.float32)
distance = np.hypot((x + 0.5) / fine - 0.5 - CENTRE_X, (y + 0.5) / fine - 0.5 - CENTRE_Y)
rings = np.interp(distance, (known + 0.5) * STEP, profile) > 0.5
cover = rings.reshape(1024, fine // 2, USED * 2, fine // 2).mean((1, 3))

done = np.zeros((1024, 2048), np.uint8)
done[:, :USED * 2] = np.round(cover * 255)
Image.fromarray(done).convert("RGB").save(ASSETS / "pattern_hd.png", optimize=True)
print("pattern_hd.png", done.shape[::-1])
