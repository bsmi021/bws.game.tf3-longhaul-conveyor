"""Longhaul kit: terminal hall, conveying section (vehicle) and the terminal's menu icons.

Reuses the mesh helpers and the material of build_module.py (one material, texture atlas columns by 'kind').
"""
import struct

import numpy as np
from PIL import Image, ImageDraw

import build_module as bm
import tiers
import build_heaps

ROOT = bm.ROOT
IDENT = bm.IDENT


def write_mesh(name, mesh, lod=0):
    text, blob = bm.to_msh(mesh)
    (ROOT / "msh" / ("%s_lod%d.msh" % (name, lod))).write_text(text, newline="\n")
    (ROOT / "msh" / ("%s_lod%d.msh.blob" % (name, lod))).write_bytes(blob)
    pts = np.array([p for tri in mesh.tris for p in tri[0]])
    return pts.min(axis=0), pts.max(axis=0), len(mesh.tris)


HALL_LODS = ((0, 400), (400, 2000))


def hall(lod=0):
    """Steel-frame terminal hall: concrete plinth, ribbed cladding, window band, flat roof with parapet,
    hazard-striped gate, roof trusses and a loading chute over the stop. lod 1 keeps the outer shell only."""
    m = bm.Mesh()
    h, plinth = 4.2, 0.6
    clad = lambda c, s: m.box(c, s, "cladding")
    for x in (-6.6, 6.6):                                                   # side walls
        m.box((x, 3.225, plinth / 2), (0.32, 17.95, plinth), "concrete")
        clad((x, 3.225, (plinth + h) / 2), (0.26, 17.95, h - plinth))
    m.box((0, 12.45, plinth / 2), (13.5, 0.32, plinth), "concrete")       # back wall
    clad((0, 12.45, (plinth + h) / 2), (13.5, 0.26, h - plinth))
    for x in (-4.55, 4.55):                                                 # front piers: gate to side wall, no corner gap
        m.box((x, -5.85, plinth / 2), (4.3, 0.32, plinth), "concrete")
        clad((x, -5.85, (plinth + h) / 2), (4.3, 0.26, h - plinth))
    clad((0, -5.85, 3.7), (4.8, 0.26, 1.0))                                # lintel over the gate
    m.box((0, 3.4, h + 0.12), (14.0, 18.2, 0.24), "galv")                  # roof deck
    for x in (-6.95, 6.95):                                                 # parapet
        m.box((x, 3.4, h + 0.35), (0.14, 18.5, 0.25), "frame")
    for y in (-6.15, 12.75):
        m.box((0, y, h + 0.35), (14.0, 0.14, 0.25), "frame")
    if lod > 0:
        for x in (-6.75, 6.75):
            m.box((x, 3.4, 3.25), (0.02, 16.0, 0.7), "glass")
        return m
    for x in (-6.8, 6.8):                                                   # portal columns outside the cladding
        for y in (-5.8, -2.8, 0.2, 3.2, 6.2, 9.2, 12.2):
            m.box((x, y, h / 2), (0.22, 0.22, h + 0.1), "frame")
        m.box((x, 3.4, 3.25), (0.04, 16.0, 0.7), "glass")                  # window band
        m.box((x, 3.4, 2.85), (0.1, 16.2, 0.08), "frame")                  # sill
    for x in (-2.55, 2.55):                                                 # hazard-striped gate jambs, up to the header
        m.box((x, -5.9, 1.54), (0.3, 0.38, 3.08), "warning")
    m.box((0, -5.9, 3.15), (5.4, 0.38, 0.14), "warning")                   # header over both jambs, flush faces
    for y in (-3.0, 0.0, 3.0, 6.0, 9.0):                                    # roof trusses
        m.box((0, y, h - 0.15), (13.0, 0.18, 0.12), "frame")
        m.box((0, y, h - 0.85), (13.0, 0.18, 0.12), "frame")
        for x in (-5.0, -2.5, 0.0, 2.5, 5.0):
            m.box((x, y, h - 0.5), (0.1, 0.12, 0.7), "frame")
    # loading chute over the stop at the back of the loop: hopper on a frame, chute down to belt height
    m.box((0, 10.4, 3.2), (2.2, 1.6, 0.9), "galv")
    m.box((0, 10.4, 2.45), (0.8, 0.7, 0.6), "orange")
    for x in (-1.0, 1.0):          # hung from the roof: the stop lane runs along y = 11 under it
        for y in (9.7, 11.1):
            m.box((x, y, 3.9), (0.08, 0.08, 0.6), "frame")
    for x in (-5.4, 5.4):                                                   # gate lamp housings
        m.box((x, -6.15, 3.5), (0.5, 0.3, 0.18), "lamp")
    return m


def hall_lights():
    """Emissive parts: interior strip lights under the trusses, two lamps over the gate."""
    m = bm.Mesh()
    for y in (-3.0, 0.0, 3.0, 6.0, 9.0):
        for x in (-3.5, 3.5):
            m.box((x, y, 3.25), (2.0, 0.12, 0.05), "lamp")
    for x in (-5.4, 5.4):
        m.box((x, -6.22, 3.4), (0.42, 0.18, 0.04), "lamp")
    return m


SEC_OVERLAP = 0.06                  # each end reaches this far past the 4 m vehicle length
BODY_LEN = 4.0 + 2 * SEC_OVERLAP    # sections run back to back at 4 m: neighbours overlap, so a train reads as one belt


def seal_ends(m):
    """Cut at the overlap start and shear the ends (as the belt modules), so overlapping neighbours cross, not flicker."""
    inner = 2.0 - SEC_OVERLAP
    return bm.shear_ends(bm.split_x(m, (-inner, inner)), inner, 2 * SEC_OVERLAP)


def strip(m, profile, kind):
    """Two-sided strip along the section from a cross-section [(y, z), ...] (the belt carries load on the top side)."""
    x0, x1 = -BODY_LEN / 2, BODY_LEN / 2
    for (y0, z0), (y1, z1) in zip(profile, profile[1:]):
        pts = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)]
        up = np.array((0, -(z1 - z0), y1 - y0), float)
        if up[2] < 0:
            up = -up
        m.quad(pts, kind, up)
        m.quad([(x, y, z - 0.015) for x, y, z in pts], kind, -up)     # underside, 1.5 cm lower
    for k in (0, -1):                                                 # belt edges: close the gap
        (y, z), (ny, nz) = profile[k], profile[1 if k == 0 else -2]
        m.quad([(x0, y, z), (x1, y, z), (x1, y, z - 0.015), (x0, y, z - 0.015)], kind, np.array((0, y - ny, z - nz), float))


TAN_TROUGH = 0.7   # 35 degree troughing wings


def trough(width):
    """Cross-section numbers of a troughed belt of the given body width: centre half-width, wing edge y and z."""
    h = width / 2
    centre = 0.38 * h
    edge = h - 0.02
    return centre, edge, 1.01 + TAN_TROUGH * (edge - centre)


def bulk_body(tier_kind, width):
    """Troughed belt: flat centre, two wings tilted up, tier-coloured skirt boards; open ends (the next section overlaps)."""
    m = bm.Mesh()
    h = width / 2
    c, e, ze = trough(width)
    strip(m, [(-e, ze), (-c, 1.01), (c, 1.01), (e, ze)], "belt")
    for s in (-1, 1):
        m.box((0, s * (h - 0.005), ze + 0.03), (BODY_LEN, 0.04, 0.06), tier_kind, "z")    # edge trim (low, the heap shows)
        for x in (-1.4, 0, 1.4):                                                       # troughing idler frames
            m.tube((x, -c, 0.99), (x, c, 0.99), 0.03, 6, "roller")
            m.tube((x, s * c, 0.99), (x, s * (e - 0.03), ze - 0.04), 0.03, 6, "roller")
    m.box((0, 0, 0.92), (3.7, width / 2, 0.1), "frame")                                # keel under the belt
    return seal_ends(m)


ROLLERS = [-1.8 + i * 0.3 for i in range(13)]


def roller(width, sides=8):
    m = bm.Mesh()
    m.tube((0, -(width / 2 - 0.04), 0), (0, width / 2 - 0.04, 0), 0.04, sides, "roller")
    return m


def simplify(body, family, tier_kind, width):
    """lod 1 of a section body: same outline, no idler tubes."""
    m = bm.Mesh()
    h = width / 2
    if family == "bulk":
        c, e, ze = trough(width)
        strip(m, [(-e, ze), (-c, 1.01), (c, 1.01), (e, ze)], "belt")
        for s in (-1, 1):
            m.box((0, s * (h - 0.005), ze + 0.03), (BODY_LEN, 0.04, 0.06), tier_kind, "z")
    else:
        m.box((0, 0, 0.99), (BODY_LEN, width, 0.04), "galv")
        for s in (-1, 1):
            m.box((0, s * (h - 0.005), 1.11), (BODY_LEN, 0.05, 0.14), tier_kind, "z")
        for x in ROLLERS:
            m.tube((x, -(h - 0.04), 1.06), (x, h - 0.04, 1.06), 0.04, 4, "roller")
    m.box((0, 0, 0.92), (3.7, width / 2, 0.1), "frame")
    return seal_ends(m)


def unit_body(tier_kind, width):
    """Roller deck: closely spaced rollers between tier-coloured guide rails, on a flat frame."""
    m = bm.Mesh()
    h = width / 2
    m.box((0, 0, 0.99), (BODY_LEN, width, 0.04), "galv")                               # deck plate
    # rollers are part of the body: as extra axles (visual pass v1) they turned the sections sideways in game
    for x in ROLLERS:
        m.tube((x, -(h - 0.04), 1.06), (x, h - 0.04, 1.06), 0.04, 8, "roller")
    for s in (-1, 1):
        m.box((0, s * (h - 0.005), 1.11), (BODY_LEN, 0.05, 0.14), tier_kind, "z")       # guide rails
    m.box((0, 0, 0.92), (3.7, width / 2, 0.1), "frame")                                # keel under the deck
    return seal_ends(m)


def small_box(size, kind):
    m = bm.Mesh()
    m.box((0, 0, 0), size, kind)
    return m


def wheel():
    m = bm.Mesh()
    m.tube((0, -0.15, 0), (0, 0.15, 0), 0.1, 8, "roller")
    return m


def vec(v):
    return "{ %.3f, %.3f, %.3f, }" % tuple(v)


def tr(x, y, z):
    return "{ 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, %g, %g, %g, 1, }" % (x, y, z)


def node(name, mesh, lod=0, transf=IDENT, mat="longhaul_steel"):
    return ('{ materials = { "mat/%s.mtl", }, mesh = "msh/%s_lod%d.msh", name = "%s", transf = %s, },'
            % (mat, mesh, lod, name, transf))


SECTION_LODS = ((0, 150), (150, 1000))


def section_lods(mod, roller_mesh):
    """lods text for a section: body per lod; steering wheel g1/w1 and axle w2 in every lod (the vehicle config
    names them). Only w2 is an axle: more axles turn the section sideways in game (2026-12-09)."""
    out = []
    for lod, (a, b) in enumerate(SECTION_LODS):
        kids = [node("body", mod["body"], lod)]
        kids.append("""{
						children = {
							{
								materials = { "mat/longhaul_steel.mtl", },
								mesh = "msh/section_g1_lod0.msh",
								name = "g1",
								transf = %s,
								children = { %s },
							},
						},
						name = "g1_grp",
						transf = %s,
					},""" % (IDENT, node("w1", "section_wheel"), tr(1.2, 0, 0.9)))
        kids.append(node("w2", "section_wheel", 0, tr(-1.2, 0, 0.9)))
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
		},""" % ("\n\t\t\t\t\t".join(kids), IDENT, a, b))
    return "".join(out)


def hall_mdl(bounds):
    lo, hi = bounds
    out = []
    for lod, (a, b) in enumerate(HALL_LODS):
        kids = [node("hall", "terminal_hall", lod)]
        if lod == 0:
            kids.append(node("lights", "terminal_lights", 0, IDENT, "longhaul_lights"))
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
		},""" % ("\n\t\t\t\t\t".join(kids), IDENT, a, b))
    return HALL_MDL % (vec(hi), vec(lo), "".join(out))


HALL_MDL = """function data()
return {
	boundingInfo = { bbMax = %s, bbMin = %s, },
	collider = { params = { }, type = "NONE", },
	lods = {%s
	},
	metadata = {
		lightSourceList = {
			lights = {
				{ angleMax = 65, angleMin = 0, color = { 0.878431, 0.698206, 0.384098, }, fromTime = 17.5, invertMask = true, lightId = "", mask = 0, meshId = "", mode = "LIGHT", radius = 7, strength = 1, toTime = 6.5, transf = { 0, 0, -1, 0, 0, 1, 0, 0, 1, 0, 0, 0, -3.5, -3, 3.2, 1, }, type = "SPOT", visibleFrom = -1, visibleTo = -1, },
				{ angleMax = 65, angleMin = 0, color = { 0.878431, 0.698206, 0.384098, }, fromTime = 17.5, invertMask = true, lightId = "", mask = 0, meshId = "", mode = "LIGHT", radius = 7, strength = 1, toTime = 6.5, transf = { 0, 0, -1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 3.5, -3, 3.2, 1, }, type = "SPOT", visibleFrom = -1, visibleTo = -1, },
				{ angleMax = 65, angleMin = 0, color = { 0.878431, 0.698206, 0.384098, }, fromTime = 17.5, invertMask = true, lightId = "", mask = 0, meshId = "", mode = "LIGHT", radius = 7, strength = 1, toTime = 6.5, transf = { 0, 0, -1, 0, 0, 1, 0, 0, 1, 0, 0, 0, -3.5, 3, 3.2, 1, }, type = "SPOT", visibleFrom = -1, visibleTo = -1, },
				{ angleMax = 65, angleMin = 0, color = { 0.878431, 0.698206, 0.384098, }, fromTime = 17.5, invertMask = true, lightId = "", mask = 0, meshId = "", mode = "LIGHT", radius = 7, strength = 1, toTime = 6.5, transf = { 0, 0, -1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 3.5, 3, 3.2, 1, }, type = "SPOT", visibleFrom = -1, visibleTo = -1, },
				{ angleMax = 65, angleMin = 0, color = { 0.878431, 0.698206, 0.384098, }, fromTime = 17.5, invertMask = true, lightId = "", mask = 0, meshId = "", mode = "LIGHT", radius = 7, strength = 1, toTime = 6.5, transf = { 0, 0, -1, 0, 0, 1, 0, 0, 1, 0, 0, 0, -3.5, 9, 3.2, 1, }, type = "SPOT", visibleFrom = -1, visibleTo = -1, },
				{ angleMax = 65, angleMin = 0, color = { 0.878431, 0.698206, 0.384098, }, fromTime = 17.5, invertMask = true, lightId = "", mask = 0, meshId = "", mode = "LIGHT", radius = 7, strength = 1, toTime = 6.5, transf = { 0, 0, -1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 3.5, 9, 3.2, 1, }, type = "SPOT", visibleFrom = -1, visibleTo = -1, },
				{ angleMax = 70, angleMin = 0, color = { 0.878431, 0.698206, 0.384098, }, fromTime = 17.5, invertMask = true, lightId = "", mask = 0, meshId = "", mode = "LIGHT", radius = 10, strength = 1, toTime = 6.5, transf = { 0, 0, -1, 0, 0, 1, 0, 0, 1, 0, 0, 0, -5.4, -6.3, 3.35, 1, }, type = "SPOT", visibleFrom = -1, visibleTo = -1, },
				{ angleMax = 70, angleMin = 0, color = { 0.878431, 0.698206, 0.384098, }, fromTime = 17.5, invertMask = true, lightId = "", mask = 0, meshId = "", mode = "LIGHT", radius = 10, strength = 1, toTime = 6.5, transf = { 0, 0, -1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 5.4, -6.3, 3.35, 1, }, type = "SPOT", visibleFrom = -1, visibleTo = -1, },
			},
		},
	},
	version = 2,
}
end
"""

LOAD_CONFIG = """
						{
							cargoEntry = {
								capacity = %(capacity)s,
								cargoTypeSet = {
									cargoClassesExcluded = { },
									cargoClassesIncluded = %(classes)s,
									cargoTypesExcluded = %(excluded)s,
									cargoTypesIncluded = %(included)s,
								},
								loadIndicator = "%(indicator)s",
								seats = { },
							},
							toHide = { },
						},"""

SECTION_MDL = """function data()
return {
	boundingInfo = { bbMax = { 2.06, %(bh)s, 1.75, }, bbMin = { -2.06, -%(bh)s, 0.7, }, },
	collider = {
		params = { halfExtents = { 1.95, %(half)s, 0.3, }, },
		transf = { 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 1.15, 1, },
		type = "BOX",
	},
	lods = {%(lods)s
	},
	metadata = {
		availability = { yearFrom = %(year)s, yearTo = 0, },
		cost = { price = -1, },
		description = {
			description = %(desc)s,
			name = %(label)s,
		},
		emissions = { noise = { score = 3, }, pollution = { score = 0, }, },
		extent = { bbMax = { 2, %(half)s, 1.4, }, bbMin = { -2, -%(half)s, 0, }, },
		labelList = { labels = { }, },
		landVehicle = {
			engines = { { power = %(power)s, tractiveEffort = %(effort)s, type = "ELECTRIC", }, },
			topSpeed = %(speed)s,
			weightEmpty = %(wempty)s,
			weightMaxPayload = %(payload)s,
		},
		loadIndicator = {
			configs = {
				bay_0 = {
					cargoBay = {
						bbMax = %(bbmax)s,
						bbMin = %(bbmin)s,
						capacity = %(capacity)s,
						cargoFormats = %(formats)s,
						childId = "RootNode",
						gridSize = { },
						sizePolicy = "%(policy)s",
						type = "%(baytype)s",
					},
				},%(heapcfg)s
			},
			slots = {%(slots)s
			},
		},
		maintenance = { lifespan = 29220, runningCosts = -1, },
		roadVehicle = {
			config = {
				axles = %(axles)s,
				fakeBogies = {%(bogies)s
				},
				steeringParts = { "g1", },
				wheels = { "w1", },
			},
		},
		seatProvider = { crewModels = { }, drivingLicense = "TRUCK", renderDistance = 300, seats = { }, },
		soundConfig = { soundSet = { name = "/longhaul/sound/longhaul_section.snd", }, },
		transformatorConfig = {
			skipFromLod = 1,
			transformator = { name = "::/vehicle/shared/default_road.trf", },
		},
		transportVehicle = {
			carrier = "ROAD",
			compartments = {
				{
					loadConfigs = {%(loadconfigs)s
					},
				},
			},
			engineTransportModes = { "TRUCK", },
			filterTags = { "bws_longhaul", },
			loadSpeed = %(loadspeed)s,
			transportModes = { "TRUCK", },
		},
	},
	version = 2,
}
end
"""


def draw_icon(w, h):
    """Flat front view of the hall with three sections in the gate."""
    im = Image.new("RGB", (w, h), (24, 34, 52))
    d = ImageDraw.Draw(im)
    u = w / 240.0
    d.rectangle([0, 108 * u, w, h], fill=(52, 60, 70))
    d.rectangle([40 * u, 40 * u, 200 * u, 112 * u], fill=(150, 154, 160))
    d.rectangle([34 * u, 30 * u, 206 * u, 42 * u], fill=(96, 102, 110))
    d.rectangle([92 * u, 66 * u, 148 * u, 112 * u], fill=(20, 24, 30))
    d.rectangle([92 * u, 62 * u, 148 * u, 67 * u], fill=(236, 120, 24))
    for x0 in (100, 112, 124):
        d.rectangle([x0 * u, 92 * u, (x0 + 9) * u, 104 * u], fill=(236, 120, 24))
    return im


def write_tga(path, im, alpha):
    w, h = im.size
    im = im.convert("RGBA" if alpha else "RGB").transpose(Image.FLIP_TOP_BOTTOM)
    px = im.tobytes()
    step = 4 if alpha else 3
    out = bytearray()
    for i in range(0, len(px), step):
        out += bytes((px[i + 2], px[i + 1], px[i]))
        if alpha:
            out += px[i + 3:i + 4]
    head = struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, w, h, 32 if alpha else 24, 8 if alpha else 0)
    path.write_bytes(head + bytes(out))


def main():
    (ROOT / "terminal").mkdir(exist_ok=True)
    for lod in range(len(HALL_LODS)):
        lo_h, hi_h, n = write_mesh("terminal_hall", hall(lod), lod)
        print("hall lod", lod, n, "tris")
        if lod == 0:
            bounds = (lo_h, hi_h)
    write_mesh("terminal_lights", hall_lights())
    (ROOT / "terminal_hall.mdl").write_text(hall_mdl(bounds), newline="\n")
    write_mesh("section_g1", small_box((0.2, 0.2, 0.1), "frame"))
    write_mesh("section_wheel", wheel())
    lua_list = lambda items: "{ %s}" % "".join('"%s", ' % s for s in items)
    keep = set()
    heaps = {}
    for mod in tiers.models():
        w, h = mod["body_w"], mod["body_w"] / 2
        if mod["family"] == "bulk":
            body = bulk_body(mod["kind"], w)
            c, e, ze = trough(w)
            y = round(c + (e - c) * 0.6, 3)      # the heap stays inside the wings
            bay = dict(bbmax="{ 1.8, %s, %.3f, }" % (y, ze + 0.10), bbmin="{ -1.8, -%s, 1.04, }" % y,
                       formats='{ "RECT_7x1_8", }', policy="STRETCH", baytype="LEVEL")
        else:
            body = unit_body(mod["kind"], w)
            y = round(h - 0.05, 3)
            bay = dict(bbmax="{ 1.8, %s, 1.7, }" % y, bbmin="{ -1.8, -%s, 1.10, }" % y,
                       formats='{ "SMALL", }', policy="BEST_FIT", baytype="DISCRETE")
        heapcfg, slots = "", ""
        one = LOAD_CONFIG % dict(capacity=mod["capacity"], classes=lua_list(mod["classes"]), included="{ }",
                                 excluded=lua_list(mod["excluded_types"]), indicator="bay_0")
        loadconfigs = one
        if mod["family"] == "bulk":
            # base bulk cargo: trough heaps (heap_0); any other bulk cargo: the base LEVEL heap (bay_0)
            heapcfg, slots = build_heaps.heap_indicator(mod["width"], c, ze, mod["capacity"])
            refs = [build_heaps.cargo_ref(x) for x in build_heaps.BULK_TYPES]
            heaps[mod["width"]] = (c, ze)
            loadconfigs = LOAD_CONFIG % dict(capacity=mod["capacity"], classes="{ }", included=lua_list(refs),
                                             excluded="{ }", indicator="heap_0") + LOAD_CONFIG % dict(
                capacity=mod["capacity"], classes=lua_list(mod["classes"]), included="{ }",
                excluded=lua_list(list(mod["excluded_types"]) + refs), indicator="bay_0")
        lo, hi, n = write_mesh(mod["body"], body, 0)
        write_mesh(mod["body"], simplify(body, mod["family"], mod["kind"], w), 1)
        keep.add(mod["body"])
        roller_mesh = None
        axles = ["w2"]
        bogie = "\n\t\t\t\t\t{ { group = \"RootNode\", offset = 0, position = 0, }, },"
        lua_names = "{ %s}" % "".join('"%s", ' % s for s in axles)
        print(mod["stem"], n, "tris", np.round(lo, 2).tolist(), np.round(hi, 2).tolist())
        label = '_("LH_SEC_NAME_%s")' % mod["stem"].upper()     # one full key each, see build_strings.py
        desc = '_("LH_SEC_DESC_%s")' % mod["stem"].upper()
        (ROOT / (mod["stem"] + ".mdl")).write_text(SECTION_MDL % dict(
            bay, body=node("body", mod["body"]), ident=IDENT, front=tr(1.2, 0, 0.9), rear=tr(-1.2, 0, 0.9),
            label=label, desc=desc, year=mod["year"], lods=section_lods(mod, roller_mesh),
            axles=lua_names, heapcfg=heapcfg, slots=slots, loadconfigs=loadconfigs, bogies=bogie * len(SECTION_LODS), half=round(h, 3), bh=round(h + 0.05, 3),
            speed=mod["speed"], power=mod["power"], effort=mod["effort"], capacity=mod["capacity"],
            wempty=mod["weight_empty"], payload=mod["payload"], loadspeed=mod["load_speed"],
            ), newline="\n")
    for f in list((ROOT / "msh").glob("section_body_*")) + list((ROOT / "msh").glob("section_roller_*")):
        if f.name.split("_lod")[0] not in keep:          # meshes of an earlier matrix
            f.unlink()
    build_heaps.main(heaps)
    write_tga(ROOT / "terminal" / "longhaul_terminal@2x.tga", draw_icon(240, 150), True)
    write_tga(ROOT / "terminal" / "longhaul_terminal_preview.tga", draw_icon(720, 405), False)
    print("kit written")


if __name__ == "__main__":
    main()
