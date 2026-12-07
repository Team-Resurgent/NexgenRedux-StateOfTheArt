"""Makes grid.pieces from grid.bin: the colour grid's dancer and echo already placed on the screen, and the echo cut where
the grid's cells change, as the plain look draws them, so that the Xbox doesn't have to work it out as it plays.
python tools/cells.py (tools/extract.py runs it, after tools/prune.py).

The same layout as grid.bin, which Packed::readTrapezoids reads: a byte, then top, bottom, top left, top right, bottom
left, bottom right. Down is in 1/64 of a design unit; across in 1/16, from 64 units left of the screen. The byte is the
cell whose colour the piece takes, or 255 for black."""
import struct
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "media" / "sota" / "main" / "asset"
WIDE, HIGH = 960 / 15, 720 / 17
BLACK = 255


def widened(x):
    """As Pictures::wide in main.as."""
    u = (x - 640) / 474
    return 640 + 640 * u * (0.74 + 0.26 * u * u)


def within(x, low, high):
    return max(low, min(high, x))


def pieces(data, offset):
    sx, sy = 960 / 352 / 16, 720 / 290 / 16
    for i in range(struct.unpack_from(">H", data, offset)[0]):
        mask, *raw = struct.unpack_from(">B6H", data, offset + 2 + 13 * i)
        top, bottom = raw[0] * sy - 0.5, raw[1] * sy + 0.5
        a, b = widened(160 + raw[2] * sx) - 0.5, widened(160 + raw[3] * sx) + 0.5
        c, d = widened(160 + raw[4] * sx) - 0.5, widened(160 + raw[5] * sx) + 0.5
        # The dancer, with or without the echo under it, is black.
        if mask != 2:
            yield BLACK, top, bottom, a, b, c, d
            continue
        y = top
        while y < bottom:
            row = int(y / HIGH)
            following = (row + 1) * HIGH
            if following > bottom or following <= y:
                following = bottom
            s, t = (y - top) / (bottom - top), (following - top) / (bottom - top)
            l0, r0 = a + (c - a) * s, b + (d - b) * s
            l1, r1 = a + (c - a) * t, b + (d - b) * t
            for column in range(int((min(l0, l1) - 160) / WIDE + 3) - 3, int((max(r0, r1) - 160) / WIDE) + 1):
                if column < -3 or column > 17 or row < 0 or row > 16:
                    continue
                cell = -1 - column if column < 0 else 29 - column if column > 14 else column
                x0 = 160 + column * WIDE
                x1 = x0 + WIDE
                yield (row * 15 + cell, y, following, within(l0, x0, x1), within(r0, x0, x1), within(l1, x0, x1),
                       within(r1, x0, x1))
            y = following


def main():
    data = (ASSETS / "grid.bin").read_bytes()
    count = struct.unpack_from(">H", data)[0]
    offsets, out = [], bytearray()
    for offset in struct.unpack_from(f">{count}I", data, 2):
        made = [struct.pack(">B6H", tag, *(min(max(round(y * 64), 0), 65535) for y in (top, bottom)),
                            *(min(max(round((x + 64) * 16), 0), 65535) for x in across))
                for tag, top, bottom, *across in pieces(data, offset)]
        offsets.append(2 + 4 * count + len(out))
        out += struct.pack(">H", len(made)) + b"".join(made)
    (ASSETS / "grid.pieces").write_bytes(struct.pack(f">H{count}I", count, *offsets) + out)
    print("grid.pieces", len(out), "bytes")


main()
