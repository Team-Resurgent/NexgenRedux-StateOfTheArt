"""The layered shapes (code on tracks 134 to 138): two layers a picture, and the picture before it under them."""
import struct

import shapes

BASE = 0x4C000
TICKS = 408  # one every other vblank, for the part's 816


def palettes(code):
    """The three sets of 16 colours the part flashes between."""
    return struct.unpack_from(">48H", code, 0x4D42C - BASE)


def convert(code):
    data = code[0x4D49C - BASE:]
    frames = shapes.sequence(data)
    count = len(frames)

    def upside_down(point):
        return (point[0] * 351 / 256, max(0, (204 - point[1]) * 289 / 204))

    def left_to_right(point):
        return ((256 - point[0]) * 351 / 256, point[1] * 289 / 204)

    # Forwards upside down, back again mirrored (from a little short of the end), then forwards upside down once more.
    order = [(at, upside_down) for at in range(count)]
    order += [(at, left_to_right) for at in range(count - 5, 0, -1)]
    order += [(at, upside_down) for at in range(count)]

    drawn = [[], []]
    for at, place in order[:TICKS]:
        drawn.append([(value, [place(p) for p in points]) for value, points in shapes.frame(data, frames[at])])

    pictures = []
    for tick in range(TICKS):
        parts = []
        # A shape's value says which of its picture's two bitplanes it is drawn into.
        for age in (0, 1):
            for value, points in drawn[max(0, tick - age)]:
                parts += [(2 * age + bit + 1, points) for bit in (0, 1) if value & (1 << bit)]
        pictures.append(parts)
    return pictures
