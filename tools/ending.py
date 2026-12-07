"""The ending (code on tracks 88 and 89, animations on 154 to 159): a dancer over the ring pattern that quickens and
strobes, then a closing picture."""
import struct

import shapes

BASE, DATA = 0x40000, 0x43000
VBLANKS = 1716
SCRIPT, ENTRIES = 0x407BE, 94
# From the vblank it quickens on, how many drawings there are to each place in the script.
PACE = ((1500, 2), (1400, 3), (1250, 4), (1100, 5), (950, 6), (800, 7), (720, 8), (0, 11))


def close(point):
    x = int((point[0] - 128) * 350 / 256) + 206
    y = int((point[1] - 102) * 300 / 204) + 145
    return min(max(x, 0), 351), min(max(y, 0), 289)


def fade(a, b, k, of):
    return sum((((a >> s) & 15) + int((((b >> s) & 15) - ((a >> s) & 15)) * k / of)) << s for s in (0, 4, 8))


def convert(code, data):
    """(drawings, one record for every other vblank: drawing showing, whether the screen is on, 8 colours)."""
    def animation(address):
        part = data[address - DATA:]
        return part, shapes.sequence(part)

    stored = [struct.unpack_from(">8H", code, 0x4077E - BASE + 16 * i) for i in range(4)]
    colours, loaded = [0] * 8, 0

    def load():
        nonlocal loaded
        # Stored as the dancer's colours (odd), then the background's (even).
        for i, value in enumerate(stored[loaded % 4]):
            colours[2 * (i % 4) + (1 if i < 4 else 0)] = value
        loaded += 1

    load()
    part, frames = animation(0x43888)
    at, left, entry, number = 0, len(frames), 0, 0
    drawn, record, faded = [[]], bytearray(), None
    for step in range(VBLANKS // 2):
        vblank = 2 * step
        if vblank >= 2 and (vblank < 720 or vblank % 4 == 0):
            number += 1
            pace = next(p for start, p in PACE if vblank >= start)
            if number % pace == 0:
                base, start = struct.unpack_from(">2I", code, SCRIPT - BASE + 8 * entry)
                entry = (entry + 1) % ENTRIES
                part, frames = animation(base)
                at, left = start, len(frames) - start
            elif number % pace == 1:
                if vblank <= 720:
                    load()
                elif vblank < 1701:
                    for i, add in zip((1, 3, 5, 7), (0x102, 0x231, 0x322, 0x413)):
                        colours[i] = (colours[i] + add) & 0x777
            shape = []
            if left > 0 and at < len(frames):
                shape = [(1, [close(p) for p in points]) for _, points in shapes.frame(part, frames[at])]
                at, left = at + 1, left - 1
            drawn.append(shape)
        now = list(colours)
        if vblank >= 720:
            now[2] = now[4] = now[6] = 0xFFF
        if vblank >= 1701:
            faded = faded or now
            now = [fade(c, 0xFFF, vblank - 1701, 15) for c in faded]
        on = vblank < 720 or step % 2 == 1
        record += struct.pack(">HH8H", max(0, len(drawn) - 2), on, *now)
    return drawn, bytes(record)
