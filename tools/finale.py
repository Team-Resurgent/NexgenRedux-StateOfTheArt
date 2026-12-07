"""The long last dance (code on tracks 146 to 153): a black dancer over shifting horizontal bands of colour."""
import struct

import shapes

BASE = 0x4F000
TICKS = 692  # one every other vblank, for the part's 1385
SCRIPT, ENTRIES = 0x51118, 71


def step(a, b, k):
    """`k` + 1 sixteenths of the way from colour `a` to `b`, as the original's table has it."""
    return sum(((16 * ((a >> s) & 15) + (k + 1) * (((b >> s) & 15) - ((a >> s) & 15))) // 16) << s for s in (0, 4, 8))


def colours(code):
    """For each picture, the background colour of each of the 290 lines."""
    corners = [struct.unpack_from(">4H", code, 0x4FFB0 - BASE + 8 * i) for i in range(19)]
    record = bytearray()
    for tick in range(TICKS):
        segment, k = divmod(tick, 15)
        now = [step(a, b, k) for a, b in zip(corners[segment % 18], corners[segment % 18 + 1])]
        left = [step(now[0], now[2], i) for i in range(16)]
        right = [step(now[1], now[3], i) for i in range(16)]
        bands = [step(left[i], right[i], j) for i in (*range(13), 12, 13, 14, 15) for j in range(16)]
        for y in range(290):
            # The first band lasts 47 lines, the others 16; the shades within them repeat every 16.
            band = 0 if y < 47 else 1 + (y - 47) // 16
            record += struct.pack(">H", bands[16 * band + (y + 1) % 16])
    return bytes(record)


def convert(code):
    def animation(address):
        data = code[address - BASE:]
        return data, shapes.sequence(data)

    base = 0x52182
    data, frames = animation(base)
    at, entry, number = 0, 0, 0
    drawn = [[]]
    for tick in range(1, TICKS):
        number += 1
        if number % 11 == 0:
            base, start = struct.unpack_from(">2I", code, SCRIPT - BASE + 8 * entry)
            entry = (entry + 1) % ENTRIES
            data, frames = animation(base)
            at = start
        # Two animations are always mirrored, and so is everything from the 38th place in the script on.
        mirrored = entry >= 38 or base in (0x5586E, 0x58B00)
        if at >= len(frames):  # run out: back to the first animation
            base, at = 0x52182, 0
            data, frames = animation(base)
        drawn.append([(1, [((256 - x if mirrored else x) * 351 / 256, y * 289 / 204) for x, y in points])
                      for _, points in shapes.frame(data, frames[at])])
        at += 1
    # A picture is shown on the tick after the one that draws it.
    return [shapes.cornered(picture) for picture in drawn]
