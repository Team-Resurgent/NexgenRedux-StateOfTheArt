"""The echo part: a dancer shown over the last four pictures of themselves, each a bitplane of a 32-colour screen."""
import struct

import shapes

BASE = 0x45000
TICKS = 283  # one every other vblank, for the part's 566


def palette():
    """The 32 colours: the background, then shades chosen by which of the five layers cover a point."""
    white, dark, middle, light = 0xFFF, 0x300, 0x921, 0xFA5

    def mix(a, b, k):
        return sum((((a >> s) & 15) + int((((b >> s) & 15) - ((a >> s) & 15)) * k / 11)) << s for s in (0, 4, 8))

    colours = [white] * 32
    for k, index in enumerate((31, 15, 30, 29, 27, 23, 7, 14, 28, 25), 1):
        colours[index] = mix(dark, middle, k)
    for k, index in enumerate((19, 3, 6, 12, 24, 17, 1, 2, 4, 8, 16), 1):
        colours[index] = mix(middle, light, k)
    for index in (5, 9, 10, 11, 13, 18, 20, 21, 22, 26):
        colours[index] = mix(middle, light, 2)
    return colours


def screen(point, zoomed):
    x, y = point
    if zoomed:
        return min(max(x * 580 / 256 - 30, 0), 351), min(max(y * 450 / 204 - 100, 0), 289)
    return x * 351 / 256, y * 289 / 204


def convert(code):
    """(pictures, one byte a tick saying whether the colours are inverted), from tracks 85 to 87."""
    table = [struct.unpack_from(">II", code, 0x453AE - BASE + 8 * i) for i in range(27)]

    def frames(base, start):
        count = struct.unpack_from(">H", code, base - BASE)[0]
        offsets = struct.unpack_from(f">{count}I", code, base - BASE + 2)
        return [base - BASE + offset for offset in offsets[start:]]

    base, queue, entry = 0x45E66, frames(0x45E66, 0)[:-1], 0
    drawn, count, inverted, pictures, flags = {}, 0, 0, [], bytearray()
    for tick in range(1, TICKS + 1):
        if tick >= 4:
            count += 1
            if count >= 0x34 and count % 11 == 0:
                base, start = table[entry % len(table)]
                queue, entry = frames(base, start), entry + 1

        # What the five bitplanes show: the last picture drawn, then older ones as the trail grows.
        step = (count - 1 + (4 if count <= 50 else 0)) % 22
        ages = [1] * 5
        if step > 4:
            ages = [1, 2, 3, 4, 5]
        elif step:
            ages[5 - step:] = range(2, 2 + step)
        elif count >= 0x37:
            inverted ^= 1
        layers = {}  # picture's age -> the planes that show it
        for plane, age in enumerate(ages):
            layers[age] = layers.get(age, 0) | 1 << plane

        parts, bits = [], []
        for age, planes in layers.items():
            outlines = drawn.get(tick - age)
            if outlines:
                bits.append(planes)
                parts += [(len(bits), points) for points in outlines]
        index = [0] * 32
        for mask in range(1 << len(bits)):
            for i, planes in enumerate(bits):
                if mask >> i & 1:
                    index[mask] |= planes
        pictures.append((parts, index))
        flags.append(inverted)

        if tick >= 4 and queue:
            zoomed = 22 <= count % 88 < 44 and base == 0x47216
            drawn[tick] = [[screen(p, zoomed) for p in points] for _, points in shapes.frame(code, queue.pop(0))]
    return pictures, bytes(flags)
