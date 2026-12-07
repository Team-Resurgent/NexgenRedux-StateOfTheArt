"""Takes out of the shape files the slivers that the demo would otherwise have to find on every picture it draws: a
shape cut off by a side of the 4:3 picture can leave one a few pixels wide along that side, which shows as a line on a
wide screen. python tools/prune.py (tools/extract.py runs it; running it again changes nothing)."""
import struct
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "media" / "sota" / "main" / "asset"
NAMES = "intro dance echo grid brite brown fire mirror last finale ending blue".split()


def hair(quads, at):
    """Whether this piece is such a sliver. A narrow one with a wider one beside it is part of that one, and stays."""
    _, top, bottom, a, b, c, d = quads[at]
    left = b <= 56 and d <= 56                  # within 3.5 pixels of the left
    right = a >= 345 * 16 and c >= 345 * 16     # or of the right
    if not left and not right:
        return False
    for other, (_, other_top, other_bottom, other_a, other_b, _, _) in enumerate(quads):
        # Beside it for at least half its height: a wide shape meeting one end of a long sliver does not count.
        shared = min(bottom, other_bottom) - max(top, other_top)
        if other == at or shared * 2 < bottom - top:
            continue
        if left and other_a <= b + 8 and other_b > 56:
            return False
        if right and other_b + 8 >= a and other_a < 345 * 16:
            return False
    return True


def prune(name):
    path = ASSETS / f"{name}.bin"
    data = path.read_bytes()
    count = struct.unpack_from(">H", data)[0]
    offsets, pictures, gone = [], bytearray(), 0
    for offset in struct.unpack_from(f">{count}I", data, 2):
        number = struct.unpack_from(">H", data, offset)[0]
        quads = [struct.unpack_from(">B6H", data, offset + 2 + 13 * i) for i in range(number)]
        kept = [q for i, q in enumerate(quads) if not hair(quads, i)]
        gone += len(quads) - len(kept)
        offsets.append(2 + 4 * count + len(pictures))
        pictures += struct.pack(">H", len(kept)) + b"".join(struct.pack(">B6H", *q) for q in kept)
    path.write_bytes(struct.pack(f">H{count}I", count, *offsets) + pictures)
    print(f"{name}.bin: {gone} slivers taken out")


for name in NAMES:
    prune(name)
