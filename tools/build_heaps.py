"""Bulk heaps that fit the Longhaul trough, shown per fill amount like the old conveyor mod (proven in game):

* content/cargos/formats/lh_heap_<width>_<stage>.cmf.lua - one cargo format per belt width and fill stage
* content/longhaul/cargo/<cargo>_<width>_<stage>.mdl     - the heap of each base bulk cargo in that format,
  drawn with the base game's own cargo material (::/cargos/shared/mat/cargo_<cargo>.mtl)
* heap_indicator(): the cargoSlots table of a Bulk section - one slot per load unit; slot k shows the smallest
  stage that holds k units, shortened along the belt so the heap volume follows the load.
Other bulk cargo (mods) falls back to the base game's LEVEL heap (bay_0 in the section).
Heap frame: x along the belt (-1.9..1.9), y across, z = 0 on the flat centre of the belt.
"""
import math
import pathlib

import numpy as np

import tf3mesh

CONTENT = pathlib.Path(__file__).resolve().parent.parent / "content"
OUT = CONTENT / "longhaul" / "cargo"
FORMATS = CONTENT / "cargos" / "formats"
BULK_TYPES = ("cement", "clay", "coal", "fertilizer", "grain", "iron_ore", "sand", "sawdust", "stone")
STAGES = (("low", 0.35), ("mid", 0.60), ("high", 0.85), ("full", 1.00))
LENGTH = 3.8
TAN = 0.7                      # troughing wing slope, as build_kit.TAN_TROUGH
UV_PER_M = 1.75                # texture density of the old mod's trough heaps (same base cargo materials)
LODS = ((0, 150, 14, 8), (150, 500, 7, 2), (500, 1000, 4, 1))   # from, to, samples across, segments along


def cargo_ref(t):
    return "::/cargos/%s/%s.cargo" % (t, t)


def tag(width, stage):
    return "LH_HEAP_%s_%s" % (width.upper(), stage.upper())


class Shape:
    """Cross-section of the heap at fill fraction f of a trough (c centre half-width, ze wing edge height)."""

    def __init__(self, c, ze, f):
        self.c = c
        self.zf = f * (ze - 1.01)                         # free surface height at the wings
        self.hw = c + self.zf / TAN                       # where it meets the wings
        self.mound = (0.06 + 0.22 * f) * self.hw           # surcharge (angle of repose) above the edges

    def top(self, y):
        return self.zf + self.mound * (1 - (y / self.hw) ** 2)

    def bottom(self, y):
        return max(0.0, (abs(y) - self.c) * TAN)

    def area(self):
        ys = np.linspace(-self.hw, self.hw, 401)
        return float(np.trapezoid([self.top(y) - self.bottom(y) for y in ys], ys))

    def height(self):
        return self.zf + self.mound


def bump(x, y):
    """Small lumps along the heap so it does not read as an extrusion (zero at the ends and edges)."""
    return 0.035 * math.sin(x * 2.3 + 0.7) * math.cos(y * 5.1) + 0.02 * math.sin(x * 5.9 + y * 3.3)


def heap_mesh(shape, samples, segments):
    """Top surface (smooth normals, edges sunk 1 cm into the wings) and two square end caps."""
    tris = []
    edge = shape.hw + 0.02
    ys = np.linspace(-edge, edge, samples)
    xs = np.linspace(-LENGTH / 2, LENGTH / 2, segments + 1)
    lump = 1.0 if segments > 2 else 0.0

    def z_top(x, y):
        fade = min(1.0, (LENGTH / 2 - abs(x)) / 0.4) * max(0.0, 1 - (y / shape.hw) ** 2)
        return shape.top(y) + lump * bump(x, y) * shape.mound * 2.0 * fade

    grid = np.array([[(x, y, z_top(x, y)) for y in ys] for x in xs])
    norms = np.zeros_like(grid)
    for i in range(len(xs)):
        for j in range(len(ys)):
            dx = grid[min(i + 1, len(xs) - 1), j] - grid[max(i - 1, 0), j]
            dy = grid[i, min(j + 1, len(ys) - 1)] - grid[i, max(j - 1, 0)]
            n = np.cross(dx, dy)
            norms[i, j] = n / np.linalg.norm(n) * (1 if n[2] > 0 else -1)
    uv = lambda p: (p[0] * UV_PER_M, p[1] * UV_PER_M)
    tan = (1.0, 0.0, 0.0, 1.0)
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            a, b, c, d = (i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)
            for t in ((a, b, c), (a, c, d)):
                tris.append(([grid[k] for k in t], [uv(grid[k]) for k in t], [norms[k] for k in t], tan))
    for i, sign in ((0, -1.0), (len(xs) - 1, 1.0)):             # end caps, down to the belt
        n = np.array((sign, 0.0, 0.0))
        for j in range(len(ys) - 1):
            y0, y1 = ys[j], ys[j + 1]
            p = [grid[i, j], grid[i, j + 1],
                 np.array((grid[i, j + 1][0], y1, min(shape.bottom(y1), grid[i, j + 1][2]))),
                 np.array((grid[i, j][0], y0, min(shape.bottom(y0), grid[i, j][2])))]
            for t in ((0, 1, 2), (0, 2, 3)):
                q = [p[k] for k in t]
                if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), n) < 0:
                    q = [q[0], q[2], q[1]]
                tris.append((q, [(pt[1] * UV_PER_M, pt[2] * UV_PER_M) for pt in q], [n] * 3, (0.0, 1.0, 0.0, 1.0)))
    return tris


def to_msh(tris):
    pools = {n: [] for n in tf3mesh.ORDER_POOL}
    indices = {n: [] for n in tf3mesh.ORDER_POOL}
    seen = {n: {} for n in tf3mesh.ORDER_POOL}

    def add(name, value):
        key = tuple(round(float(v), 5) for v in value)
        if key not in seen[name]:
            seen[name][key] = len(seen[name])
            pools[name].extend(key)
        indices[name].append(seen[name][key])

    for pos, uv, nrm, tangent in tris:
        for k in range(3):
            add("position", pos[k])
            add("uv0", uv[k])
            add("normal", nrm[k])
            add("tangent", tangent)
    return tf3mesh.write(pools, indices)


IDENT = "{ 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, }"


def heap_mdl(cargo, width, stage, hw, height):
    lods = "".join("""
		{
			node = {
				children = {
					{
						materials = { "::/cargos/shared/mat/cargo_%s.mtl", },
						mesh = "msh/heap_%s_%s_lod%d.msh",
						name = "heap",
						transf = %s,
					},
				},
				name = "RootNode",
				transf = %s,
			},
			visibleFrom = %d,
			visibleTo = %d,
		},""" % (cargo, width, stage, i, IDENT, IDENT, a, b) for i, (a, b, _, _) in enumerate(LODS))
    return """-- %s heap on a Longhaul %s trough, fill stage %s. Written by tools/build_heaps.py.
function data()
return {
	boundingInfo = { bbMax = { %.3f, %.3f, %.3f, }, bbMin = { %.3f, %.3f, 0, }, },
	collider = { params = { }, type = "NONE", },
	lods = {%s
	},
	metadata = {
		cargoModel = {
			cargoTypeSet = {
				cargoClassesExcluded = { },
				cargoClassesIncluded = { },
				cargoTypesExcluded = { },
				cargoTypesIncluded = { "%s", },
			},
			formats = { "%s", },
		},
		categoryList = { categories = { }, },
	},
	version = 2,
}
end
""" % (cargo, width.upper(), stage, LENGTH / 2, hw + 0.02, height + 0.05, -LENGTH / 2, -hw - 0.02, lods,
       cargo_ref(cargo), tag(width, stage))


def shapes(c, ze):
    return [(stage, Shape(c, ze, f)) for stage, f in STAGES]


def heap_indicator(width, c, ze, capacity):
    """(configs text for 'heap_0', slots text) of a Bulk section of this width and capacity."""
    st = shapes(c, ze)
    full = st[-1][1].area()
    slots, confs = [], ["{ }"]
    for k in range(1, capacity + 1):
        need = full * k / capacity
        stage, shape = next((s, sh) for s, sh in st if sh.area() >= need - 1e-9)
        scale = need / shape.area()
        slots.append("""
			{
				group = "body",
				models = { "#%s", },
				randomId = 0,
				transf = { %.6f, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 1.006, 1, },
			},""" % (tag(width, stage), scale))
        confs.append("{ %d, }" % (k - 1))
    cfg = """
				heap_0 = {
					cargoSlots = {
						capacity = %d,
						configurations = {
							{ %s, },
						},
					},
				},""" % (capacity, ", ".join(confs))
    return cfg, "".join(slots)


def main(widths):
    """widths: {width key: (c, ze)} from build_kit.trough."""
    (OUT / "msh").mkdir(parents=True, exist_ok=True)
    FORMATS.mkdir(parents=True, exist_ok=True)
    for f in list(OUT.glob("*.mdl")) + list((OUT / "msh").glob("*")) + list(FORMATS.glob("lh_heap_*")):
        f.unlink()
    n = 0
    for width, (c, ze) in widths.items():
        for stage, shape in shapes(c, ze):
            for lod, (_, _, samples, segments) in enumerate(LODS):
                text, blob = to_msh(heap_mesh(shape, samples, segments))
                (OUT / "msh" / ("heap_%s_%s_lod%d.msh" % (width, stage, lod))).write_text(text, newline="\n")
                (OUT / "msh" / ("heap_%s_%s_lod%d.msh.blob" % (width, stage, lod))).write_bytes(blob)
            (FORMATS / ("lh_heap_%s_%s.cmf.lua" % (width, stage))).write_text(
                "-- Longhaul trough heap, %s belt, %s stage. Written by tools/build_heaps.py.\nfunction data()\n"
                "\treturn {\n\t\ttag = \"%s\",\n\t\tsize = { %.3f, %.3f, %.3f },\n\t}\nend\n"
                % (width.upper(), stage, tag(width, stage), LENGTH, 2 * shape.hw, shape.height()), newline="\n")
            for cargo in BULK_TYPES:
                (OUT / ("%s_%s_%s.mdl" % (cargo, width, stage))).write_text(
                    heap_mdl(cargo, width, stage, shape.hw, shape.height()), newline="\n")
                n += 1
            print("heap", width, stage, "half-width %.3f height %.3f area %.4f" % (shape.hw, shape.height(), shape.area()))
    print("heap models", n)
