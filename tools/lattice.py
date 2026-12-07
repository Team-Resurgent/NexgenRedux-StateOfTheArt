"""The layered shapes redrawn in 3D for a wide screen: a block of square beams two cells each way, seen by a camera that
passes through the places and angles fitted to the disk's own pictures where they could be, and moves smoothly between.
The pictures are laid out and coloured as mirror.py's are, across the whole 16:9 screen."""
import itertools
import math

THICK = 0.103        # half a beam's width, in cells
FOCUS = 903          # the original's lens, in 1280x720 pixels: the wider screen sees further to each side
COUNT = 144          # as many camera places as the disk has pictures
NEAR = 0.05

# (picture, rotation vector, translation)
KEYS = (
    (0, (-1.362, 0.258, -0.289), (-0.319, 0.554, 0.599)),
    (6, (-0.336, 1.238, -0.364), (0.231, -0.284, 0.978)),
    (7, (-0.376, 1.283, -0.445), (0.165, -0.250, 0.978)),
    (8, (-0.422, 1.161, -0.402), (0.121, -0.146, 0.807)),
    (12, (-0.872, 0.697, -0.407), (-0.227, 0.053, 0.660)),
    (13, (-0.755, 0.643, -0.368), (-0.177, 0.159, 0.860)),
    (14, (-0.765, 0.666, -0.327), (-0.264, 0.240, 0.920)),
    (15, (-0.748, 0.688, -0.315), (-0.333, 0.326, 0.995)),
    (16, (-0.810, 0.613, -0.389), (-0.293, 0.382, 0.943)),
    (17, (-0.891, 0.553, -0.411), (-0.287, 0.408, 0.871)),
    (18, (-0.971, 0.487, -0.416), (-0.284, 0.434, 0.825)),
    (19, (-1.045, 0.440, -0.417), (-0.280, 0.459, 0.759)),
    (20, (-1.121, 0.408, -0.409), (-0.290, 0.489, 0.712)),
    (21, (-1.177, 0.360, -0.381), (-0.302, 0.508, 0.684)),
    (22, (-1.250, 0.325, -0.352), (-0.315, 0.518, 0.648)),
    (23, (-1.316, 0.296, -0.321), (-0.327, 0.531, 0.604)),
    (24, (-1.362, 0.258, -0.289), (-0.319, 0.554, 0.599)),
    (25, (-1.448, 0.232, -0.225), (-0.359, 0.528, 0.548)),
    (26, (-1.569, 0.191, -0.178), (-0.374, 0.457, 0.488)),
    (27, (-1.640, 0.167, -0.149), (-0.341, 0.433, 0.462)),
    (28, (-1.645, 0.155, -0.075), (-0.357, 0.480, 0.465)),
    (29, (-1.633, 0.175, 0.016), (-0.397, 0.547, 0.510)),
    (30, (-1.740, 0.166, 0.098), (-0.416, 0.461, 0.492)),
    (32, (-1.937, 0.112, 0.248), (-0.363, 0.254, 0.423)),
    (33, (-1.943, 0.110, 0.335), (-0.364, 0.261, 0.457)),
    (42, (-1.615, 0.269, 1.052), (-0.178, 0.406, 0.724)),
    (43, (-1.608, 0.276, 1.136), (-0.113, 0.330, 0.747)),
    (44, (-1.570, 0.334, 1.173), (-0.059, 0.328, 0.737)),
    (45, (-1.505, 0.369, 1.220), (-0.002, 0.331, 0.775)),
    (52, (-1.465, 1.089, 1.347), (0.240, 0.063, 0.614)),
    (59, (-1.672, 0.783, 0.947), (-0.875, 0.488, -0.933)),
    (60, (-1.636, 0.808, 0.967), (-0.872, 0.479, -0.883)),
    (61, (-1.571, 0.923, 0.893), (-0.852, 0.549, -0.718)),
    (62, (-1.516, 0.888, 0.866), (-0.754, 0.582, -0.668)),
    (63, (-1.378, 0.794, 0.812), (-0.571, 0.702, -0.672)),
    (64, (-1.225, 0.708, 0.760), (-0.394, 0.868, -0.683)),
    (92, (-1.184, 0.062, 0.434), (0.561, 0.456, 0.484)),
    (93, (-1.118, 0.186, 0.425), (0.594, 0.428, 0.631)),
    (94, (-1.120, 0.257, 0.410), (0.644, 0.364, 0.477)),
    (95, (-1.115, 0.303, 0.404), (0.686, 0.313, 0.350)),
    (96, (-1.065, 0.333, 0.444), (0.695, 0.305, 0.373)),
    (97, (-1.094, 0.505, 0.369), (0.740, 0.145, 0.243)),
    (98, (-0.952, 0.652, 0.290), (0.789, 0.065, 0.200)),
    (99, (-0.904, 0.754, 0.239), (0.813, -0.024, 0.149)),
    (100, (-0.814, 0.862, 0.269), (0.795, -0.027, 0.057)),
    (101, (-0.731, 0.970, 0.303), (0.776, -0.019, 0.000)),
    (102, (-0.609, 0.950, 0.272), (0.879, 0.002, 0.047)),
    (103, (-0.460, 0.808, 0.190), (1.026, -0.015, 0.122)),
    (107, (0.311, 0.228, 0.463), (1.406, -0.762, 0.389)),
    (108, (0.350, 0.181, 0.442), (1.457, -0.838, 0.494)),
    (126, (-0.810, 0.613, -0.389), (-0.293, 0.382, 0.943)),
    (143, (-1.640, 0.167, -0.149), (-0.341, 0.433, 0.462)),
)


def quaternion(v):
    angle = math.sqrt(sum(a * a for a in v))
    if angle < 1e-9:
        return (1.0, 0.0, 0.0, 0.0)
    k = math.sin(angle / 2) / angle
    return (math.cos(angle / 2), v[0] * k, v[1] * k, v[2] * k)


def matrix(q):
    n = math.sqrt(sum(a * a for a in q))
    w, x, y, z = (a / n for a in q)
    return ((1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)),
            (2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)),
            (2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)))


def cameras():
    """A rotation and a translation for each picture."""
    keys = []
    for number, turn, place in KEYS:
        q = quaternion(turn)
        if keys and sum(a * b for a, b in zip(q, keys[-1][1])) < 0:
            q = tuple(-a for a in q)
        keys.append((number, q, place))
    raw = []
    for n in range(COUNT):
        before = max((k for k in keys if k[0] <= n), default=keys[0], key=lambda k: k[0])
        after = min((k for k in keys if k[0] >= n), default=keys[-1], key=lambda k: k[0])
        t = 0 if after[0] == before[0] else (n - before[0]) / (after[0] - before[0])
        t = t * t * (3 - 2 * t) if after[0] - before[0] > 2 else t
        raw.append([a + (b - a) * t for a, b in zip(before[1] + before[2], after[1] + after[2])])
    smooth = []
    for n in range(COUNT):
        near = [(math.exp(-(m - n) ** 2 / 4), raw[m]) for m in range(max(0, n - 4), min(COUNT, n + 5))]
        smooth.append([sum(w * v[i] for w, v in near) / sum(w for w, _ in near) for i in range(7)])
    # Where the disk's pictures matched nothing, at either end, the camera keeps turning slowly.
    for n in list(range(keys[0][0] - 1, -1, -1)) + list(range(keys[-1][0] + 1, COUNT)):
        away = keys[0][0] - n if n < keys[0][0] else n - keys[-1][0]
        w, x, y, z = smooth[n][:4]
        c, s = math.cos(away * 0.02), math.sin(away * 0.02)
        smooth[n][:4] = [w * c - y * s, x * c + z * s, y * c + w * s, z * c - x * s]
    return [(matrix(v[:4]), v[4:]) for v in smooth]


def boxes():
    """The beams and the blocks where they meet."""
    for corner in itertools.product(range(3), repeat=3):
        centre = [c - 1 for c in corner]
        yield [c - THICK for c in centre], [c + THICK for c in centre], None
        for axis in range(3):
            if corner[axis] < 2:
                low, high = [c - THICK for c in centre], [c + THICK for c in centre]
                low[axis], high[axis] = centre[axis] + THICK, centre[axis] + 1 - THICK
                yield low, high, axis


def side(poly, a, b, inside):
    """The part of a convex polygon on one side of the line a-b."""
    def where(p):
        v = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        return v if inside else -v

    out = []
    for p, q in zip(poly, poly[1:] + poly[:1]):
        u, v = where(p), where(q)
        if u >= 0:
            out.append(p)
        if u * v < 0:
            out.append((p[0] + (q[0] - p[0]) * u / (u - v), p[1] + (q[1] - p[1]) * u / (u - v)))
    return out


def area(poly):
    return sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(poly, poly[1:] + poly[:1])) / 2


def box_of(poly):
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    return min(xs), min(ys), max(xs), max(ys)


def cut(poly, other):
    """A convex polygon split by another (wound the positive way): (the pieces outside it, the piece inside it)."""
    a, b = box_of(poly), box_of(other)
    if a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1]:
        return [poly], []
    outside, rest = [], poly
    for p, q in zip(other, other[1:] + other[:1]):
        piece = side(rest, p, q, False)
        if len(piece) > 2 and abs(area(piece)) > 0.5:
            outside.append(piece)
        rest = side(rest, p, q, True)
        if len(rest) < 3 or abs(area(rest)) <= 0.5:
            return [poly], []
    return outside, rest


def view(turn, place):
    """What shows from a camera: [(colour value, convex polygon in 1280x720)], none overlapping."""
    eye = [-sum(turn[r][c] * place[r] for r in range(3)) for c in range(3)]

    def distance(box):
        return sum(max(box[0][a] - eye[a], eye[a] - box[1][a], 0) for a in range(3))

    covered, seen = [], []
    for low, high, along in sorted(boxes(), key=distance):
        for axis in range(3):
            if low[axis] <= eye[axis] <= high[axis]:
                continue
            face = low[axis] if eye[axis] < low[axis] else high[axis]
            a, b = (x for x in range(3) if x != axis)
            poly = []
            for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
                p = [0, 0, 0]
                p[axis], p[a], p[b] = face, (high if u else low)[a], (high if v else low)[b]
                poly.append([sum(turn[r][c] * p[c] for c in range(3)) + place[r] for r in range(3)])
            clipped = []
            for p, q in zip(poly, poly[1:] + poly[:1]):
                if p[2] > NEAR:
                    clipped.append(p)
                if (p[2] > NEAR) != (q[2] > NEAR):
                    k = (NEAR - p[2]) / (q[2] - p[2])
                    clipped.append([i + (j - i) * k for i, j in zip(p, q)])
            if len(clipped) < 3:
                continue
            flat = [(640 + FOCUS * p[0] / p[2], 360 + FOCUS * p[1] / p[2]) for p in clipped]
            if area(flat) < 0:
                flat.reverse()
            for p, q in (((0, 0), (1280, 0)), ((1280, 0), (1280, 720)), ((1280, 720), (0, 720)), ((0, 720), (0, 0))):
                flat = side(flat, p, q, True) if len(flat) > 2 else []
            if len(flat) < 3 or area(flat) <= 0.5:
                continue
            # Sides of the beams are blue; the faces the camera looks at are red or pink by which way the beam runs.
            # The face looked at is the one lying most nearly square to the view.
            looking = max(range(3), key=lambda c: abs(turn[2][c]))
            value = 2 if axis != looking else (3 if along == min(x for x in range(3) if x != looking) else 1)
            pieces = [flat]
            for other in covered:
                pieces = [part for piece in pieces for part in cut(piece, other)[0]]
                if not pieces:
                    break
            seen += [(value, piece) for piece in pieces]
            covered.append(flat)
    return seen


def layered(now, before):
    """Two views as one: [(plane mask, polygon)], this one in bitplanes 1 and 2, the one before in 3 and 4."""
    parts, under = [], [poly for _, poly in before]
    for value, poly in now:
        rest = [poly]
        for older, other in before:
            left = []
            for piece in rest:
                outside, inside = cut(piece, other)
                left += outside
                if inside:
                    parts.append((value | older << 2, inside))
            rest = left
        parts += [(value, piece) for piece in rest]
    for older, poly in before:
        rest = [poly]
        for _, other in now:
            rest = [part for piece in rest for part in cut(piece, other)[0]]
        parts += [(older << 2, piece) for piece in rest]
    return parts


def trapezoids(parts):
    """Convex polygons cut into [mask, top, bottom, top left, top right, bottom left, bottom right], in the 352x290
    units the other parts use, here stretched over the whole screen."""
    done = []
    for mask, poly in parts:
        poly = [(x * 352 / 1280, y * 290 / 720) for x, y in poly]
        levels = sorted({p[1] for p in poly})
        for top, bottom in zip(levels, levels[1:]):
            if bottom - top < 0.04:
                continue
            ends = []
            for y in (top, bottom):
                middle = (top + bottom) / 2
                crossing = []
                for p, q in zip(poly, poly[1:] + poly[:1]):
                    if min(p[1], q[1]) <= middle < max(p[1], q[1]):
                        crossing.append(p[0] + (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1]))
                ends.append((min(crossing), max(crossing)))
            done.append([mask, top, bottom, ends[0][0], ends[0][1], ends[1][0], ends[1][1]])
    return done
