"""Makes everything the player reads out of the disk image: python tools/extract.py"""
import math
import subprocess
import tempfile
import struct
import wave
import zlib
from pathlib import Path

import brite
import echo
import ending
import finale
import grid
import mirror
import outlines
import shapes

ROOT = Path(__file__).resolve().parent.parent
TRACK = 11 * 512

disk = (ROOT / "disk" / "Stateart.adf").read_bytes()
out = ROOT / "media" / "sota" / "main" / "asset"


def tracks(first, count):
    return disk[first * TRACK:(first + count) * TRACK]


def save(name, data):
    (out / name).write_bytes(data)
    print(name, len(data))


def png(name, width, height, rows, palette):
    """An 8-bit palette PNG. `rows` is a byte a pixel, `palette` is (r, g, b) triples as bytes."""
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    lines = b"".join(bytes(1) + bytes(rows[y * width:(y + 1) * width]) for y in range(height))
    signature = bytes([137, 80, 78, 71, 13, 10, 26, 10])
    save(name, signature + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 3, 0, 0, 0))
         + chunk(b"PLTE", palette) + chunk(b"IDAT", zlib.compress(lines)) + chunk(b"IEND", b""))


def rgb(colours):
    """Amiga 0x0RGB colours as PNG palette bytes."""
    return bytes(((c >> s) & 15) * 17 for c in colours for s in (8, 4, 0))


def pixels(planes, count, width, height):
    """Bitplanes, one after another, as a byte a pixel."""
    stride, size = width // 8, len(planes) // count
    return bytearray(sum(((planes[p * size + y * stride + x // 8] >> (7 - x % 8)) & 1) << p for p in range(count))
                     for y in range(height) for x in range(width))


def unpack(data):
    """The demo's picture packer: a PowerPacker relative, read and written backwards."""
    unpacked, packed = struct.unpack(">II", data[4:12])
    words = list(struct.unpack(f">{packed // 4}I", data[12:12 + packed]))
    result = bytearray(unpacked)
    at, buffer = unpacked, words.pop()

    def bit():
        nonlocal buffer
        low, buffer = buffer & 1, buffer >> 1
        if buffer == 0:  # that was the end marker, not a bit
            word = words.pop()
            low, buffer = word & 1, (word >> 1) | 0x80000000
        return low

    def bits(count):
        value = 0
        for _ in range(count):
            value = value * 2 + bit()
        return value

    def run(width):
        total = 0
        while True:
            part = bits(width)
            total += part
            if part != (1 << width) - 1:
                return total

    while at > 0:
        if bit():  # literal bytes, each stored low bit first
            for _ in range(run(3)):
                byte = 0
                for i in range(8):
                    byte |= bit() << i
                at -= 1
                result[at] = byte
        else:  # a copy of what is already written
            kind = bits(2)
            length, width = kind + 2, data[kind] + 1
            if kind == 3:
                if bit():
                    length += run(3)
                else:
                    length += 14 + run(7)
                width = data[3] + 1
            offset = bits(width)
            for _ in range(length):
                byte = result[at + offset]
                at -= 1
                result[at] = byte
    return bytes(result)


# The intro: its soundtrack and every picture of the hand and the first dancers.
save("music.mod", tracks(5, 7))
save("intro.bin", shapes.intro(disk[0x3FEBC - 0x3EC00:2 * TRACK], tracks(2, 3), tracks(12, 6)))

# The credits card. The four word cards before it are redrawn for a wide screen by cards_hd.ps1.
code = tracks(21, 1)
png(ROOT / "art" / "card5.png", 352, 290, pixels(unpack(code[0x996:]), 1, 352, 290), rgb([0x000, 0xDEF]))

# The cards' drum hit: signed 8-bit at the Amiga period 523, cut off where the original stops it.
rate = 3546895 // 523
sample = tracks(22, 2)[:rate * 52 // 100]
with wave.open(str(out / "hit.wav"), "wb") as wav:
    wav.setnchannels(1)
    wav.setsampwidth(1)
    wav.setframerate(rate)
    wav.writeframes(bytes(b ^ 0x80 for b in sample))
print("hit.wav", len(sample))

# The striped part: dancers as windows onto a scrolling pattern.
part = tracks(72, 7)
frames = [shapes.placed(part[start:], at) for start in (0x4080, 0x4230) for at in shapes.sequence(part[start:])]
frames = [[(1, points) for _, points in picture] for picture in frames]
save("dance.bin", shapes.pack(frames))
save("dance.curves", outlines.pack(frames))
save("paths.bin", part[0x80E0:0x8882])

# Its pattern: 640x512, one bitplane, white where set, in a 1024 wide picture.
pattern = unpack(part)
# Widescreen needs more of it at the sides than the disk has. It is rings about (320, 256), so each distance from
# there takes whichever value most of the disk's pixels at that distance have.
bits = [[(pattern[y * 80 + x // 8] >> (7 - x % 8)) & 1 for x in range(640)] for y in range(512)]
rings = {}
for y in range(512):
    for x in range(640):
        distance = int(2 * math.hypot(x - 319.5, y - 255.5))
        rings[distance] = rings.get(distance, 0) + (1 if bits[y][x] else -1)

# Further out than 365 the disk's rings break up and then stop, short of a wide screen's corners, so from there they
# carry on with the spacing and phase they have just inside it.
edge = [(math.hypot(x - 319.5, y - 255.5), bits[y][x]) for y in range(0, 512, 2) for x in range(0, 640, 2)]
edge = [(d, bit) for d, bit in edge if 300 <= d < 365]
_, period, phase = max((sum(((d / period + phase / 40) % 1 < 0.6) == bit for d, bit in edge), period, phase)
                       for period in [9.8 + i / 100 for i in range(41)] for phase in range(40))


def ring(x, y):
    d = math.hypot(x - 319.5, y - 255.5)
    if d >= 365:
        return int((d / period + phase / 40) % 1 < 0.6)
    # The disk's outermost columns have flaws.
    return bits[y][x] if 0 < x < 639 else int(rings.get(int(2 * d), 0) > 0)


wide = bytearray(1024 * 512)
for y in range(512):
    for u in range(768):
        wide[y * 1024 + u] = ring(u - 64, y)
# Kept out of the assets: the demo shows pattern_hd.png, which tools/pattern_hd.py makes from this.
png(ROOT / "art" / "pattern.png", 1024, 512, wide, bytes([0, 0, 0, 255, 255, 255]))

# The main soundtrack sits behind its replay code; its last samples load later, from track 60.
module = disk[24 * TRACK + 0x1226:66 * TRACK]
size = 1084 + (max(module[952:1080]) + 1) * 1024 + 2 * sum(struct.unpack_from(">H", module, 42 + 30 * i)[0]
                                                           for i in range(31))
# Rendered ahead of time: the engine's own player skips two seconds of this tune partway through, and runs ahead of
# the pictures from there. Needs ffmpeg built with libopenmpt.
with tempfile.TemporaryDirectory() as folder:
    tune = Path(folder) / "main.mod"
    tune.write_bytes(module[:size])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tune), "-c:a", "libvorbis", "-q:a", "6",
                    str(out / "main.ogg")], check=True)
print("main.ogg", (out / "main.ogg").stat().st_size)

# The strips: 21 pictures of 224x46 in 3 planes, shown three at a time, swapping every 5th vblank between two palettes.
code, data = tracks(79, 1), tracks(80, 5)
sources = [0x40000, 0x402AC, 0x4066C, 0x40C64, 0x41004, 0x414BC, 0x41918, 0x41F28, 0x423AC, 0x42810, 0x42D34,
           0x431BC, 0x43658, 0x43A38, 0x43E80, 0x444C8, 0x44894, 0x44C7C, 0x44F5C, 0x45634, 0x45B5C]
palettes = [struct.unpack_from(">8H", code, at - 0x40000) for at in (0x40FE4, 0x41004)]
rows = bytearray()
for at in sources:
    picture = pixels(unpack(data[at - 0x40000:]), 3, 224, 46)
    for y in range(46):
        line = picture[y * 224:(y + 1) * 224]
        rows += line + bytes(8 + p for p in line)  # the left half in one palette, the right in the other
png(ROOT / "art" / "strips.png", 448, 46 * 21, rows, rgb(palettes[0]) + rgb(palettes[1]))

# Which three pictures and which palette on each of the part's 150 vblanks, stepped as the original does.
table = [(v - 0x68000) // 0xF18 for v in struct.unpack_from(">30I", code, 0x40B5A - 0x40000)]
row, beat, palette, wait, record = [0, 1, 2], 0, 0, 0, bytearray()


def step():
    global beat, palette
    beat += 1
    palette, beat = (1, 0) if beat == 2 else (0, beat)
    row[0] += 3
    if row[0] >= 30:
        row[0] -= 30
        row[1] += 3
        row[2] += 6
    for i in (1, 2):
        row[i] = (row[i] + 3) % 30


for vblank in range(1, 151):
    if vblank <= 5:
        step()
    wait += 1
    if wait == 5:
        wait = 0
        step()
    record += bytes([table[row[0]], table[row[1]], table[row[2]], palette])
save("strips.bin", record)

# The strips come back later (track 109) with the same pictures and palettes in another order: four steps before it
# is first seen, then one every 5th vblank for its 143.
later = [(v - 0x68000) // 0xF18 for v in struct.unpack_from(">27I", tracks(109, 1), 0xB88)]
row, beat, palette, record = [0, 1, 2], 0, 0, bytearray()


def later_step():
    global beat, palette
    beat += 1
    palette, beat = (1, 0) if beat == 2 else (0, beat)
    row[0] += 3
    if row[0] >= 27:
        row[0] -= 27
        row[1] += 3
        row[2] += 6
    for i in (1, 2):
        row[i] = (row[i] + 3) % 27


for _ in range(4):
    later_step()
for vblank in range(1, 144):
    if vblank % 5 == 0:
        later_step()
    record += bytes([later[row[0]], later[row[1]], later[row[2]], palette])
save("strips2.bin", record)

# The echo part.
frames, flags = echo.convert(tracks(85, 3))
save("echo.bin", shapes.pack([parts for parts, _ in frames], lambda n, mask: frames[n][1][mask]))
save("echo.flags", flags)
save("echo.pal", struct.pack(">32H", *echo.palette()))

# The grid part.
pictures, colours = grid.convert(tracks(101, 2), tracks(103, 5))
save("grid.bin", shapes.pack(pictures))
save("grid.colours", colours)

def shade(name, plane):
    """A half-brite background, 352x290 in one plane. Its bottom 7 or 8 rows are blank on the disk, which shows as a
    bright strip, so they are filled with a copy of rows a little higher up, slid half way across to hide it."""
    rows = [plane[y * 44:(y + 1) * 44] for y in range(290)]
    while not any(rows[-1]):
        rows.pop()
    rows += [row[22:] + row[:22] for row in rows[-24:][:290 - len(rows)]]
    # Into art/: tools/shades_hd.py makes the ones the demo shows from these.
    png(ROOT / "art" / name, 352, 290, pixels(b"".join(rows), 1, 352, 290), bytes([255, 255, 255, 128, 128, 128]))


# The half-brite part, and its four background patterns (loaded earlier by the demo, from tracks 91 to 100).
code = tracks(108, 1)
save("brite.bin", shapes.pack(brite.convert(code)))
save("brite.pal", struct.pack(">32H", *brite.palette(code)))
raw = tracks(91, 10)
for number in range(4):
    shade(f"brite{number}.png", raw[number * 0x31D8:(number + 1) * 0x31D8])

# The blue part: a dancer over two moving copies of the striped part's pattern. Every 11th picture its script jumps
# to another place in one of three animations.
code, data = tracks(110, 1), tracks(111, 3)
pictures = []
for number in range(1, 377):
    base, at = 0, number - 1
    if number >= 11:
        base, start = struct.unpack_from(">2I", code, 0x620 + 8 * (number // 11 - 1))
        base, at = base - 0x34080, start + number % 11
    frames = shapes.sequence(data[base:])
    shape = shapes.placed(data[base:], frames[at]) if at < len(frames) else []
    pictures.append([(1, points) for _, points in shape])
save("blue.bin", shapes.pack(pictures))
save("blue.curves", outlines.pack(pictures))
save("blue.paths", data[0x2CA0:0x3442])

# The half-brite effect again, over other patterns. The demo loads 352 bytes less than four whole patterns.
code = tracks(114, 4)
save("brown.bin", shapes.pack(brite.later_convert(code)))
save("brown.pal", struct.pack(">32H", *brite.later_palette(code)))
raw = tracks(118, 9) + bytes(4 * 0x31D8 - 9 * TRACK)
for number in range(4):
    shade(f"brown{number}.png", raw[number * 0x31D8:(number + 1) * 0x31D8])

# The half-brite effect a third time, over the same patterns.
code = tracks(127, 7)
pictures, flags = brite.last_convert(code)
save("fire.bin", shapes.pack(pictures))
save("fire.flags", flags)
save("fire.pal", struct.pack(">32H", *brite.last_palette(code)))

# The layered shapes.
code = tracks(134, 5)
save("mirror.bin", shapes.pack(mirror.convert(code)))
save("mirror.pal", struct.pack(">48H", *mirror.palettes(code)))

# The half-brite effect a fourth time.
code = tracks(139, 7)
pictures, flags = brite.fourth_convert(code)
save("last.bin", shapes.pack(pictures))
save("last.flags", flags)
save("last.pal", struct.pack(">64H", *brite.fourth_palettes(code)))

# The long last dance.
code = tracks(146, 8)
pictures = finale.convert(code)
save("finale.bin", shapes.pack(pictures))
save("finale.curves", outlines.pack(pictures))
save("finale.colours", finale.colours(code))

# The ending, and its paths through the ring pattern.
code, data = tracks(88, 2), tracks(154, 6)
pictures, steps = ending.convert(code, data)
save("ending.bin", shapes.pack(pictures))
save("ending.steps", steps)
save("ending.paths", code[0x12D8:0x1A7A])

# The closing picture: 352x280 in 2 planes, each row starting 2 bytes in, with a block of 47 rows laid into the first
# plane, stored inverted.
screen = bytearray(unpack(code[0x1A7A:]))
for row in range(47):
    at = 40 * 44 + 2 + 44 * row
    block = code[0x1C16 + 40 * row:0x1C16 + 40 * (row + 1)]
    screen[at:at + 44] = bytes([255, 255]) + bytes(b ^ 255 for b in block) + bytes([255, 255])
screen += bytes(2)
planes = b"".join(screen[plane * 0x3020 + 2 + 44 * y:plane * 0x3020 + 46 + 44 * y]
                  for plane in range(2) for y in range(280))
# Kept out of the assets, like the ring pattern: tools/end_hd.py makes end_hd.png from this.
png(ROOT / "art" / "end.png", 352, 280, pixels(planes, 2, 352, 280), rgb([0x000, 0xFFF, 0xABE, 0xFFF]))


import prune  # noqa: E402,F401  last: the slivers out of the shape files just made
import cells  # noqa: E402,F401  the colour grid placed and cut, from the pruned grid.bin
