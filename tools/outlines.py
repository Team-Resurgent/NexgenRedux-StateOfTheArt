"""The dancers' outlines for the modern look: curved, and each drawing paired point for point with the next, so that
the player only has to blend from one to the other."""
import math
import struct

import shapes

SPACING, MOST = 3.5, 320     # Amiga pixels between points, and the most points to a shape
JUMP = 16                    # further than this on average, and the next drawing is another pose: no blending


def curved(points):
    """Through the same corners, rounded between them. Sharp turns, and where the picture cuts, stay as they are."""
    n, out = len(points), []

    def sharp(i):
        (ax, ay), (bx, by), (cx, cy) = points[i - 1], points[i], points[(i + 1) % n]
        if by >= 286 or bx <= 1 or bx >= 349:
            return True
        turn = abs(math.remainder(math.atan2(cy - by, cx - bx) - math.atan2(by - ay, bx - ax), 2 * math.pi))
        return turn > 1.5

    for i in range(n):
        p1, p2 = points[i], points[(i + 1) % n]
        p0 = p1 if sharp(i) else points[i - 1]
        p3 = p2 if sharp((i + 1) % n) else points[(i + 2) % n]
        for k in range(6):
            t = k / 6
            out.append(tuple(0.5 * (2 * p1[a] + (p2[a] - p0[a]) * t + (2 * p0[a] - 5 * p1[a] + 4 * p2[a] - p3[a]) * t * t
                                    + (3 * p1[a] - p0[a] - 3 * p2[a] + p3[a]) * t * t * t) for a in (0, 1)))
    return out


def length(points):
    return sum(math.dist(a, b) for a, b in zip(points, points[1:] + points[:1]))


def spread(points, count):
    """`count` points evenly round the outline."""
    total, out, done, i = length(points), [], 0.0, 0
    for k in range(count):
        want = total * k / count
        while True:
            a, b = points[i], points[(i + 1) % len(points)]
            step = math.dist(a, b)
            if done + step >= want and step > 0:
                break
            done, i = done + step, i + 1
        t = (want - done) / step
        out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def area(points):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1])) / 2


def paired(a, b):
    """`b`'s points in the order that lies nearest to `a`'s, and how far off they are on average."""
    if area(a) * area(b) < 0:
        b = b[::-1]
    n = len(a)

    def off(shift, step):
        return sum(math.dist(a[i], b[(i + shift) % n]) for i in range(0, n, step)) / len(range(0, n, step))

    rough = min(range(0, n, 3), key=lambda s: off(s, 5))
    best = min(range(rough - 3, rough + 4), key=lambda s: off(s, 2))
    return [b[(i + best) % n] for i in range(n)], off(best, 1)


def inside(point, outline):
    x, y, odd = point[0], point[1], False
    for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (x1 - x0) * (y - y0) / (y1 - y0):
            odd = not odd
    return odd


def crosses(points):
    """Whether any two sides cross, which the player's filling cannot take."""
    sides = sorted(((min(a[0], b[0]), max(a[0], b[0]), a, b, i)
                    for i, (a, b) in enumerate(zip(points, points[1:] + points[:1]))))

    def turn(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    for k, (_, high, a, b, i) in enumerate(sides):
        for low, _, c, d, j in sides[k + 1:]:
            if low > high:
                break
            if abs(i - j) in (1, len(points) - 1):
                continue
            if turn(a, b, c) * turn(a, b, d) < 0 and turn(c, d, a) * turn(c, d, b) < 0:
                return True
    return False


def prepared(picture):
    """The picture's shapes, as they are filled, curved. Corners repeated in a row are taken out."""
    out = []
    for _, points in shapes.carried(picture):
        clean = [p for i, p in enumerate(points) if math.dist(p, points[i - 1]) > 0.3]
        if len(clean) >= 3:
            out.append(curved(clean))
    return out


def pack(pictures):
    """For each picture: 255 if it must be drawn the old way, or its number of shapes, and for each a hole flag, a
    point count, the points now and the points at the next picture, in sixteenths of an Amiga pixel."""
    ready = [prepared(p) for p in pictures]
    packed, old = [], 0
    for number, now in enumerate(ready):
        following = ready[number + 1] if number + 1 < len(ready) else []
        record, usable = [], True
        for index, shape in enumerate(now):
            count = max(8, min(MOST, int(length(shape) / SPACING)))
            a = spread(shape, count)
            b = a
            if len(following) == len(now):
                to, off = paired(a, spread(following[index], count))
                if off <= JUMP:
                    b = to
            if crosses(a):
                usable = False
            if b is not a and crosses([((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) for p, q in zip(a, b)]):
                b = a
            hole = sum(inside(shape[0], other) for k, other in enumerate(now) if k != index) % 2
            record.append((hole, a, b))
        if not usable:
            old += 1
            packed.append(bytes([255]))
            continue
        record.sort(key=lambda r: r[0])
        body = bytes([len(record)])
        for hole, a, b in record:
            body += struct.pack(">BH", hole, len(a))
            body += b"".join(struct.pack(">2h", round(x * 16), round(y * 16)) for x, y in a + b)
        packed.append(body)
    offsets, at = [], 2 + 4 * len(packed)
    for picture in packed:
        offsets.append(at)
        at += len(picture)
    print(f"  {old} of {len(pictures)} pictures are left as they were")
    return struct.pack(f">H{len(offsets)}I", len(offsets), *offsets) + b"".join(packed)
