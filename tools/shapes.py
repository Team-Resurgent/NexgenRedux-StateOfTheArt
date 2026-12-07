"""The intro's shapes: decoded, tweened as the original does it, and cut into trapezoids filled as the Amiga fills."""
import struct


def sequence(data):
    count = struct.unpack_from(">H", data, 0)[0]
    return list(struct.unpack_from(f">{count}I", data, 2))


def key(data, at):
    """A key shape: a count, then (y, x) pairs."""
    return [(data[at + 2 + 2 * i], data[at + 1 + 2 * i]) for i in range(data[at])]


def tween(few, many, t):
    """`t` of the way from `few` corners to `many`. Corner k of `few` sits exactly at index k*(n-1)//(m-1)."""
    m, n = len(few), len(many)
    marks = [k * (n - 1) // (m - 1) for k in range(m)]
    points, k = [], 0
    for i, (x, y) in enumerate(many):
        while k < m - 1 and marks[k + 1] <= i:
            k += 1
        if k == m - 1:
            fx, fy = few[k]
        else:
            u = (i - marks[k]) / (marks[k + 1] - marks[k])
            fx = few[k][0] + (few[k + 1][0] - few[k][0]) * u
            fy = few[k][1] + (few[k + 1][1] - few[k][1]) * u
        points.append((fx + (x - fx) * t, fy + (y - fy) * t))
    return points


def frame(data, at):
    """(plane, corners) for each shape of a frame."""
    count, at, shapes = data[at], at + 1, []
    for _ in range(count):
        kind, at = data[at], at + 1
        if kind | 1 >= 0xE6:
            back, forward, step, total = struct.unpack_from(">HHBB", data, at)
            a, b, t = key(data, at - back + 1), key(data, at + forward + 1), step / total
            if len(b) < len(a):
                a, b, t = b, a, 1 - t
            if len(a) > 1:
                shapes.append((((kind | 1) - 0xE4) >> 1, tween(a, b, t)))
            at += 6
        else:
            points = key(data, at)
            shapes.append(((kind - 0xD0) >> 1, points))
            at += 1 + 2 * len(points)
    return shapes


def on_screen(point, zoomed):
    """To the Amiga's 352x290 picture. The first sequence is zoomed a little."""
    x, y = point[0] * 351 / 256, point[1] * 289 / 204
    if zoomed:
        x, y = x - 15, min(point[1] * 350 / 204 + 8, 289)
    return min(max(x, 0), 352), y


def carried(shapes):
    """What the foot of the picture cuts off ends a few lines short of it, level or on a slant, which shows on a big
    screen. Each such edge, with nothing of its plane below it, is taken down past the bottom."""
    edges = {}
    for plane, points in shapes:
        edges.setdefault(plane, []).extend(zip(points, points[1:] + points[:1]))

    def lowest(plane, a, b):
        left, right = sorted((a, b))
        for c, d in edges[plane]:
            (x0, y0), (x1, y1) = sorted((c, d))
            low, high = max(x0, left[0]), min(x1, right[0])
            if high - low <= 0.01 or {c, d} == {a, b}:
                continue
            for x in (low, high):
                other = y0 + (y1 - y0) * (x - x0) / (x1 - x0)
                this = left[1] + (right[1] - left[1]) * (x - left[0]) / (right[0] - left[0])
                if other > this + 0.01:
                    return False
        return True

    done = []
    for plane, points in shapes:
        outline = []
        for i, a in enumerate(points):
            b = points[(i + 1) % len(points)]
            outline.append(a)
            # Well above the foot, an outline that goes on down from either end is no cut: the top of a gap between
            # two legs, say.
            on_down = points[i - 1][1] > a[1] + 0.5 or points[(i + 2) % len(points)][1] > b[1] + 0.5
            width, high = abs(b[0] - a[0]), min(a[1], b[1])
            # The higher ones only where wide, as a cut leg or wrist is and a pointed foot is not.
            if (width > 0.01 and abs(b[1] - a[1]) <= 0.35 * width and (high >= 282 or high >= 276 and width >= 6)
                    and not (high < 285 and on_down) and lowest(plane, a, b)):
                outline += [(a[0], 292), (b[0], 292)]
        done.append((plane, outline))
    return done


def cornered(shapes):
    """A few drawings leave out the corner of the picture their outline goes round, and close straight across from a
    side to the foot, which cuts a big wedge out of the dancer. The corner is put back."""
    done = []
    for plane, points in shapes:
        outline = []
        for a, b in zip(points, points[1:] + points[:1]):
            outline.append(a)
            foot, side = (a, b) if a[1] > b[1] else (b, a)
            if (foot[1] >= 287 and side[1] < 270 and (side[0] <= 1 or side[0] >= 349)
                    and abs(foot[0] - side[0]) >= 150):
                outline.append((side[0], foot[1]))
        done.append((plane, outline))
    return done


def trapezoids(shapes):
    """Even-odd fill of each plane, as [mask, top, bottom, top left, top right, bottom left, bottom right]."""
    edges = []
    for plane, points in carried(shapes):
        for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
            if y0 != y1:
                if y0 > y1:
                    x0, y0, x1, y1 = x1, y1, x0, y0
                edges.append((y0, y1, x0, (x1 - x0) / (y1 - y0), 1 << (plane - 1)))
    edges.sort()

    def x_at(edge, y):
        return edge[2] + (y - edge[0]) * edge[3]

    # Cut wherever a corner is or two edges cross, so that inside a band their order never changes.
    cuts = {y for e in edges for y in e[:2]}
    for i, a in enumerate(edges):
        for b in edges[i + 1:]:
            if b[0] >= a[1]:
                break
            top, bottom = b[0], min(a[1], b[1])
            above, below = x_at(a, top) - x_at(b, top), x_at(a, bottom) - x_at(b, bottom)
            if above * below < 0:
                cuts.add(top + (bottom - top) * above / (above - below))
    cuts = sorted(cuts)

    done, open_ = [], {}
    for top, bottom in zip(cuts, cuts[1:]):
        middle = (top + bottom) / 2
        crossing = sorted((x_at(e, middle), i) for i, e in enumerate(edges) if e[0] <= middle < e[1])
        mask, now = 0, {}
        for (_, left), (_, right) in zip(crossing, crossing[1:]):
            mask ^= edges[left][4]
            if mask:
                shape = open_.get((left, right, mask))
                if shape is None or shape[2] != top:
                    shape = [mask, top, bottom, x_at(edges[left], top), x_at(edges[right], top), 0, 0]
                    done.append(shape)
                shape[2], shape[5], shape[6] = bottom, x_at(edges[left], bottom), x_at(edges[right], bottom)
                now[(left, right, mask)] = shape
        open_ = now
    return done


def pack(pictures, colour=lambda picture, mask: mask):
    """A table of pictures, each a list of (plane, corners) already in screen units, cut into trapezoids."""
    packed = []
    for number, shapes in enumerate(pictures):
        quads = trapezoids(shapes)
        # Positions in sixteenths of an Amiga pixel.
        packed.append(struct.pack(">H", len(quads)) + b"".join(
            struct.pack(">B6H", colour(number, q[0]), *(max(0, round(v * 16)) for v in q[1:])) for q in quads))
    offsets, at = [], 2 + 4 * len(packed)
    for picture in packed:
        offsets.append(at)
        at += len(picture)
    return struct.pack(f">H{len(offsets)}I", len(offsets), *offsets) + b"".join(packed)


def placed(data, at, zoomed=False):
    return [(plane, [on_screen(p, zoomed) for p in points]) for plane, points in frame(data, at)]


def intro(hand, first, second):
    """Every picture of the intro, one for each of its 25-a-second ticks from tick 1."""
    pictures = [placed(hand, at) for at in sequence(hand)[:57]]
    # The first dancers are drawn into the other plane, over the hand's last picture, which stays.
    held = pictures[-1]
    pictures += [held + [(2, points) for _, points in placed(first, at, True)] for at in sequence(first)]
    pictures += [placed(second, at) for at in sequence(second)[55:]]
    return pack(pictures)
