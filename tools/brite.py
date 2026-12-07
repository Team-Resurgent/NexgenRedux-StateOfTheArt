"""The half-brite part: five echoes of a dancer, over a flickering pattern that halves the brightness."""
import struct

import shapes

BASE = 0x40000
TICKS = 175  # one every other vblank, for the part's 350


def palette(code):
    """32 colours chosen by which of the five layers cover a point, mixed in elevenths from three stored ones."""
    back, dark, middle, light = struct.unpack_from(">4H", code, 0x40AE8 - BASE)
    order = struct.unpack_from(">31H", code, 0x40426 - BASE)

    def mix(a, b, k):
        return sum((((a >> s) & 15) + int((((b >> s) & 15) - ((a >> s) & 15)) * k / 11)) << s for s in (0, 4, 8))

    colours = [back] * 32
    for k, index in enumerate(order[:10]):
        colours[index] = mix(dark, middle, k)
    for k, index in enumerate(order[10:21]):
        colours[index] = mix(middle, light, k)
    for index in order[21:]:
        colours[index] = mix(middle, light, 2)
    return colours


def convert(code):
    """(pictures, colour index for each picture's masks)."""
    base = 0x40C1C - BASE
    count = struct.unpack_from(">H", code, base)[0]
    offsets = [base + o for o in struct.unpack_from(f">{count}I", code, base + 2)]
    # The first time through starts at the eighth picture; after that it loops from the first.
    order = offsets[7:count - 1]
    while len(order) < TICKS + 6:
        order += offsets[:count - 1]
    drawn = [[points for _, points in shapes.placed(code, at)] for at in order[:TICKS + 6]]

    pictures = []
    for tick in range(TICKS):
        parts, bits = [], []
        for plane, age in enumerate((5, 1, 2, 3, 4)):  # which of the last six drawn each bitplane shows
            bits.append(1 << plane)
            parts += [(plane + 1, points) for points in drawn[tick + age]]
        pictures.append(parts)
    return pictures


# The demo comes back to the effect later (code on tracks 114 to 117), with other animations that a script jumps
# between, and echoes that start together again each time the animation changes.
LATER = 0x50000
LATER_TICKS = 357  # for the part's 715 vblanks


def later_palette(code):
    back, dark, middle, light = struct.unpack_from(">4H", code, 0x50C90 - LATER)
    order = struct.unpack_from(">31H", code, 0x50582 - LATER)

    def mix(a, b, k):
        return sum((((a >> s) & 15) + int((((b >> s) & 15) - ((a >> s) & 15)) * k / 11)) << s for s in (0, 4, 8))

    colours = [back] * 32
    for k, index in enumerate(order[:10], 1):
        colours[index] = mix(dark, middle, k)
    for k, index in enumerate(order[10:21], 1):
        colours[index] = mix(middle, light, k)
    for index in order[21:]:
        colours[index] = mix(middle, light, 2)
    return colours


def later_convert(code):
    drawn, shown_for = [[]], [0]  # drawing 0 is the cleared screen
    base, together = 0x515B8, 0
    for number in range(1, LATER_TICKS - 5):
        at, was = number - 1, base
        if number >= 11:
            base, start = struct.unpack_from(">2I", code, 0x50376 - LATER + 8 * ((number // 11 - 1) % 32))
            at = start + number % 11
        data = code[base - LATER:]
        frames = shapes.sequence(data)
        drawn.append([points for _, points in shapes.placed(data, frames[at])] if at < len(frames) else [])
        together = 0 if base != was else together + 1
        shown_for.append(together)

    pictures = []
    for tick in range(LATER_TICKS):
        newest = max(0, tick + 1 - 6)  # the sixth call is the first to draw, and shows only on the seventh
        spread = min(4, shown_for[newest])
        parts = []
        for plane in range(1, 6):
            age = max(0, plane - (5 - spread))
            parts += [(plane, points) for points in drawn[max(0, newest - age)]]
        pictures.append(parts)
    return pictures


# And a third time (code on tracks 127 to 133): a longer script, a closer view that comes and goes, and colours that
# turn to their opposites every 22 pictures, when the echoes also start together again.
LAST = 0x40000
LAST_TICKS = 809  # for the part's 1618 vblanks


def last_palette(code):
    back, dark, middle, light = struct.unpack_from(">4H", code, 0x40F9A - LAST)
    order = struct.unpack_from(">31H", code, 0x40796 - LAST)

    def mix(a, b, k):
        return sum((((a >> s) & 15) + int((((b >> s) & 15) - ((a >> s) & 15)) * k / 11)) << s for s in (0, 4, 8))

    colours = [back] * 32
    for k, index in enumerate(order[:10], 1):
        colours[index] = mix(dark, middle, k)
    for k, index in enumerate(order[10:21], 1):
        colours[index] = mix(middle, light, k)
    for index in order[21:]:
        colours[index] = mix(middle, light, 2)
    return colours


def close(point):
    return (min(max(int(point[0] * 680 / 256) - 130, 0), 351), min(max(int(point[1] * 550 / 204) - 135, 0), 289))


def last_convert(code):
    """(pictures, one byte for each: bit 0 colours inverted, bit 1 the second background colour, bit 2 either set)."""
    def animation(address):
        data = code[address - LAST:]
        return data, shapes.sequence(data)

    data, frames = animation(0x410CE)
    at, left = 0, len(frames) - 1
    entry, number, zoomed = 0x40452, 0, False
    # Four places in the script cut a stretch short once, by setting the count back.
    short, used = {0x4049A: 3, 0x404DA: 3, 0x405B2: 2, 0x40612: 3}, set()
    drawn, pictures, flags, flag = [[]], [], bytearray(), 0
    for tick in range(LAST_TICKS):
        parts = []
        if tick >= 3:
            number += 1
            if number % 11 == 0:
                if entry == 0x4055A:
                    number -= 3
                base, start = struct.unpack_from(">2I", code, entry - LAST)
                entry = 0x40452 if entry + 8 == 0x4068A else entry + 8
                data, frames = animation(base)
                at, left = start, len(frames) - start
            elif entry in short and entry not in used and number % 11 == 10:
                number -= short[entry]
                used.add(entry)
            spread = (number - 1) % 22
            if spread == 0:
                flag = (flag ^ 1) & 1 | 4 | (0 if flag & 1 else 2)
            newest = len(drawn) - 1
            for plane in range(1, 6):
                age = max(0, plane - (5 - min(4, spread)))
                parts += [(plane, points) for points in drawn[max(0, newest - age)]]
            shape = []
            if left > 0:
                left -= 1
                if number % 44 == 0:
                    zoomed = False
                elif number % 44 == 22:
                    zoomed = True
                if at < len(frames):
                    shape = [[close(p) if zoomed else shapes.on_screen(p, False) for p in points]
                             for _, points in shapes.frame(data, frames[at])]
                at += 1
            drawn.append(shape)
        pictures.append(parts)
        flags.append(flag)
    return pictures, bytes(flags)


# A fourth time (code on tracks 139 to 145), in two sets of colours that swap during one stretch of its script.
FOURTH = 0x40000
FOURTH_TICKS = 509  # then the screen pales to white


def fourth_palettes(code):
    """32 colours, then the 32 of the other set."""
    order = struct.unpack_from(">31H", code, 0x406C2 - FOURTH)

    def mix(a, b, k):
        return sum((((a >> s) & 15) + int((((b >> s) & 15) - ((a >> s) & 15)) * k / 11)) << s for s in (0, 4, 8))

    both = []
    for where in (0x40FB8, 0x40FC0):
        back, dark, middle, light = struct.unpack_from(">4H", code, where - FOURTH)
        colours = [back] * 32
        for k, index in enumerate(order[:10]):
            colours[index] = mix(dark, middle, k)
        for k, index in enumerate(order[10:21]):
            colours[index] = mix(middle, light, k)
        for index in order[21:]:
            colours[index] = mix(middle, light, 2)
        both += colours
    return both


def fourth_convert(code):
    """(pictures, one byte for each: whether the other colours are showing)."""
    data = code[0x41174 - FOURTH:]
    frames, at = shapes.sequence(data), 2
    number, entry, other = 44, 0, 0  # the count of pictures starts part of the way up
    drawn, pictures, flags = [[]], [], bytearray()
    for tick in range(FOURTH_TICKS):
        parts = []
        if tick >= 2:
            number += 1
            if number % 11 == 0:
                base, start = struct.unpack_from(">2I", code, 0x403A2 - FOURTH + 8 * entry)
                entry = (entry + 1) % 51
                data = code[base - FOURTH:]
                frames, at = shapes.sequence(data), start
            step = (number - 1) % 11
            # From the 25th to the 34th place in the script the echoes gather again each time; elsewhere they trail.
            gathering = number < 50 or 25 <= entry <= 34
            spread = min(4, step) if gathering else 4
            if step == 0 and entry >= 25 and gathering:
                other ^= 1
            newest = len(drawn) - 1
            for plane in range(1, 6):
                age = max(0, plane - (5 - spread))
                parts += [(plane, points) for points in drawn[max(0, newest - age)]]
            drawn.append([points for _, points in shapes.placed(data, frames[at])] if at < len(frames) else [])
            at += 1
        pictures.append(parts)
        flags.append(other)
    return pictures, bytes(flags)
