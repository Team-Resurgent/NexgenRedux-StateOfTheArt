"""The layered shapes (code on tracks 134 to 138): the colours and timing from the disk, the pictures from lattice.py."""
import struct

import lattice

BASE = 0x4C000
TICKS = 408  # one every other vblank, for the part's 816


def palettes(code):
    """The three sets of 16 colours the part flashes between."""
    return struct.unpack_from(">48H", code, 0x4D42C - BASE)


def convert():
    """The part's pictures, packed as shapes.pack() does."""
    views = [lattice.view(*camera) for camera in lattice.cameras()]
    flips = {"down": lambda p: (p[0], 720 - p[1]), "across": lambda p: (1280 - p[0], p[1])}
    count = len(views)
    # The disk's order: forwards upside down, back again mirrored (from a little short of the end), then forwards.
    order = [(at, "down") for at in range(count)]
    order += [(at, "across") for at in range(count - 5, 0, -1)]
    order += [(at, "down") for at in range(count)]

    def flipped(at, way):
        # A mirrored polygon is wound the other way: turned back round.
        return [(value, [flips[way](p) for p in poly][::-1]) for value, poly in views[at]]

    drawn = [[], []] + [flipped(*o) for o in order[:TICKS]]
    packed = []
    for tick in range(TICKS):
        quads = lattice.trapezoids(lattice.layered(drawn[max(0, tick)], drawn[max(0, tick - 1)]))
        packed.append(struct.pack(">H", len(quads)) + b"".join(
            struct.pack(">B6H", q[0], *(max(0, round(v * 16)) for v in q[1:])) for q in quads))
    offsets, at = [], 2 + 4 * len(packed)
    for picture in packed:
        offsets.append(at)
        at += len(picture)
    return struct.pack(f">H{len(offsets)}I", len(offsets), *offsets) + b"".join(packed)
