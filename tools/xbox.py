"""Makes the original Xbox's own set of pictures: an _sd one beside each _hd one at half its size, which is plenty for
a 480-line screen and takes a quarter of the memory. python tools/xbox.py (needs Pillow; run after the other tools)."""
from pathlib import Path

from PIL import Image

ASSETS = Path(__file__).resolve().parent.parent / "media" / "sota" / "main" / "asset"
for source in sorted(ASSETS.glob("*_hd.png")):
    picture = Image.open(source)
    if picture.mode == "P":
        picture = picture.convert("RGBA" if "transparency" in picture.info else "RGB")
    picture.resize((picture.width // 2, picture.height // 2), Image.LANCZOS).save(ASSETS / source.name.replace("_hd", "_sd"), optimize=True)
    print(source.name.replace("_hd", "_sd"), picture.width // 2, picture.height // 2)
