"""Makes end_hd.png, the closing picture at three times its size with smooth-edged lettering, from art/end.png:
python tools/end_hd.py (needs Pillow; run after tools/extract.py)."""
from pathlib import Path

from PIL import Image, ImageFilter

ASSETS = Path(__file__).resolve().parent.parent / "media" / "sota" / "main" / "asset"

# The remake's own line, in the lettering of the two lines above it: 8 rows to the line they stand on, 3 below it.
CREDIT, CREDIT_TOP = "HD Remake by EqUiNoX of Team Resurgent", 250
CAPITAL, SMALL = 0, 2        # the row a glyph starts at
GLYPHS = {
    "H": (CAPITAL, "#....#/#....#/#....#/######/#....#/#....#/#....#/#....#"),
    "D": (CAPITAL, "####./#...#/#...#/#...#/#...#/#...#/#...#/####."),
    "R": (CAPITAL, "####./#...#/#...#/#...#/####./#.#../#..#./#...#"),
    "E": (CAPITAL, "#####/#..../#..../####./#..../#..../#..../#####"),
    "U": (CAPITAL, "#...#/#...#/#...#/#...#/#...#/#...#/#...#/.###."),
    "N": (CAPITAL, "#....#/##...#/##...#/#.#..#/#..#.#/#...##/#...##/#....#"),
    "X": (CAPITAL, "#...#/#...#/.#.#./..#../..#../.#.#./#...#/#...#"),
    "T": (CAPITAL, "#####/..#../..#../..#../..#../..#../..#../..#.."),
    "a": (SMALL, ".####/....#/.####/#...#/#...#/.####"),
    "b": (CAPITAL, "#..../#..../####./#...#/#...#/#...#/#...#/####."),
    "e": (SMALL, ".###./#...#/#####/#..../#...#/.###."),
    "f": (CAPITAL, "..##/.#../####/.#../.#../.#../.#../.#.."),
    "g": (SMALL, ".####/#...#/#...#/#...#/#...#/.####/....#/#..##/.###."),
    "i": (CAPITAL, "#/./#/#/#/#/#/#"),
    "k": (CAPITAL, "#.../#.../#..#/#.#./##../###./#.#./#..#"),
    "m": (SMALL, "#.##.##./##..#..#/#...#..#/#...#..#/#...#..#/#...#..#"),
    "n": (SMALL, "#.##./##..#/#...#/#...#/#...#/#...#"),
    "o": (SMALL, ".###./#...#/#...#/#...#/#...#/.###."),
    "q": (SMALL, ".####/#...#/#...#/#...#/#...#/.####/....#/....#/....#"),
    "r": (SMALL, "#.##/##../#.../#.../#.../#..."),
    "s": (SMALL, ".###./#...#/###../...##/#...#/.###."),
    "t": (CAPITAL, ".#../.#../####/.#../.#../.#../.#../..##"),
    "u": (SMALL, "#...#/#...#/#...#/#...#/#...#/.####"),
    "y": (SMALL, "#...#/#...#/#...#/#...#/#...#/.####/....#/#..##/.###."),
}


def write(picture, text, top):
    """In black, centred, with a pixel between letters and four for a space."""
    widths = [4 if c == " " else len(GLYPHS[c][1].split("/")[0]) + 1 for c in text]
    x = (picture.width - sum(widths) + 1) // 2
    for letter, width in zip(text, widths):
        if letter != " ":
            first, rows = GLYPHS[letter]
            for y, row in enumerate(rows.split("/")):
                for i, mark in enumerate(row):
                    if mark == "#":
                        picture.putpixel((x + i, top + first + y), (0, 0, 0))
        x += width


source = Image.open(ASSETS.parents[3] / "art" / "end.png").convert("RGB")
wide, high = source.size
# A stray line in the bottom right corner is left out.
source.paste((255, 255, 255), (wide - 20, high - 2, wide, high))
write(source, CREDIT, CREDIT_TOP)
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
