"""Generate the Longhaul twin belt: a 1 m continuous belt module, a 4 m stand, textures, material and model files.

All geometry and textures are made here from scratch. Run from anywhere:  python build_module.py
Model frame (street asset): +x along the line; the road axis is at y = AXIS; z = 0 on the road.
Street assets are rigid: the game cannot bend them in curves. So the continuous parts come in short 1 m pieces that
overlap their neighbours (no gap or wedge in curves or where the game spaces them a little wider), with their ends
slightly sheared so overlapping faces cross instead of flickering, and textures repeat every metre (no seam).
Texture atlas: one full-height column per surface kind, so a flipped v axis cannot swap materials.
"""
import io
import math
import pathlib
import struct

import numpy as np
from PIL import Image

import tf3mesh

ROOT = pathlib.Path(__file__).resolve().parent.parent / "content" / "longhaul"
AXIS = 2.10          # where the road axis lies in the asset frame (measured in game by the old mod's author)
LENGTH = 4.0         # texture scale: one atlas height per 4 m (v = x / LENGTH)
PITCH = 1.0          # belt module every 1 m
OVERLAP = 0.12       # each end reaches this far into the next module
SEG = PITCH + 2 * OVERLAP
STAND_EVERY = 4.0    # stands, idlers, sleepers: one set every 4 m
SHEAR = np.array((0.0, 0.001, -0.0015))   # how far a module end is moved, so overlaps cross (not coplanar)
PERIOD = 512         # atlas rows per metre: kinds on the belt repeat every metre
PERIODIC = ("frame", "galv", "rubber", "orange", "grate", "warning")
KINDS = ("frame", "galv", "rubber", "roller", "orange", "concrete", "grate", "dark",
         "tier_light", "tier_std", "tier_high",    # paint of the section vehicles per belt tier
         "cladding", "glass", "warning", "belt", "lamp")
SIZE = 2048      # 2K atlas: about 512 px per metre along a column
COLW = SIZE // len(KINDS)


# ------------------------------------------------------------------ geometry
class Mesh:
    def __init__(self, along_x=False):
        self.tris = []      # (positions 3x3, uvs 3x2, normal 3, tangent 4)
        self.along_x = along_x   # v = x / LENGTH on faces running along x, so pieces tile without a seam

    def quad(self, p, kind, out):
        """p: 4 corners in order around the face. out: a vector pointing to the visible side."""
        p = [np.array(c, float) for c in p]
        if np.dot(np.cross(p[1] - p[0], p[2] - p[0]), out) < 0:
            p = [p[0], p[3], p[2], p[1]]
        e1, e2 = p[1] - p[0], p[3] - p[0]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        n /= np.linalg.norm(n)
        long_is_e1 = np.linalg.norm(e1) >= np.linalg.norm(e2)
        long_edge, short_edge = (e1, e2) if long_is_e1 else (e2, e1)
        du = min(1.0, np.linalg.norm(short_edge) / 0.7) * (COLW - 16) / SIZE
        dv = np.linalg.norm(long_edge) / LENGTH            # repeats down the full-height column
        u0 = (KINDS.index(kind) * COLW + 8) / SIZE
        # corner uvs in the order p0, p1, p2, p3
        if long_is_e1:
            uv = [(u0, 0), (u0, dv), (u0 + du, dv), (u0 + du, 0)]
            du_dir, dv_dir = e2, e1
        else:
            uv = [(u0, 0), (u0 + du, 0), (u0 + du, dv), (u0, dv)]
            du_dir, dv_dir = e1, e2
        if self.along_x and abs(long_edge[0]) > 0.9 * np.linalg.norm(long_edge):
            uv = [(uv[k][0], p[k][0] / LENGTH) for k in range(4)]
            dv_dir = np.array((1.0, 0, 0))
        t = du_dir - n * np.dot(du_dir, n)
        t /= np.linalg.norm(t)
        w = 1.0 if np.dot(np.cross(n, t), dv_dir) > 0 else -1.0
        for a, b, c in ((0, 1, 2), (0, 2, 3)):
            self.tris.append(([p[a], p[b], p[c]], [uv[a], uv[b], uv[c]], n, (*t, w)))

    def tri(self, a, b, c, kind, out):
        """Single triangle: as quad, uv from the first two edges."""
        p = [np.array(v, float) for v in (a, b, c)]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        if np.linalg.norm(n) < 1e-12:
            return
        if np.dot(n, out) < 0:
            p = [p[0], p[2], p[1]]
            n = -n
        n /= np.linalg.norm(n)
        e = p[1] - p[0]
        t = e / np.linalg.norm(e)
        u0 = (KINDS.index(kind) * COLW + 8) / SIZE
        w = (COLW - 16) / SIZE
        uv = [(u0 + w * 0.5 + np.dot(q - p[0], np.cross(n, t)) * w, np.dot(q - p[0], t) / LENGTH) for q in p]
        self.tris.append((p, uv, n, (*t, 1.0)))

    def box(self, c, s, kind, skip=""):
        """Axis-aligned box. skip: faces to leave out, from 'x' 'X' 'y' 'Y' 'z' 'Z' (lower = minus side)."""
        c, h = np.array(c, float), np.array(s, float) / 2
        for axis, name in enumerate("xyz"):
            a, b = [i for i in range(3) if i != axis]
            for sign, tag in ((-1, name), (1, name.upper())):
                if tag in skip:
                    continue
                pts = []
                for sa, sb in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    q = c.copy()
                    q[axis] += sign * h[axis]
                    q[a] += sa * h[a]
                    q[b] += sb * h[b]
                    pts.append(q)
                out = np.zeros(3)
                out[axis] = sign
                self.quad(pts, kind, out)

    def tube(self, a, b, r, sides, kind, smooth=False):
        a, b = np.array(a, float), np.array(b, float)
        d = (b - a) / np.linalg.norm(b - a)
        s = np.cross(d, (1.0, 0, 0) if abs(d[0]) < 0.9 else (0, 1.0, 0))
        s /= np.linalg.norm(s)
        t = np.cross(d, s)
        ring = [math.cos(i * math.tau / sides) * s + math.sin(i * math.tau / sides) * t for i in range(sides)]
        for i in range(sides):
            j = (i + 1) % sides
            first = len(self.tris)
            self.quad([a + ring[i] * r, a + ring[j] * r, b + ring[j] * r, b + ring[i] * r], kind, ring[i] + ring[j])
            if smooth:                         # normals from the ring, so the tube shades round
                for k in (first, first + 1):
                    pos, uv, n, tan = self.tris[k]
                    ns = []
                    for q in pos:
                        v = q - a
                        v = v - d * np.dot(v, d)
                        ns.append(v / np.linalg.norm(v))
                    self.tris[k] = (pos, uv, ns, tan)
        for end, out in ((a, -d), (b, d)):             # end caps, so the rollers are not hollow
            rim = [end + q * r for q in ring]
            for i in range(1, sides - 2, 2):
                self.quad([rim[0], rim[i], rim[i + 1], rim[i + 2]], kind, out)

    def prism(self, x0, x1, profile, kind, caps=True):
        """Member along x with any closed cross-section [(y, z), ...]: chamfers, channels, angles."""
        cy = sum(y for y, _ in profile) / len(profile)
        cz = sum(z for _, z in profile) / len(profile)
        area = sum(y0 * z1 - y1 * z0 for (y0, z0), (y1, z1) in zip(profile, profile[1:] + profile[:1]))
        orient = 1.0 if area > 0 else -1.0             # counter-clockwise: the outside is right of each edge
        for (y0, z0), (y1, z1) in zip(profile, profile[1:] + profile[:1]):
            n = orient * np.array((0, z1 - z0, -(y1 - y0)), float)
            self.quad([(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)], kind, n)
        if caps:
            for x, sign in ((x0, -1.0), (x1, 1.0)):
                c = np.array((x, cy, cz))
                for (y0, z0), (y1, z1) in zip(profile, profile[1:] + profile[:1]):
                    self.tri(c, (x, y0, z0), (x, y1, z1), kind, np.array((sign, 0, 0)))

    def bevel_box(self, c, s, kind, bevel=0.012, caps=True):
        """Box along x with its four long edges chamfered."""
        x, y, z = c
        hy, hz = s[1] / 2, s[2] / 2
        b = min(bevel, hy * 0.4, hz * 0.4)
        prof = [(y - hy + b, z - hz), (y + hy - b, z - hz), (y + hy, z - hz + b), (y + hy, z + hz - b),
                (y + hy - b, z + hz), (y - hy + b, z + hz), (y - hy, z + hz - b), (y - hy, z - hz + b)]
        self.prism(x - s[0] / 2, x + s[0] / 2, prof, kind, caps)

    def post(self, c, s, kind, bevel=0.01):
        """Upright with chamfered vertical edges (an x-prism turned up: built directly)."""
        x, y, z = c
        hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
        b = min(bevel, hx * 0.4, hy * 0.4)
        ring = [(x - hx + b, y - hy), (x + hx - b, y - hy), (x + hx, y - hy + b), (x + hx, y + hy - b),
                (x + hx - b, y + hy), (x - hx + b, y + hy), (x - hx, y + hy - b), (x - hx, y - hy + b)]
        for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
            n = np.array((y1 - y0, -(x1 - x0), 0.0))
            if np.dot(n, ((x0 + x1) / 2 - x, (y0 + y1) / 2 - y, 0)) < 0:
                n = -n
            self.quad([(x0, y0, z - hz), (x1, y1, z - hz), (x1, y1, z + hz), (x0, y0, z + hz)], kind, n)
        top = np.array((x, y, z + hz))
        for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
            self.tri(top, (x0, y0, z + hz), (x1, y1, z + hz), kind, np.array((0, 0, 1.0)))

    def sheet(self, profile, kind, x0, x1):
        """Two-sided strip from x0 to x1 from a cross-section [(y, z), ...]."""
        for (y0, z0), (y1, z1) in zip(profile, profile[1:]):
            pts = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)]
            up = np.array((0, -(z1 - z0), y1 - y0), float)
            if up[2] < 0:
                up = -up
            self.quad(pts, kind, up)
            self.quad([(x, y, z - 0.01) for x, y, z in pts], kind, -up)   # underside, 1 cm lower
        for k, (y, z) in ((0, profile[0]), (-1, profile[-1])):           # belt edges: close the 1 cm gap
            ny, nz = profile[1] if k == 0 else profile[-2]
            out = np.array((0, y - ny, z - nz), float)
            self.quad([(x0, y, z), (x1, y, z), (x1, y, z - 0.01), (x0, y, z - 0.01)], kind, out)


def channel(m, x0, x1, y, z, h, w, opening, kind):
    """C-channel stringer, web at y, flanges toward the opening side (+1 / -1)."""
    t = 0.008
    o = opening
    prof = [(y, z - h / 2), (y + o * w, z - h / 2), (y + o * w, z - h / 2 + t), (y + o * t, z - h / 2 + t),
            (y + o * t, z + h / 2 - t), (y + o * w, z + h / 2 - t), (y + o * w, z + h / 2), (y, z + h / 2)]
    m.prism(x0, x1, prof, kind, caps=False)


def idler_set(m, x, y, sides):
    """Three-roll troughing idler: smooth rolls with bearing caps, a pressed-steel frame, two feet."""
    m.tube((x, y - 0.26, 0.74), (x, y + 0.26, 0.74), 0.055, sides, "roller", smooth=True)
    for s in (-1, 1):
        a, b = np.array((x, y + s * 0.28, 0.75)), np.array((x, y + s * 0.54, 0.91))
        m.tube(a, b, 0.055, sides, "roller", smooth=True)
        m.tube(b, b + (b - a) / np.linalg.norm(b - a) * 0.03, 0.03, 8, "dark", smooth=True)   # bearing cap
        m.post((x, y + s * 0.59, 0.855), (0.07, 0.06, 0.15), "frame", 0.012)                   # wing bracket, standing on the stringer
        m.box((x, y + s * 0.30, 0.70), (0.06, 0.05, 0.05), "frame")                             # centre bracket
    m.bevel_box((x, y, 0.665), (0.08, 1.28, 0.04), "frame", 0.01)                              # cross member


def pieces():
    """x ranges of one belt module: the two overlap ends and the middle (the ends are sheared, see shear_ends)."""
    i, e = PITCH / 2 - OVERLAP, SEG / 2
    return ((-e, -i), (-i, i), (i, e))


def shear_ends(m, inner=PITCH / 2 - OVERLAP, ramp=2 * OVERLAP):
    """Move each end ramp (|x| from inner to inner + ramp) by up to SHEAR, so where two pieces overlap their faces
    cross instead of lying on each other. Needs vertices at |x| = inner (see split_x)."""
    out = []
    for pos, uv, n, tan in m.tris:
        moved = [q + SHEAR * min(1.0, max(0.0, (abs(q[0]) - inner) / ramp)) for q in pos]
        out.append((moved, uv, n, tan))
    m.tris = out
    return m


def split_x(m, planes):
    """Cut every triangle at the planes x = c, so each new triangle lies between two planes (uvs interpolated)."""
    for c in planes:
        out = []
        for pos, uv, n, tan in m.tris:
            ns = n if np.ndim(n) == 2 else [n] * 3
            side = [q[0] - c for q in pos]
            if all(d >= -1e-9 for d in side) or all(d <= 1e-9 for d in side):
                out.append((pos, uv, n, tan))
                continue
            poly = []                                    # (position, uv, normal) around the triangle, cut points added
            for i in range(3):
                j = (i + 1) % 3
                poly.append((np.array(pos[i], float), np.array(uv[i], float), np.array(ns[i], float)))
                if (side[i] < 0) != (side[j] < 0) and abs(side[i] - side[j]) > 1e-12:
                    t = side[i] / (side[i] - side[j])
                    lerp = lambda a, b: np.array(a, float) + (np.array(b, float) - np.array(a, float)) * t
                    poly.append((lerp(pos[i], pos[j]), lerp(uv[i], uv[j]), lerp(ns[i], ns[j])))
            for keep in (lambda d: d <= 1e-9, lambda d: d >= -1e-9):
                half = [v for v in poly if keep(v[0][0] - c)]
                for k in range(1, len(half) - 1):
                    tri = (half[0], half[k], half[k + 1])
                    out.append(([v[0] for v in tri], [tuple(v[1]) for v in tri],
                                [v[2] / np.linalg.norm(v[2]) for v in tri] if np.ndim(n) == 2 else n, tan))
        m.tris = out
    return m


def belt_module(lod=0):
    """The continuous belt as the street draws it, one 1.24 m piece every 1 m: carrying and return belts, stringers,
    walkway, kick plates, handrail and pull cord. lod 0 full detail (to 150 m), 1 simpler (to 500 m), 2 outline."""
    m = Mesh(along_x=True)
    for x0, x1 in (pieces() if lod < 2 else ((-SEG / 2, SEG / 2),)):     # far away: one piece, no shear
        xc, xl = (x0 + x1) / 2, x1 - x0
        for side in (-1.0, 1.0):
            y = AXIS + side
            m.sheet([(y - 0.52, 0.98), (y - 0.27, 0.82), (y + 0.27, 0.82), (y + 0.52, 0.98)], "rubber", x0, x1)
            if lod < 2:
                m.sheet([(y - 0.46, 0.52), (y + 0.46, 0.52)], "rubber", x0, x1)              # return strand
            for s in (-1, 1):
                if lod == 0:
                    channel(m, x0, x1, y + s * 0.62, 0.70, 0.16, 0.06, -s, "frame")          # C-channel stringers
                else:
                    m.box((xc, y + s * 0.62, 0.70), (xl, 0.07, 0.16), "frame", "xX")
        if lod == 0:
            m.bevel_box((xc, AXIS, 0.62), (xl, 0.62, 0.04), "grate", 0.008, caps=False)       # walkway
            for s in (-1, 1):                                                                 # kick plates
                m.bevel_box((xc, AXIS + s * 0.32, 0.67), (xl, 0.012, 0.08), "galv", 0.003, caps=False)
            m.bevel_box((xc, AXIS, 0.66), (xl, 0.05, 0.012), "warning", 0.003, caps=False)  # centre stripe
            for y in (-1.95, 1.95):
                m.tube((x0, AXIS + y, 1.10), (x1, AXIS + y, 1.10), 0.008, 6, "orange")           # pull cord
                m.tube((x0, AXIS + y, 0.82), (x1, AXIS + y, 0.82), 0.02, 8, "galv", smooth=True)   # mid rail
        else:
            m.box((xc, AXIS, 0.62), (xl, 0.62, 0.04), "grate", "xX")                          # shared walkway
    return shear_ends(m)


def belt_stand(lod=0):
    """Everything that stands at points, one set every 4 m: idlers, return roller, sleeper, legs, edge posts."""
    m = Mesh()
    if lod == 0:
        for side in (-1.0, 1.0):
            y = AXIS + side
            for x in (-1.0, 1.0):
                idler_set(m, x, y, 12)
            m.tube((0, y - 0.5, 0.45), (0, y + 0.5, 0.45), 0.05, 12, "roller", smooth=True)   # return roller
            for s in (-1, 1):
                m.post((0, y + s * 0.53, 0.52), (0.05, 0.05, 0.30), "frame", 0.008)          # its hangers
        m.post((0, AXIS, 0.07), (0.36, 3.7, 0.24), "concrete", 0.03)                     # sleeper, chamfered
        for y in (-1.62, -0.38, 0.38, 1.62):
            m.post((0, AXIS + y, 0.405), (0.09, 0.07, 0.43), "frame", 0.012)              # legs
            m.box((0, AXIS + y, 0.195), (0.16, 0.14, 0.012), "galv")                       # base plates
            for bx in (-0.05, 0.05):
                m.tube((bx, AXIS + y + 0.045, 0.2), (bx, AXIS + y + 0.045, 0.22), 0.009, 6, "dark")   # anchor bolts
        for y in (-1.95, 1.95):        # edge posts, outside the widest (B1600) section: carry handrail and pull cord
            m.post((0, AXIS + y, 0.62), (0.05, 0.05, 1.0), "orange", 0.008)
            m.box((0, AXIS + y, 1.115), (0.04, 0.03, 0.02), "orange")                       # cord eye
            m.box((0, AXIS + y, 0.95), (0.06, 0.04, 0.09), "warning")                       # pull switch
        return m
    sides = (8, 6, 4)[lod]
    if lod < 2:
        for side in (-1.0, 1.0):
            y = AXIS + side
            for x in (-1.0, 1.0):                                                          # three-roll idlers
                m.tube((x, y - 0.26, 0.74), (x, y + 0.26, 0.74), 0.055, sides, "roller")
                for s in (-1, 1):
                    m.tube((x, y + s * 0.28, 0.75), (x, y + s * 0.54, 0.91), 0.055, sides, "roller")
                    m.box((x, y + s * 0.59, 0.80), (0.07, 0.06, 0.26), "frame", "z")
    m.box((0, AXIS, 0.07), (0.36, 3.7, 0.24), "concrete", "z")                        # sleeper, dips into the road
    for y in (-1.62, -0.38, 0.38, 1.62):
        m.box((0, AXIS + y, 0.405), (0.09, 0.07, 0.43), "frame", "zZ")
    return m


LAMP_EVERY = 24.0       # one lamp mast per 24 m of belt


def lamp_mast(lod=0):
    """Lamp mast at the outer handrail line, arm over the belt, lamp head facing down. Same frame as the belt."""
    m = Mesh()
    y = AXIS + 1.95
    if lod == 0:
        m.box((0, y, 0.205), (0.22, 0.22, 0.02), "galv")                             # base plate
        m.post((0, y, 1.55), (0.09, 0.09, 2.7), "frame", 0.015)                        # mast
        m.bevel_box((0, y - 0.55, 2.86), (0.07, 1.2, 0.06), "frame", 0.012)           # arm, x-prism along y
        m.post((0, y - 0.15, 2.55), (0.04, 0.04, 0.55), "frame", 0.008)               # strut
        m.box((0, y - 1.05, 2.80), (0.32, 0.22, 0.08), "lamp")                          # lamp head
        m.box((0, y - 1.05, 2.86), (0.26, 0.18, 0.04), "dark")
        m.box((0, y, 1.20), (0.12, 0.08, 0.22), "galv")                                 # junction box
    else:
        m.box((0, y, 1.55), (0.09, 0.09, 2.7), "frame")
        m.box((0, y - 0.55, 2.86), (0.07, 1.2, 0.06), "frame")
        m.box((0, y - 1.05, 2.80), (0.32, 0.22, 0.08), "lamp")
    return m


def lamp_lens():
    """The glowing lens under the lamp head (emissive material)."""
    m = Mesh()
    m.quad([(-0.13, AXIS + 1.95 - 1.15, 2.755), (0.13, AXIS + 1.95 - 1.15, 2.755),
            (0.13, AXIS + 1.95 - 0.95, 2.755), (-0.13, AXIS + 1.95 - 0.95, 2.755)], "lamp", np.array((0, 0, -1.0)))
    return m


def to_msh(mesh):
    pools = {n: [] for n in tf3mesh.ORDER_POOL}
    indices = {n: [] for n in tf3mesh.ORDER_POOL}
    seen = {n: {} for n in tf3mesh.ORDER_POOL}

    def add(name, value):
        key = tuple(round(float(v), 5) for v in value)
        if key not in seen[name]:
            seen[name][key] = len(seen[name])
            pools[name].extend(key)
        indices[name].append(seen[name][key])

    for pos, uv, normal, tangent in mesh.tris:
        normals = normal if np.ndim(normal) == 2 else [normal] * 3
        for i in range(3):
            add("position", pos[i])
            add("uv0", uv[i])
            add("normal", normals[i])
            add("tangent", tangent)
    return tf3mesh.write(pools, indices)


# ------------------------------------------------------------------ textures
def _noise(rng, scale_x, scale_y, period=SIZE):
    """Value noise that repeats every `period` rows (tiled before resizing, so the wrap is seamless)."""
    small = rng.random((max(1, period // scale_y), COLW // scale_x))
    big = Image.fromarray((np.tile(small, (3, 1)) * 255).astype(np.uint8)).resize((COLW, 3 * period), Image.BILINEAR)
    one = np.array(big)[period:2 * period] / 255.0 - 0.5
    return np.tile(one, (SIZE // period, 1))


def textures():
    """2K PBR atlas, one full-height column per kind. Rows run along a face's long edge (4 m per atlas height)."""
    rng = np.random.default_rng(7)
    base = {  # sRGB colour, metal, gloss
        "frame": ((52, 98, 82), 0.25, 0.45), "galv": ((150, 155, 160), 0.80, 0.50),
        "rubber": ((44, 44, 46), 0.00, 0.22), "roller": ((118, 121, 126), 0.85, 0.55),
        "orange": ((228, 118, 30), 0.10, 0.50), "concrete": ((150, 146, 136), 0.00, 0.15),
        "grate": ((108, 112, 116), 0.75, 0.35), "dark": ((14, 14, 15), 0.00, 0.10),
        "tier_light": ((52, 168, 84), 0.10, 0.52), "tier_std": ((52, 108, 214), 0.10, 0.52),
        "tier_high": ((206, 50, 42), 0.10, 0.52),
        "cladding": ((178, 184, 188), 0.55, 0.45), "glass": ((34, 46, 56), 0.10, 0.92),
        "warning": ((232, 186, 28), 0.05, 0.45), "belt": ((40, 40, 42), 0.00, 0.30),
        "lamp": ((206, 206, 198), 0.30, 0.60),
    }
    rows = np.arange(SIZE)[:, None] * np.ones((1, COLW))           # along the long edge, 512 px per metre
    cols = np.ones((SIZE, 1)) * np.arange(COLW)[None, :]           # across, about 208 px per metre
    alb = np.zeros((SIZE, SIZE, 3))
    mga = np.zeros((SIZE, SIZE, 3))
    height = np.zeros((SIZE, SIZE))
    painted = ("frame", "orange", "tier_light", "tier_std", "tier_high", "lamp")
    for i, kind in enumerate(KINDS):
        colour, metal, gloss = base[kind]
        span = slice(i * COLW, (i + 1) * COLW)
        per = PERIOD if kind in PERIODIC else SIZE
        noise = lambda r, sx, sy: _noise(r, sx, sy, per)
        coarse, mid, fine = noise(rng, 24, 48), noise(rng, 6, 10), noise(rng, 2, 2)
        a = np.array(colour, float)[None, None, :] * (1 + coarse * 0.18 + mid * 0.08 + fine * 0.10)[:, :, None]
        m = np.full((SIZE, COLW), metal)
        g = np.clip(gloss + coarse * 0.12, 0, 1)
        h = fine * 0.12
        if kind in painted:                                           # chipped paint: primer grey, then bare rusty steel
            chips = np.clip((noise(rng, 3, 5) + noise(rng, 1, 1) * 0.6 - 0.36) * 9, 0, 1)
            a = a * (1 - chips[:, :, None]) + np.array((118, 112, 104))[None, None, :] * chips[:, :, None]
            g = g * (1 - chips * 0.5)
            h = h - chips * 0.25
        if kind in ("frame", "galv", "roller", "grate", "cladding"):  # rust and grime patches
            rust = np.clip((noise(rng, 10, 16) + noise(rng, 2, 3) * 0.6 - 0.30) * 4, 0, 1)
            a = a * (1 - rust[:, :, None] * 0.85) + np.array((112, 66, 40))[None, None, :] * rust[:, :, None] * 0.85
            m = m * (1 - rust)
            g = g * (1 - rust) + 0.18 * rust
            h = h + rust * 0.15
        if kind == "galv":                                            # zinc spangle
            spangle = noise(rng, 5, 12)
            a = a * (1 + spangle[:, :, None] * 0.25)
        if kind == "roller":                                          # turned bands round the tube
            a = a * (1 + 0.06 * np.sin(cols * 0.9))[:, :, None]
        if kind == "rubber":                                          # wear streaks along the strand
            a = a * (1 + noise(rng, 4, 256)[:, :, None] * 0.5)
        if kind == "belt":                                            # carrying belt: wear lanes, splices every metre
            lanes = noise(rng, 6, 512) * 0.5
            splice = (rows % 512 < 6).astype(float)
            dust = np.clip(1 - np.abs(cols / COLW - 0.5) * 3.2, 0, 1) * 0.25
            a = a * (1 + lanes[:, :, None])
            a = a * (1 - dust[:, :, None]) + np.array((92, 80, 66))[None, None, :] * dust[:, :, None]
            a = a * (1 + splice[:, :, None] * 0.9)
            h = h + splice * 0.4 + lanes * 0.1
        if kind == "concrete":                                        # aggregate, formwork joints every 1.2 m, stains
            speck = (rng.random((SIZE, COLW)) > 0.985).astype(float)
            joint = (rows % 614 < 4).astype(float)
            stain = np.clip(noise(rng, 12, 6) * 3, 0, 1)
            a = a * (1 - speck[:, :, None] * 0.25) * (1 - joint[:, :, None] * 0.35) * (1 - stain[:, :, None] * 0.25)
            h = h - joint * 0.5 + speck * 0.2
        if kind == "grate":                                           # open slots
            slot = (rows % 32 < 13).astype(float)
            a = a * (1 - slot[:, :, None] * 0.7)
            h = h - slot * 0.5
        if kind == "cladding":                                        # trapezoidal ribs every 0.2 m
            rib = (np.abs(((rows % 102) / 102.0) - 0.5) < 0.12).astype(float)
            h = h + rib * 0.8
            a = a * (1 + rib[:, :, None] * 0.06)
            streak = np.clip(noise(rng, 32, 2) * 2.5, 0, 1)            # rain streaks
            a = a * (1 - streak[:, :, None] * 0.2)
        if kind == "glass":                                           # mullions every 1.5 m, reflections
            mull = (rows % 768 < 14).astype(float)
            a = a * (1 + noise(rng, 16, 64)[:, :, None] * 0.6)
            a = a * (1 - mull[:, :, None]) + np.array((60, 64, 66))[None, None, :] * mull[:, :, None]
            m = np.where(mull > 0, 0.7, m)
            g = np.where(mull > 0, 0.4, g)
            h = h + mull * 0.4
        if kind == "warning":                                         # diagonal yellow/black hazard stripes
            band = ((rows + cols * 2.46) % 128 < 64).astype(float)
            a = a * band[:, :, None] + np.array((22, 22, 22))[None, None, :] * (1 - band)[:, :, None]
        alb[:, span] = a
        ao = np.clip(1 + np.minimum(h, 0) * 0.8, 0.4, 1)
        mga[:, span] = np.dstack((m * 255, g * 255, ao * 255))
        height[:, span] = h
    dx = np.gradient(height, axis=1) * 3.0
    dy = np.gradient(height, axis=0) * 3.0
    n = np.dstack((-dx, -dy, np.ones_like(dx)))
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    nrm = (n * 0.5 + 0.5) * 255
    clip = lambda x: Image.fromarray(np.clip(x, 0, 255).astype(np.uint8), "RGB")
    return clip(alb), clip(mga), clip(nrm)


def light_texture():
    """Warm white for the emissive lamps (one colour, the mesh UVs do not matter). The game halves it and rejects 8x8, so keep it at 64."""
    return Image.new("RGB", (64, 64), (255, 226, 170))


LAMP_MDL = """function data()
return {
	boundingInfo = { bbMax = { 0.2, %(ymax).3f, 2.95, }, bbMin = { -0.2, %(ymin).3f, 0.19, }, },
	collider = { params = { }, type = "NONE", },
	lods = {
		{
			node = {
				children = {
					{ materials = { "mat/longhaul_steel.mtl", }, mesh = "msh/belt_lamp_lod0.msh", name = "mast", transf = %(ident)s, },
					{ materials = { "mat/longhaul_lights.mtl", }, mesh = "msh/belt_lamp_lens_lod0.msh", name = "lens", transf = %(ident)s, },
				},
				name = "RootNode",
				transf = %(ident)s,
			},
			visibleFrom = 0,
			visibleTo = 200,
		},
		{
			node = {
				children = {
					{ materials = { "mat/longhaul_steel.mtl", }, mesh = "msh/belt_lamp_lod1.msh", name = "mast", transf = %(ident)s, },
					{ materials = { "mat/longhaul_lights.mtl", }, mesh = "msh/belt_lamp_lens_lod0.msh", name = "lens", transf = %(ident)s, },
				},
				name = "RootNode",
				transf = %(ident)s,
			},
			visibleFrom = 200,
			visibleTo = 1000,
		},
	},
	metadata = {
		lightSourceList = {
			lights = {
				{
					angleMax = 60,
					angleMin = 0,
					color = { 0.878431, 0.698206, 0.384098, },
					fromTime = 17.5,
					invertMask = true,
					lightId = "",
					mask = 0,
					meshId = "",
					mode = "LIGHT",
					radius = 9,
					strength = 1,
					toTime = 6.5,
					transf = { 0, 0, -1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, %(light_y).3f, 2.74, 1, },
					type = "SPOT",
					visibleFrom = -1,
					visibleTo = -1,
				},
			},
		},
	},
	version = 2,
}
end
"""


LIGHT_MTL = """function data()
return {
	__version = "",
	order = 0,
	params = {
		emissive_scale = {
			fragmentProperties = {
				{ emissiveScale = { 12, 12, 12, }, },
			},
		},
		light_receiver = {
			fragmentProperties = {
				{ isLegacyMaterial = false, lightMask = 2, },
			},
		},
		map_emissive = {
			fragmentSamplers = {
				emissiveTex = { fileName = "tex/longhaul_light.dds", type = "TWOD", },
			},
		},
		polygon_offset = {
			fragmentProperties = {
				{ factor = -1, units = -5, },
			},
		},
	},
	type = "EMISSIVE",
}
end
"""


def write_dds(path, image, pixel_format, fourcc):
    """Block-compressed DDS with a full mip chain (Pillow encodes each level, the header is written here)."""
    levels, im = [], image
    while True:
        buf = io.BytesIO()
        im.save(buf, "DDS", pixel_format=pixel_format)
        raw = buf.getvalue()
        header = 148 if raw[84:88] == b"DX10" else 128
        levels.append(raw[header:])
        if im.size == (1, 1):
            break
        im = im.resize((max(1, im.width // 2), max(1, im.height // 2)), Image.BOX)
    head = struct.pack("<4s7I44x", b"DDS ", 124, 0x000A1007, image.height, image.width, len(levels[0]), 1, len(levels))
    head += struct.pack("<II4s5I", 32, 0x4, fourcc, 0, 0, 0, 0, 0)
    head += struct.pack("<5I", 0x401008, 0, 0, 0, 0)
    assert len(head) == 128
    path.write_bytes(head + b"".join(levels))
    return len(levels)


MTL = """function data()
return {
	__version = "",
	order = 0,
	params = {
		light_receiver = {
			fragmentProperties = {
				{ isLegacyMaterial = false, lightMask = 2, },
			},
		},
		map_albedo = {
			fragmentSamplers = {
				albedoTex = { fileName = "tex/longhaul_alb.dds", type = "TWOD", wrapS = "REPEAT", wrapT = "REPEAT", },
			},
		},
		map_metal_gloss_ao = {
			fragmentSamplers = {
				metalGlossAoTex = { fileName = "tex/longhaul_mga.dds", type = "TWOD", wrapS = "REPEAT", wrapT = "REPEAT", },
			},
		},
		map_normal = {
			fragmentSamplers = {
				normalTex = { fileName = "tex/longhaul_nrm.dds", redGreen = true, type = "TWOD", wrapS = "REPEAT", wrapT = "REPEAT", },
			},
		},
		texcoord_scale = {
			fragmentProperties = {
				{ texCoordScale = 1, },
			},
		},
	},
	type = "PHYSICAL_NRML_MAP",
}
end
"""

IDENT = "{ 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, }"


LODS = ((0, 150), (150, 500), (500, 1500))


def mdl(lo, hi, stem="belt_module"):
    vec = lambda v: "{ %.3f, %.3f, %.3f, }" % tuple(v)
    lods = "".join("""
		{
			node = {
				children = {
					{
						materials = { "mat/longhaul_steel.mtl", },
						mesh = "msh/%s_lod%d.msh",
						name = "%s",
						transf = %s,
					},
				},
				name = "RootNode",
				transf = %s,
			},
			visibleFrom = %d,
			visibleTo = %d,
		},""" % (stem, i, stem, IDENT, IDENT, a, b) for i, (a, b) in enumerate(LODS))
    return """function data()
return {
	boundingInfo = {
		bbMax = %s,
		bbMin = %s,
	},
	collider = { params = { }, type = "NONE", },
	lods = {%s
	},
	metadata = { },
	version = 2,
}
end
""" % (vec(hi), vec(lo), lods)


def main():
    for d in ("msh", "mat/tex"):
        (ROOT / d).mkdir(parents=True, exist_ok=True)
    for stem, build in (("belt_module", belt_module), ("belt_stand", belt_stand)):
        pts_all = []
        for lod in range(len(LODS)):
            mesh = build(lod)
            text, blob = to_msh(mesh)
            (ROOT / "msh" / ("%s_lod%d.msh" % (stem, lod))).write_text(text, newline="\n")
            (ROOT / "msh" / ("%s_lod%d.msh.blob" % (stem, lod))).write_bytes(blob)
            pts_all.append(np.array([p for tri in mesh.tris for p in tri[0]]))
            print(stem, "lod", lod, "triangles", len(mesh.tris))
        pts = np.concatenate(pts_all)
        (ROOT / (stem + ".mdl")).write_text(mdl(pts.min(axis=0), pts.max(axis=0), stem), newline="\n")
    (ROOT / "mat" / "longhaul_steel.mtl").write_text(MTL, newline="\n")
    (ROOT / "mat" / "longhaul_lights.mtl").write_text(LIGHT_MTL, newline="\n")
    for lod in (0, 1):
        text, blob = to_msh(lamp_mast(lod))
        (ROOT / "msh" / ("belt_lamp_lod%d.msh" % lod)).write_text(text, newline="\n")
        (ROOT / "msh" / ("belt_lamp_lod%d.msh.blob" % lod)).write_bytes(blob)
    text, blob = to_msh(lamp_lens())
    (ROOT / "msh" / "belt_lamp_lens_lod0.msh").write_text(text, newline="\n")
    (ROOT / "msh" / "belt_lamp_lens_lod0.msh.blob").write_bytes(blob)
    (ROOT / "belt_lamp.mdl").write_text(LAMP_MDL % dict(ymin=AXIS + 1.95 - 1.25, ymax=AXIS + 2.08, ident=IDENT,
                                                        light_y=AXIS + 1.95 - 1.05), newline="\n")
    alb, mga, nrm = textures()
    tex = ROOT / "mat" / "tex"
    write_dds(tex / "longhaul_alb.dds", alb, "DXT1", b"DXT1")
    write_dds(tex / "longhaul_mga.dds", mga, "DXT1", b"DXT1")
    mips = write_dds(tex / "longhaul_nrm.dds", nrm, "BC5", b"BC5U")
    write_dds(tex / "longhaul_light.dds", light_texture(), "DXT1", b"DXT1")
    alb.resize((1024, 1024)).save(ROOT.parent.parent / "tools" / "_atlas_preview.png")
    print("atlas", SIZE, "mips", mips, "bounds", np.round(pts.min(axis=0), 2).tolist(), np.round(pts.max(axis=0), 2).tolist())


if __name__ == "__main__":
    main()
