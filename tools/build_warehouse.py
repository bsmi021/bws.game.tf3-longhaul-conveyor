"""Longhaul warehouses: one per cargo family (tiers.WAREHOUSES), native game warehouses in our own buildings.

Writes msh/warehouse_*, warehouse_*.mdl, warehouse/*.con.lua and the bay table between the "Generated" marks of the
otherwise hand-written warehouse/longhaul_warehouse.script.lua (script params stay flat, as in every base construction); the icons come from make_warehouse_icons.py.
Same frame as the script: metres, open front towards -y.

Bulk: three concrete bunkers under a conveyor gantry. The heap is the base game's BUNKER_11x21 cargo format, which exists for
every base bulk cargo. Unit: four racks; the cargo stands on the base game's invisible stock lanes, as in its own warehouses.
"""
import build_kit as kit
import build_module as bm
import tiers

ROOT = kit.ROOT
LODS = ((0, 400), (400, 2000))
WALL_Y0, WALL_Y1 = -9.9, 13.6            # bay depth
BULK_PITCH, BULK_Y = 12.4, 0.6           # bay spacing along x; bay origin
UNIT_PITCH, DECK_Z = 9.3, 1.1
LANE_STARTS = (12.6, 1.4)                # each stock lane runs 10 m towards the front from here
STOCK_LANE = "::/industries/shared/stock_lane_1.mdl"


def bay_x(family):
    count, pitch = (3, BULK_PITCH) if family == "bulk" else (4, UNIT_PITCH)
    return [round((i - (count - 1) / 2) * pitch, 3) for i in range(count)]


def lamp_positions(family):
    """Hanging lamps: under the gantry (bulk) or under the front edge of the canopy (unit)."""
    return [(x, 1.0, 7.3) if family == "bulk" else (x, 1.6, 5.15) for x in bay_x(family)]


def bulk_shell(lod=0):
    """Sloped concrete bunker walls (high at the back, where the heap is) and a belt gantry that feeds the bays."""
    m = bm.Mesh()
    for i in range(4):                                                      # bay walls, cap rail on top
        x = (i - 1.5) * BULK_PITCH
        profile = [(WALL_Y0, 0), (WALL_Y1, 0), (WALL_Y1, 5.0), (6.0, 5.0), (WALL_Y0, 1.6)]
        m.prism(x - 0.15, x + 0.15, profile, "concrete", caps=False)
        for s in (-1, 1):                    # sides as quads: a prism's cap triangles this large run off the atlas column
            for y0, z0, y1, z1 in ((WALL_Y0, 1.6, 6.0, 5.0), (6.0, 5.0, WALL_Y1, 5.0)):
                m.quad([(x + s * 0.15, y0, 0), (x + s * 0.15, y1, 0), (x + s * 0.15, y1, z1), (x + s * 0.15, y0, z0)],
                       "concrete", (s, 0, 0))
    m.box((0, WALL_Y1 + 0.15, 2.6), (3 * BULK_PITCH + 0.3, 0.3, 5.2), "concrete")
    # gantry: posts on the walls' line, two girders, belt between them
    for i in range(4):
        x = (i - 1.5) * BULK_PITCH
        for y in (3.0, 6.2):
            m.box((x, y, 4.1), (0.28, 0.28, 8.2), "frame")
    for y in (3.0, 6.2):
        m.box((0, y, 8.05), (3 * BULK_PITCH + 1.0, 0.24, 0.5), "frame")
    m.box((0, 4.6, 8.35), (3 * BULK_PITCH + 1.0, 1.6, 0.12), "belt")
    if lod:
        return m
    for i in range(4):
        x = (i - 1.5) * BULK_PITCH
        m.box((x, WALL_Y0 - 0.04, 0.8), (0.42, 0.14, 1.6), "warning")          # bumper on each wall end
        m.box((x, 4.6, 7.7), (0.2, 3.0, 0.2), "frame")                         # cross beam
        for y in (-6.5, 9.8):                                                 # buttress
            m.box((x, y, 0.45), (0.6, 0.6, 0.9), "concrete")
    m.box((0, WALL_Y1 + 0.15, 5.25), (3 * BULK_PITCH + 0.5, 0.42, 0.12), "galv")
    for x in range(-18, 19, 2):                                              # idlers under the belt
        m.tube((x, 3.85, 8.24), (x, 5.35, 8.24), 0.06, 6, "roller")
    for y in (3.75, 5.45):                                                   # skirt boards
        m.box((0, y, 8.5), (3 * BULK_PITCH + 1.0, 0.06, 0.3), "tier_std")
    for x in bay_x("bulk"):                                                  # tripper chute over each bay
        m.box((x, 4.6, 7.75), (1.6, 1.4, 0.8), "galv")
        m.box((x, 4.6, 7.0), (0.9, 0.9, 0.7), "orange")
    m.box((0, 6.75, 8.0), (3 * BULK_PITCH + 1.0, 0.8, 0.06), "grate")         # walkway with rail
    for z in (8.55, 9.05):
        m.box((0, 7.12, z), (3 * BULK_PITCH + 1.0, 0.05, 0.05), "warning")
    for x in range(-18, 19, 3):
        m.box((x, 7.12, 8.55), (0.05, 0.05, 1.05), "warning")
    for s in (-1, 1):                                                       # end pulleys
        m.tube((s * 19.0, 3.8, 8.2), (s * 19.0, 5.4, 8.2), 0.22, 12, "roller")
    for x, y, z in lamp_positions("bulk"):
        m.box((x, y, z + 0.1), (0.6, 0.3, 0.16), "dark")
        m.box((x, y + 1.0, z + 0.22), (0.08, 2.0, 0.08), "frame")
    return m


def unit_shell(lod=0):
    """Raised roller racks in four bays: the back half under a canopy, the front half open."""
    m = bm.Mesh()
    w = 4 * UNIT_PITCH
    m.box((0, (WALL_Y0 + WALL_Y1) / 2, 0.4), (w, WALL_Y1 - WALL_Y0, 0.8), "concrete")                  # dock
    m.box((0, WALL_Y1 - 0.15, 3.35), (w, 0.26, 5.1), "cladding")                                      # back wall
    for s in (-1, 1):
        m.box((s * (w / 2 - 0.13), 7.4, 3.35), (0.26, 12.2, 5.1), "cladding")
    m.box((0, 7.3, 6.0), (w + 0.8, 13.2, 0.2), "galv")                                              # canopy
    for y in (0.75, 13.85):
        m.box((0, y, 6.05), (w + 0.9, 0.14, 0.42), "frame")
    if lod:
        for x in bay_x("unit"):
            m.box((x, 1.9, DECK_Z - 0.09), (8.4, 22.4, 0.14), "galv")
        return m
    for i in range(5):                                                       # bay frames
        x = (i - 2) * UNIT_PITCH
        x -= 0.15 * (1 if x > 0 else -1 if x < 0 else 0)
        m.box((x, 1.2, 3.4), (0.24, 0.24, 5.0), "frame")
        m.box((x, 7.3, 5.75), (0.2, 12.8, 0.3), "frame")
        m.box((x, 1.9, 1.3), (0.14, 22.6, 0.5), "tier_std")                    # guard rail between the bays
        m.box((x, WALL_Y0 - 0.02, 0.75), (0.36, 0.2, 1.5), "warning")
    m.box((0, WALL_Y0 - 0.03, 0.72), (w, 0.1, 0.16), "warning")                                      # dock edge
    for x in bay_x("unit"):
        for side in (-2.1, 2.1):                                             # two roller tracks per bay
            for edge in (-1.95, 1.95):
                m.box((x + side + edge, 1.9, 0.98), (0.1, 22.4, 0.24), "frame")
            y = -9.0
            while y < 13.0:
                m.tube((x + side - 1.9, y, DECK_Z - 0.09), (x + side + 1.9, y, DECK_Z - 0.09), 0.08, 6, "roller")
                y += 0.8
    for x, y, z in lamp_positions("unit"):
        m.box((x, y, z + 0.1), (1.6, 0.3, 0.14), "dark")
    for x in range(-15, 16, 6):                                              # roof vents
        m.box((x, 7.3, 6.35), (1.2, 1.2, 0.6), "frame")
    return m


def lights(family):
    m = bm.Mesh()
    for x, y, z in lamp_positions(family):
        m.box((x, y, z), (0.5 if family == "bulk" else 1.5, 0.22, 0.05), "lamp")
    return m


SPOT = ("\n\t\t\t\t{ angleMax = 70, angleMin = 0, color = { 0.878431, 0.698206, 0.384098, }, fromTime = 17.5, invertMask = true, "
        "lightId = \"\", mask = 0, meshId = \"\", mode = \"LIGHT\", radius = 11, strength = 1, toTime = 6.5, "
        "transf = { 0, 0, -1, 0, 0, 1, 0, 0, 1, 0, 0, 0, %g, %g, %g, 1, }, type = \"SPOT\", visibleFrom = -1, visibleTo = -1, },")

MDL = """function data()
return {
	boundingInfo = { bbMax = %s, bbMin = %s, },
	collider = { params = { }, type = "NONE", },
	lods = {%s
	},
	metadata = {%s
	},
	version = 2,
}
end
"""

LOD = """
		{
			node = {
				children = {%s
				},
				name = "RootNode",
				transf = %s,
			},
			visibleFrom = %d,
			visibleTo = %d,
		},"""

BUNKER_BAY = """
		loadIndicator = {
			configs = {
				bay_0 = {
					cargoBay = {
						bbMax = { 5.75, 10.5, 0, },
						bbMin = { -5.75, -12.8, -5, },
						capacity = %d,
						cargoFormats = { "BUNKER_11x21", },
						childId = "RootNode",
						gridSize = { },
						renderDistance = 3000,
						sizePolicy = "NONE",
						type = "LEVEL",
					},
				},
			},
			slots = { },
		},"""


def write_shell(family, build):
    name = "warehouse_" + family
    lods = ""
    for lod, (a, b) in enumerate(LODS):
        lo_n, hi_n, tris = kit.write_mesh(name, build(lod), lod)
        kids = [kit.node("shell", name, lod)]
        if lod == 0:
            lo, hi = lo_n, hi_n
            kit.write_mesh(name + "_lights", lights(family))
            kids.append(kit.node("lights", name + "_lights", 0, kit.IDENT, "longhaul_lights"))
        lods += LOD % ("".join("\n\t\t\t\t\t" + k for k in kids), kit.IDENT, a, b)
        print(name, "lod", lod, tris, "tris")
    spots = "\n\t\tlightSourceList = {\n\t\t\tlights = {%s\n\t\t\t},\n\t\t}," % "".join(
        SPOT % (x, y, z - 0.05) for x, y, z in lamp_positions(family))
    (ROOT / (name + ".mdl")).write_text(MDL % (kit.vec(hi), kit.vec(lo), lods, spots), newline="\n")


def write_bunker_bay(capacity):
    """The floor of one bunker; it carries the load indicator that shows the heap."""
    m = bm.Mesh()
    m.box((0, -1.15, 0.0), (11.9, 23.2, 0.06), "concrete")
    lo, hi, _ = kit.write_mesh("warehouse_bay_bulk", m)
    lods = LOD % ("\n\t\t\t\t\t" + kit.node("floor", "warehouse_bay_bulk"), kit.IDENT, 0, 2000)
    (ROOT / "warehouse_bay_bulk.mdl").write_text(MDL % (kit.vec(hi), kit.vec(lo), lods, BUNKER_BAY % capacity), newline="\n")


def places(family, x):
    """Where a bay's cargo models stand: x, y, z, turn in degrees."""
    if family == "bulk":
        return [(x, BULK_Y, 0.0, 180)]           # turned: the heap is high at the back wall, its toe at the open front
    return [(x + side, y, DECK_Z, -90) for y in LANE_STARTS for side in (-2.1, 2.1)]


CON = """-- Written by tools/build_warehouse.py from tools/tiers.py.
function data()
	return {
		configureHudIconsScript = {
			fileName = "::/gui/construction/construction_desc_hud_icons.script@configureWarehouseHudIconsFn",
		},
		namePrefix = _("%(name)s"),
		description = {
			name = _("%(name)s"),
			description = _("%(desc)s"),
			icon = "%(stem)s.tga",
			previewIcon = "%(stem)s_preview.tga",
			attributes = {
				noise = { 10, -1 },
				pollution = { 25, -1 },
				maintenanceCost = { %(upkeep)d, -1 },
				cost = { %(cost)d, -1 },
			},
			cargoTypeSet = {
				cargoClassesIncluded = { %(classes)s },
				cargoTypesExcluded = { %(excluded)s },
			},
		},
		soundConfig = {
			effects = { select = { "::/warehouses/sound/selected_warehouse.wav", }, },
			soundSet = { name = "::/warehouses/sound/warehouse.snd" },
			builderAudioRes = "::/gui/construction/sound/buildoze_construction_large.builder_audio",
		},
		availability = { yearFrom = %(year)d, yearTo = 0, },
		order = %(order)d,
		params = { },
		updateScript = {
			fileName = "longhaul_warehouse.script@updateFn",
			params = {
				family = "%(family)s",
				shell = "/longhaul/warehouse_%(family)s.mdl",
				indicator = "%(indicator)s",
				excluded = { %(excluded)s },
				bayCapacity = %(bay_capacity)d,
				loadSpeed = %(load_speed)s,
				cost = %(cost)d,
				upkeep = %(upkeep)d,
			},
		},
		menuCategory = {
			categories = {
				{ category = "bws_longhaul_build", order = %(order)d, },
				{ category = "warehouses", order = %(menu_order)d, },
			},
		},
	}
end
"""


def bay_table():
    out = "local bays = {\n"
    for w in tiers.warehouses():
        out += "\t%s = {\n" % w["family"]
        for x, cls in zip(bay_x(w["family"]), w["bays"], strict=True):
            spots = " ".join("{ %g, %g, %g, %g }," % p for p in places(w["family"], x))
            out += '\t\t{ cargoClass = "%s", position = { %g, 1.9 }, places = { %s }, },\n' % (cls, x, spots)
        out += "\t},\n"
    return out + "}\n"


def write_bays():
    path = ROOT / "warehouse" / "longhaul_warehouse.script.lua"
    text = path.read_text(encoding="utf8")
    begin, end = "--Begin Generated\n", "--End Generated\n"
    head, rest = text.split(begin)
    path.write_text(head + begin + bay_table() + end + rest.split(end)[1], encoding="utf8", newline="\n")


def write_con(w, order):
    fam = w["family"]
    quoted = lambda items: "".join('"%s", ' % s for s in items).strip()
    text = CON % dict(name=w["name_key"], desc=w["desc_key"], stem=w["stem"], family=fam, cost=w["cost"], upkeep=w["upkeep"],
                      year=w["year"], classes=quoted(w["classes"]), excluded=quoted(w["excluded_types"]),
                      bay_capacity=w["bay_capacity"], load_speed=w["load_speed"], order=order, menu_order=9000 + order,
                      indicator="/longhaul/warehouse_bay_bulk.mdl" if fam == "bulk" else STOCK_LANE)
    (ROOT / "warehouse" / (w["stem"] + ".con.lua")).write_text(text, newline="\n")


def main():
    (ROOT / "warehouse").mkdir(exist_ok=True)
    write_shell("bulk", bulk_shell)
    write_shell("unit", unit_shell)
    for i, w in enumerate(tiers.warehouses()):
        if w["family"] == "bulk":
            write_bunker_bay(w["bay_capacity"])
        write_con(w, 110 + 10 * i)
    write_bays()
    print("warehouses written")


if __name__ == "__main__":
    main()
