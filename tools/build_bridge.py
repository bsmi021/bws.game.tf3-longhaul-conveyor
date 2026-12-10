"""Longhaul Steel Trestle: the bridge type for elevated Longhaul belts.

Writes content/longhaul/bridge/: the bridge type, its update script, and the models it places.
  - deck span: 4 m of plate girder deck under the belt, a skinned mesh with three bones (start, mid, end) so it
    follows the line through curves, as base bridge railings do. The belt itself is the street asset
    (longhaul.street.lua, placeOnBridge = true), so it looks the same on the ground and on every bridge type.
  - bent (pillar): concrete footing + foot, a 3 m leg piece stretched to fit, head with the cap beam under the girders.
  - abutment: 1 m concrete wall pieces stretched to end under the girders.
Frames (as the old acls bridge and base bridgeutil2): deck x along the bridge, z = 0 at line level;
pillar and abutment z = 0 at the foot, the model ids placed by longhaul_trestle.script.lua.

Skinned mesh format, decoded from base trestle and acls spans: an extra 4-component vertex pool 'jointWeights',
each component = 1-based bone child index + weight (weight kept below 1), with its own index list.
"""
import array

import numpy as np

import build_module as bm
import tf3mesh

DIR = bm.ROOT / "bridge"
SPAN = 4.0
GIRDER_Y = 1.55          # main girders under the belt frame legs (belt legs at +-1.62 from the asset axis)
DECK_HALF = 2.30         # deck plate and edge channels, clear of the belt's edge posts at +-1.95
DEPTH = 1.05             # line level to girder bottom flange
HEAD = 1.60              # head piece: column tops + cap beam, below the girders
FOOT = 0.60
LEG = 3.00
DECK_LODS = ((0, 250), (250, 1500))
BENT_LODS = ((0, 300), (300, 1500))
BONES = ("lh_deck_bone_start", "lh_deck_bone_mid", "lh_deck_bone_end")


# ------------------------------------------------------------------ geometry
def i_girder(m, y, lod):
    """Plate girder along the span: flanges + web, top flange just under the deck plate."""
    zt, zb = -0.13, -DEPTH
    if lod == 0:
        m.bevel_box((SPAN / 2, y, zt - 0.015), (SPAN, 0.32, 0.03), "frame", 0.006, caps=False)   # top flange
        m.bevel_box((SPAN / 2, y, zb + 0.015), (SPAN, 0.36, 0.03), "frame", 0.006, caps=False)   # bottom flange
        m.box((SPAN / 2, y, (zt + zb) / 2), (SPAN, 0.016, zt - zb - 0.06), "frame", "xX")        # web
        for x in (0.5, 1.5, 2.5, 3.5):                                                            # web stiffeners
            for s in (-1, 1):
                m.box((x, y + s * 0.07, (zt + zb) / 2), (0.012, 0.12, zt - zb - 0.06), "frame")
    else:
        m.box((SPAN / 2, y, (zt + zb) / 2), (SPAN, 0.30, zt - zb), "frame", "xX")


def deck_span(lod=0):
    m = bm.Mesh()
    m.box((SPAN / 2, 0, -0.07), (SPAN, 2 * DECK_HALF, 0.10), "galv", "xX")                         # deck plate
    for s in (-1, 1):
        i_girder(m, s * GIRDER_Y, lod)
        # edge channel (fascia) at the deck edge, a little above the paving as a kerb
        m.bevel_box((SPAN / 2, s * (DECK_HALF - 0.06), -0.06), (SPAN, 0.12, 0.30), "frame", 0.01, caps=False)
    if lod == 0:
        # cross frame at mid span: top strut, bottom strut, X diagonals between the girders
        y0, y1 = -GIRDER_Y + 0.02, GIRDER_Y - 0.02
        m.box((SPAN / 2, 0, -0.26), (0.10, y1 - y0, 0.12), "frame", "yY")
        m.box((SPAN / 2, 0, -DEPTH + 0.12), (0.10, y1 - y0, 0.10), "frame", "yY")
        m.tube((SPAN / 2, y0, -0.32), (SPAN / 2, y1, -DEPTH + 0.17), 0.035, 6, "frame")
        m.tube((SPAN / 2, y0, -DEPTH + 0.17), (SPAN / 2, y1, -0.32), 0.035, 6, "frame")
        # lower lateral bracing: one diagonal per 4 m, alternating as the spans repeat
        m.tube((0.0, -GIRDER_Y + 0.1, -DEPTH + 0.05), (SPAN, GIRDER_Y - 0.1, -DEPTH + 0.05), 0.03, 6, "galv")
        # deck brackets from the girders out to the edge channels
        for x in (1.0, 3.0):
            for s in (-1, 1):
                m.box((x, s * (GIRDER_Y + 0.33), -0.24), (0.08, 0.50, 0.14), "frame")
        # cable tray along one girder: the belt's power and the pull-cord line
        m.box((SPAN / 2, GIRDER_Y + 0.25, -0.42), (SPAN, 0.20, 0.05), "galv", "xX")
    return m


def bent_foot(lod=0):
    m = bm.Mesh()
    for s in (-1, 1):
        y = s * GIRDER_Y
        m.post((0, y, -0.15), (0.90, 0.90, 0.70), "concrete", 0.04)          # footing, sunk into the ground
        if lod == 0:
            m.box((0, y, 0.21), (0.48, 0.48, 0.02), "galv")                    # base plate
            for bx in (-0.17, 0.17):
                for by in (-0.17, 0.17):
                    m.tube((bx, y + by, 0.22), (bx, y + by, 0.27), 0.014, 6, "dark")   # anchor bolts
        m.post((0, y, (0.20 + FOOT) / 2), (0.30, 0.30, FOOT - 0.20), "frame", 0.012)    # column stub
    return m


def bent_leg(lod=0):
    """3 m of the bent, stretched to fill: two columns, a strut at the top, X bracing."""
    m = bm.Mesh()
    for s in (-1, 1):
        m.post((0, s * GIRDER_Y, LEG / 2), (0.30, 0.30, LEG), "frame", 0.012)
    if lod == 0:
        m.box((0, 0, LEG - 0.08), (0.14, 2 * GIRDER_Y - 0.30, 0.16), "frame", "yY")     # strut
        y0, y1 = -GIRDER_Y + 0.15, GIRDER_Y - 0.15
        m.tube((0, y0, 0.15), (0, y1, LEG - 0.20), 0.035, 6, "galv")
        m.tube((0, y1, 0.15), (0, y0, LEG - 0.20), 0.035, 6, "galv")
    return m


def bent_head(lod=0):
    """Top of the bent (z = 0 at line level): column tops, cap beam, bearings under the girders."""
    m = bm.Mesh()
    zc = -DEPTH - 0.02                     # cap beam top: under the bearings
    for s in (-1, 1):
        y = s * GIRDER_Y
        m.post((0, y, (-HEAD + zc - 0.40) / 2), (0.30, 0.30, zc - 0.40 + HEAD), "frame", 0.012)
        m.box((0, y, -DEPTH - 0.01), (0.40, 0.42, 0.02), "galv")              # bearing plate
    m.bevel_box((0, 0, zc - 0.20), (0.40, 2 * DECK_HALF - 0.4, 0.40), "frame", 0.015)  # cap beam (along y)
    if lod == 0:
        for s in (-1, 1):                  # knee braces from the columns to the cap beam ends
            m.tube((0, s * GIRDER_Y, zc - 0.85), (0, s * (DECK_HALF - 0.4), zc - 0.40), 0.04, 6, "frame")
    return m


def abutment(lod=0):
    """1 m of concrete bearing wall, as wide as the deck, stretched up to the girder seat."""
    m = bm.Mesh()
    m.post((0.5, 0, 0.5), (1.0, 2 * DECK_HALF + 0.3, 1.0), "concrete", 0.03)
    return m


# ------------------------------------------------------------------ writers
def weights(x):
    """Bone weights at x along the span: hat functions over start (0), mid (2), end (4)."""
    t = min(max(x / SPAN, 0.0), 1.0) * 2.0
    w = (max(0.0, 1.0 - t), 1.0 - abs(t - 1.0), max(0.0, t - 1.0))
    order = sorted(range(3), key=lambda i: -w[i])
    return [i + 1 + min(w[i], 0.999) for i in order] + [0.0]


def to_msh(mesh, skinned):
    names = tf3mesh.ORDER_POOL + (("jointWeights",) if skinned else ())
    pools = {n: [] for n in names}
    indices = {n: [] for n in names}
    seen = {n: {} for n in names}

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
            if skinned:
                add("jointWeights", weights(pos[i][0]))
    tf3mesh.COMP["jointWeights"] = 4
    return tf3mesh.write(pools, indices, names, names)


def write_mesh(name, mesh, lod, skinned=False):
    text, blob = to_msh(mesh, skinned)
    (DIR / "msh" / ("%s_lod%d.msh" % (name, lod))).write_text(text, newline="\n")
    (DIR / "msh" / ("%s_lod%d.msh.blob" % (name, lod))).write_bytes(blob)
    return np.array([p for tri in mesh.tris for p in tri[0]])


def vec(v):
    return "{ %.3f, %.3f, %.3f, }" % tuple(v)


def tr(x, y, z):
    return "{ 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, %g, %g, %g, 1, }" % (x, y, z)


def mdl_text(name, lods, skinned, pts):
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    out = []
    for i, (a, b) in enumerate(lods):
        if skinned:
            bones = "".join('\n\t\t\t\t\t\t\t{ name = "%s", transf = %s, },' % (n, tr(SPAN / 2 * k, 0, 0))
                            for k, n in enumerate(BONES))
            child = """{
						children = {%s
						},
						name = "lh_deck_rig",
						skin = "msh/%s_lod%d.msh",
						skinMaterials = { "/longhaul/mat/longhaul_steel_skin.mtl", },
						transf = %s,
					},""" % (bones, name, i, bm.IDENT)
        else:
            child = ('{ materials = { "/longhaul/mat/longhaul_steel.mtl", }, mesh = "msh/%s_lod%d.msh", name = "%s", transf = %s, },'
                     % (name, i, name, bm.IDENT))
        out.append("""
		{
			node = {
				children = {
					%s
				},
				name = "RootNode",
				transf = %s,
			},
			visibleFrom = %d,
			visibleTo = %d,
		},""" % (child, bm.IDENT, a, b))
    c, h = (lo + hi) / 2, (hi - lo) / 2
    return """function data()
return {
	-- written by tools/build_bridge.py
	boundingInfo = {
		bbMax = %s,
		bbMin = %s,
	},
	collider = {
		params = { halfExtents = %s, },
		transf = %s,
		type = "BOX",
	},
	lods = {%s
	},
	metadata = { },
	version = 2,
}
end
""" % (vec(hi), vec(lo), vec(h), tr(*c), "".join(out))


SKIN_MTL = (bm.ROOT / "mat" / "longhaul_steel.mtl")

BRIDGE = """-- Longhaul Steel Trestle: plate girder deck on steel bents, for elevated Longhaul belts. Written by tools/build_bridge.py.
-- The belt and lamps are the street's own assets (placeOnBridge), so the deck carries only the structure.
-- Not auto-selected: the street tool preselects bridges by speed limit alone, so it would turn up on ordinary roads.
function data()
return {
	description = {
		name = _("LH_BRIDGE_NAME"),
		icon = "/longhaul/bridge/longhaul_trestle.tga",
	},
	availability = {
		yearFrom = 0,
		yearTo = 0,
	},
	menuCategory = {
		categories = {
			{
				order = 2,
			},
		},
	},
	carriers = { "ROAD" },
	isAutoSelectable = false,
	speedLimit = 120.0 / 3.6,
	pillarLen = 0.5,
	noParallelStripSubdivision = true,
	pillarMinDist = 12.0,
	pillarMaxDist = 20.0,
	pillarTargetDist = 16.0,
	abutmentLen = 1.0,
	cost = 80.0,
	costFactors = { 10.0, 2.5, 1.0 },
	pillarGroundTexture = "::/terrain/materials/dirt/dirt.gtex",
	pillarGroundTextureOffset = 1.0,
	materialsToReplace = {
		streetPaving = {
			name = "::/infrastructure/street/airport/mat/airport_taxiway_small_paving.mtl",
			size = { 8.0, 8.0 },
		},
	},
	updateScript = {
		fileName = "longhaul_trestle.script@bridge.updateFn",
		params = {
			models = "bws_longhaul::/longhaul/bridge/",
			spanLength = %(span)s,
			headHeight = %(head)s,
			legHeight = %(leg)s,
			footHeight = %(foot)s,
			girderDepth = %(depth)s,
		},
	},
}
end
"""

SCRIPT = """local transf = require "::/scripts/mat4.tl"
local vec3 = require "::/scripts/vec3.tl"

-- Update function of the Longhaul Steel Trestle. Written by tools/build_bridge.py.
-- Input and output as the base bridges use them (infrastructure/bridge/bridgeutil2.lua):
--   params.pillarHeights[i]           pillar frame: z = 0 at the foot, z = height at line level, y = 0 on the axis
--   params.hasAbutment[1/2], params.abutmentHeight[1/2]
--   params.railingIntervals[i]        .length and .lanes[k].offset (deck frame: x along, z = 0 at line level)
--   result.pillarModels[i]            rows of { id, transf }; abutments follow the pillars
--   result.railingModels[i]           the same per interval
-- Pieces are whole-width models on the bridge axis, so no left / middle / right sets.

local function bentRows(p, height)
	local rows = { }
	rows[#rows + 1] = { { id = p.models .. "lh_bent_foot.mdl", transf = transf.transl(vec3.new(0.0, 0.0, 0.0)) } }
	local free = height - p.headHeight - p.footHeight
	if free > 0.05 then
		local count = math.max(1, math.floor(free / p.legHeight + 0.5))
		local scale = free / (count * p.legHeight)
		for n = 1, count do
			rows[#rows + 1] = { {
				id = p.models .. "lh_bent_leg.mdl",
				transf = transf.scaleXYZRotZTransl(vec3.new(1.0, 1.0, scale), 0.0,
					vec3.new(0.0, 0.0, p.footHeight + (n - 1) * scale * p.legHeight)),
			} }
		end
	end
	rows[#rows + 1] = { { id = p.models .. "lh_bent_head.mdl", transf = transf.transl(vec3.new(0.0, 0.0, height)) } }
	return rows
end

local function abutmentRows(p, height)
	local wall = math.max(0.2, height - p.girderDepth)
	local count = math.max(1, math.ceil(wall))
	local scale = wall / count
	local rows = { }
	for n = 1, count do
		rows[n] = { {
			id = p.models .. "lh_abutment.mdl",
			transf = transf.scaleXYZRotZTransl(vec3.new(1.0, 1.0, scale), 0.0, vec3.new(0.0, 0.0, (n - 1) * scale)),
		} }
	end
	return rows
end

local function deckRows(p, interval)
	local lanes = interval.lanes
	local centerY = #lanes % 2 == 0 and 0.5 * (lanes[#lanes / 2].offset + lanes[#lanes / 2 + 1].offset) or lanes[(#lanes + 1) / 2].offset
	local count = math.max(1, math.floor(interval.length / p.spanLength + 0.5))
	local step = interval.length / count
	local rows = { }
	for n = 1, count do
		rows[n] = { {
			id = p.models .. "lh_deck_span.mdl",
			transf = transf.scaleXYZRotZTransl(vec3.new(step / p.spanLength, 1.0, 1.0), 0.0, vec3.new((n - 1) * step, centerY, 0.0)),
		} }
	end
	return rows
end

function data()
	return {
		bridge = {
			updateFn = function(p, params)
				local result = { pillarModels = { }, railingModels = { } }
				for i = 1, #params.pillarHeights do
					table.insert(result.pillarModels, bentRows(p, params.pillarHeights[i]))
				end
				for k = 1, 2 do
					if params.hasAbutment[k] then
						table.insert(result.pillarModels, abutmentRows(p, params.abutmentHeight[k]))
					end
				end
				for i = 1, #params.railingIntervals do
					table.insert(result.railingModels, deckRows(p, params.railingIntervals[i]))
				end
				return result
			end,
		},
	}
end
"""


def main():
    (DIR / "msh").mkdir(parents=True, exist_ok=True)
    for f in (DIR / "msh").glob("*"):
        f.unlink()
    skin = SKIN_MTL.read_text(encoding="utf8").replace('"PHYSICAL_NRML_MAP"', '"SKINNING_PHYS_NRML_MAP"')
    assert "SKINNING_PHYS_NRML_MAP" in skin
    (bm.ROOT / "mat" / "longhaul_steel_skin.mtl").write_text(skin, newline="\n")
    parts = (("lh_deck_span", deck_span, DECK_LODS, True), ("lh_bent_foot", bent_foot, BENT_LODS, False),
             ("lh_bent_leg", bent_leg, BENT_LODS, False), ("lh_bent_head", bent_head, BENT_LODS, False),
             ("lh_abutment", abutment, ((0, 1500),), False))
    for name, fn, lods, skinned in parts:
        pts = [write_mesh(name, fn(i), i, skinned) for i in range(len(lods))]
        (DIR / (name + ".mdl")).write_text(mdl_text(name, lods, skinned, np.vstack(pts)), newline="\n")
        print(name, [len(fn(i).tris) for i in range(len(lods))], "tris")
    (DIR / "longhaul_trestle.bridge.lua").write_text(BRIDGE % dict(
        span=SPAN, head=HEAD, leg=LEG, foot=FOOT, depth=round(DEPTH + 0.02, 2)), newline="\n")
    (DIR / "longhaul_trestle.script.lua").write_text(SCRIPT, newline="\n")
    print("bridge written")


if __name__ == "__main__":
    main()
