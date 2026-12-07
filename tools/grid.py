"""The grid part: a dancer and a late echo over a 15x17 grid of colours that keeps morphing."""
import struct

import shapes

TICKS = 211  # one every other vblank: the animation's 210 pictures, then it moves on
ROWS = list(range(13)) + [12] + list(range(13, 16))  # the 17 rows use 16 steps, one of them twice


def mix(a, b, k):
    """k sixteenths of the way from one Amiga colour to another, as the original's lookup table has it."""
    return sum((((a >> s) & 15) * 16 + (((b >> s) & 15) - ((a >> s) & 15)) * k) // 16 << s for s in (0, 4, 8))


def grid(corners):
    """Colours blended between top left, top right, bottom left and bottom right."""
    left = [mix(corners[0], corners[2], k + 1) for k in range(16)]
    right = [mix(corners[1], corners[3], k + 1) for k in range(16)]
    return [mix(left[row], right[row], k + 1) for row in ROWS for k in range(15)]


def convert(code, data):
    """(pictures, colours): plane 1 is the dancer, plane 2 the echo; for each tick the grid behind and in the echo."""
    tables = [[struct.unpack_from(">4H", code, start + 8 * i) for i in range(19)] for start in (0xA7A, 0xF20)]
    offsets = shapes.sequence(data)
    colours = bytearray()
    for tick in range(TICKS):
        entry, k = divmod(tick, 15)
        for table in tables:
            a, b = table[entry % 18], table[entry % 18 + 1]
            colours += struct.pack(f">{15 * len(ROWS)}H", *grid([mix(a[i], b[i], k + 1) for i in range(4)]))

    def dancer(index):
        if not 0 <= index < len(offsets):
            return []
        return [points for _, points in shapes.placed(data, offsets[index])]

    # Shown: the picture drawn last tick, and the one drawn three ticks before that.
    pictures = [[(1, p) for p in dancer(t - 1)] + [(2, p) for p in dancer(t - 4)] for t in range(TICKS)]
    return pictures, bytes(colours)
