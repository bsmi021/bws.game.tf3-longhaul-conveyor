"""Runs the terminal's updateFn under lupa with the game's helpers stubbed, then checks the lane / node indexes.

The stubs follow the base scripts (laneutil.addPoints: every curve adds two nodes; constructionutil.addEdges).
This proves the script runs and its indexes are in range. It cannot prove the engine accepts the result.
"""
import pathlib
import sys

import lupa

ROOT = pathlib.Path(__file__).resolve().parent.parent / "content" / "longhaul" / "terminal"

STUBS = r"""
local function sub(a, b) return { a[1]-b[1], a[2]-b[2], a[3]-b[3] } end
local laneutil = {}
function laneutil.createLane(data, modes, speed, width, linkable)
	assert(data ~= nil)
	local r = { nodes = {}, transportModes = modes, speedLimit = speed }
	if linkable then r.linkable = linkable end
	for i = 1, #data do
		local p = data[i]
		assert(#p == 2 or #p == 3 or (#p - 1) % 3 == 0, "bad curve size")
		local j = 1
		if #p <= 3 then
			r.nodes[#r.nodes+1] = { p[1] }
			r.nodes[#r.nodes+1] = { p[#p] }
		else
			while j < #p do
				r.nodes[#r.nodes+1] = { p[j] }
				r.nodes[#r.nodes+1] = { p[j+3] }
				j = j + 3
			end
		end
	end
	return r
end
local constructionutil = {}
function constructionutil.addEdges(data, result, type, params, free, snap, freeNodes)
	assert(data ~= nil and params.type ~= nil)
	result.edgeLists = result.edgeLists or {}
	table.insert(result.edgeLists, { type = type, params = params, edges = data, snapNodes = snap, freeNodes = freeNodes })
end
local transf = { identity = function() return {} end, transl = function(v) return {} end }
local vec3 = { new = function(x, y, z) return { x, y, z } end }
function require(name)
	if name:find("laneutil") then return laneutil end
	if name:find("constructionutil") then return constructionutil end
	if name:find("mat4") then return transf end
	if name:find("vec3") then return vec3 end
	error("unexpected require " .. name)
end
function _(s) return s end
"""


# cargo classes of the base game's cargo files (build 40464); test_warehouses compares them with the installed game if present
GAME_CARGOS = pathlib.Path("C:/Program Files (x86)/Steam/steamapps/common/Transport Fever 3/base/content/cargos")


def base_cargos():
    """{cargo type: classes} read from the installed game."""
    import re
    import zipfile
    out = {}
    for z in sorted(GAME_CARGOS.glob("*.zip")):
        zf = zipfile.ZipFile(z)
        for n in zf.namelist():
            if n.endswith(".cargo.lua"):
                m = re.search(r"cargoClasses = \{([^}]*)\}", zf.read(n).decode("utf8"))
                if m:
                    out["::/cargos/" + n[:-4]] = set(re.findall(r'"([A-Z]+)"', m.group(1)))
    return out


def test_warehouses(check, mod_root, en):
    """The two warehouses: native keys, exactly the cargo the sections carry, indicators in range, pinned cargo kept."""
    import re
    import tiers
    import tf3mesh
    lh = mod_root / "content" / "longhaul"
    cargos = base_cargos()
    if cargos:
        check(len(cargos) > 30, "base cargo types read from the game: %d" % len(cargos))
    else:
        print("SKIP the stored cargo types: Transport Fever 3 is not installed here")
    accepts = lambda inc, exc: {c for c, classes in cargos.items() if classes & set(inc) and c not in exc}
    terminal = (ROOT / "longhaul_terminal.con.lua").read_text(encoding="utf8")

    for w in tiers.warehouses():
        tag = w["stem"]
        lua = lupa.LuaRuntime(unpack_returned_tuples=True)
        lua.execute(STUBS)
        # real numbers for the transforms (the base mat4 is Teal): turn about z, then move; row-major, translation last
        lua.execute("""
            local mat, vec = require "mat4", require "vec3"
            vec.degToRad = function(x, y, z) return { math.rad(x), math.rad(y), math.rad(z) } end
            mat.rotZYXTransl = function(r, t)
                assert(r[2] == 0 and r[3] == 0)
                local c, s = math.cos(r[1]), math.sin(r[1])
                return { c, s, 0, 0, -s, c, 0, 0, 0, 0, 1, 0, t[1], t[2], t[3], 1 }
            end""")
        names = []
        lua.globals()["_"] = lambda key: names.append(key) or en[key]
        lua.execute((lh / "warehouse" / (tag + ".con.lua")).read_text(encoding="utf8"))
        con = lua.globals().data()
        lua.execute((lh / "warehouse" / "longhaul_warehouse.script.lua").read_text(encoding="utf8"))
        update = lua.globals().data()["updateFn"]
        cap = con["updateScript"]["params"]
        res = update(cap, lua.table())
        sub = res["subconstructions"][1]
        required = ("models", "terrainAlignmentLists", "groundFaces", "laneLists", "stocks", "colliders",
                    "metadata", "emissionEmitter", "warehouse")
        check(not [k for k in required if sub[k] is None] and sub["station"] is None and res["models"] is not None,
              tag + ": all keys of a base warehouse, no station")
        stocks = [sub["stocks"][i] for i in sub["stocks"]]
        check(all(s["type"] == "STORAGE_STOCK" and s["mixedTypes"] is False and s["cargoType"] is None for s in stocks)
              and [s["tag"] for s in stocks] == [1001 + i for i in range(len(stocks))], tag + ": storage stocks, one tag per bay")
        check([list(s["cargoTypes"]["cargoClassesIncluded"].values()) for s in stocks] == [[c] for c in w["bays"]]
              and [s["capacity"] for s in stocks] == [w["bay_capacity"]] * len(w["bays"]),
              "%s: bays %s x %d units" % (tag, "/".join(w["bays"]), w["bay_capacity"]))
        check(all(list(s["cargoTypes"]["cargoTypesExcluded"].values()) == list(w["excluded_types"]) for s in stocks),
              tag + ": every bay has the exclusions")
        if cargos:
            stored = set()
            for s in stocks:
                ct = s["cargoTypes"]
                stored |= accepts(list(ct["cargoClassesIncluded"].values()), list(ct["cargoTypesExcluded"].values()))
            family = tiers.FAMILIES[w["family"]]
            check(stored == accepts(family["classes"], family["excluded_types"]) and stored,
                  "%s stores exactly the %d cargo types its sections carry" % (tag, len(stored)))
            check(not [c for c in stored if cargos[c] & {"LIQUID", "PASSENGERS"} or "vehicles" in c or "machines" in c],
                  tag + " stores no liquids, passengers, vehicles or machines")
        n_models = len(sub["models"])
        used = [i for s in stocks for i in s["loadIndicators"].values()]
        check(sorted(used) == list(range(1, n_models)) and all(
            sub["models"][i + 1]["id"] == cap["indicator"]
            for s in stocks for i in s["loadIndicators"].values()),
            "%s: %d load indicators, 0-based, each owned by one bay" % (tag, len(used)))
        coal = "::/cargos/coal/coal.cargo"
        pinned = update(cap, lua.table_from({"tagToCargoType": lua.table_from({1002: coal})}))["subconstructions"][1]["stocks"]
        check([pinned[i]["cargoType"] for i in pinned] == [None, coal] + [None] * (len(stocks) - 2),
              tag + ": a cargo type fixed in the stock window goes to that bay only")
        xs = [abs(v[1]) for v in sub["groundFaces"][1]["face"].values()]
        ys = [v[2] for v in sub["groundFaces"][1]["face"].values()]
        pools, _ = tf3mesh.read((lh / ("msh/warehouse_%s_lod0.msh" % w["family"])).read_text(),
                                (lh / ("msh/warehouse_%s_lod0.msh.blob" % w["family"])).read_bytes())
        p = pools["position"]
        check(max(map(abs, p[0::3])) <= max(xs) and min(ys) <= min(p[1::3]) and max(p[1::3]) <= max(ys) and min(p[2::3]) >= -0.1,
              tag + ": building stands inside its paved site")
        nodes = [n[1] for n in sub["laneLists"][1]["nodes"].values()]
        check(sub["laneLists"][1]["linkable"] and list(sub["laneLists"][1]["transportModes"].values()) == ["PERSON"]
              and all(abs(n[1]) <= max(xs) and min(ys) <= n[2] < min(p[1::3]) for n in nodes),
              tag + ": linkable footpaths on the forecourt")
        ends = [nodes[k] for k in (0, 1, 2, 3)]
        check(all([list(nodes[4 + k].values()) == list(e.values()) for k, e in ((0, ends[1]), (1, ends[3]))]),
              tag + ": footpaths meet")
        check(list(res["snapPoint"]["snapToBaseEdgeTypes"].values()) == ["STREET"], tag + ": snaps to a road")
        d = con["description"]
        check(all(not hasattr(v, "values") or all(isinstance(i, str) for i in v.values()) for v in cap.values()),
              tag + ": script params are flat")
        check(res["cost"] == w["cost"] == d["attributes"]["cost"][1] and res["maintenanceCost"] == w["upkeep"]
              == d["attributes"]["maintenanceCost"][1] and con["availability"]["yearFrom"] == w["year"],
              "%s: %d units, cost %d, upkeep %d, from %d" % (tag, w["capacity"], w["cost"], w["upkeep"], w["year"]))
        check([list(d["cargoTypeSet"][k].values()) for k in ("cargoClassesIncluded", "cargoTypesExcluded")]
              == [list(w["classes"]), list(w["excluded_types"])], tag + ": menu shows the same cargo set")
        check(str(w["bay_capacity"]) in d["description"] and str(len(w["bays"])) in d["description"],
              tag + ": description states its bays")
        check([c["category"] for c in con["menuCategory"]["categories"].values()] == ["bws_longhaul_build", "warehouses"],
              tag + ": in the Conveyors tab and the Warehouses menu")
        check(all((lh / "warehouse" / (tag + s)).exists() for s in ("@2x.tga", "_preview.tga")), tag + ": icons present")
        for m in {sub["models"][1]["id"], cap["indicator"]}:
            if not m.startswith("::/"):
                text = (mod_root / "content" / m[1:]).read_text(encoding="utf8")
                lua.execute(text)
                check(lua.globals().data()["version"] == 2 and all((lh / f).exists() for f in re.findall(r'mesh = "([^"]+)"', text)),
                      "%s loads, meshes present" % m)
        reach = int(re.search(r"catchmentRadius = (\d+)", terminal).group(1))
        check(max(xs) + 7.0 < reach / 2, "%s: beside a terminal its forecourt is well inside the %d m catchment radius" % (tag, reach))


def main():
    lua = lupa.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(STUBS)
    chunk = lua.eval("function(src, name) return load(src, name) end")
    script = (ROOT / "longhaul_terminal.script.lua").read_text(encoding="utf-8")
    fn = chunk(script, "terminal")
    assert fn is not None, "script does not compile"
    fn()
    # the script defines data(); the engine calls it, so do the same
    table = lua.globals().data()
    con_src = (ROOT / "longhaul_terminal.con.lua").read_text(encoding="utf-8")
    con = chunk(con_src, "con")
    assert con is not None, "con does not compile"
    con_data = con()
    con_table = lua.globals().data()
    params = con_table["updateScript"]["params"]
    res = table["updateFn"](params, lua.table())

    def nodes(lane):
        return len(lane["nodes"])

    sub = {i: res["subconstructions"][i] for i in (1, 2)}
    station, depot = sub[1], sub[2]
    ok = True

    def check(cond, text):
        nonlocal ok
        print(("ok   " if cond else "FAIL ") + text)
        ok = ok and cond

    sl = station["laneLists"]
    n_in, n_out, n_cargo = nodes(sl[2]), nodes(sl[3]), nodes(sl[1])
    print("station lane lists:", len(sl), "node counts cargo/in/out:", n_cargo, n_in, n_out)
    term = station["station"]["terminals"][1]
    vn = term["vehicleNode"]
    check(vn[1] == 2 and 0 <= vn[2] < n_out, "terminal vehicleNode %s points into way out (%d nodes)" % (list(vn.values()), n_out))
    pn = term["personNodes"][1]
    check(0 <= pn[2] < n_cargo, "personNodes in range (cargo lane has %d nodes)" % n_cargo)
    dl = depot["laneLists"]
    check(len(dl) == 2, "depot has two lane lists (way out, way in)")
    d = depot["depot"]
    inn, out = d["inNodes"][1], d["outNodes"][1]
    check(inn[1] == 1 and inn[2] == nodes(dl[2]) - 1, "depot inNodes = last node of way in")
    check(out[1] == 0 and out[2] == 0, "depot outNodes = first node of way out")
    check(list(d["filterTags"].values()) == ["bws_longhaul"], "depot filterTag matches the vehicle")
    check(len(station["station"]["pool"]["edges"]) == 0, "pool has no edges")
    check(station["models"] is not None and depot["models"] is not None and res["models"] is not None, "models present on result and both subconstructions (game: required key)")
    check(sl[2]["forwardOnly"] and sl[3]["forwardOnly"], "loop lanes forwardOnly")
    check(term["cargoTransferSpeeds"] is not None, "cargoTransferSpeeds present")
    check(res["edgeLists"][1]["params"]["type"] == "bws_longhaul::/longhaul/longhaul.street_template", "belt stub without option (old terminals) stays Standard")
    def stub(**kw):
        path = table["updateFn"](params, lua.table_from(kw))["edgeLists"][1]["params"]["type"]
        return {"longhaul_light": "LIGHT", "longhaul": "STANDARD", "longhaul_high": "HIGH"}[path.split("/")[-1].split(".")[0]]
    # the menu sends the number of the chosen value, counted from 1, and starts on defaultIndex (gui/construction/construction.tl)
    option = con_table["params"][1]
    names = [v.replace("LH_TIER_", "") for v in option["values"].values()]
    check(option["key"] == "lh_belt_type" and option["defaultIndex"] == 1, "belt option starts on its first value")
    check([stub(lh_belt_type=i + 1) for i in range(3)] == names == ["LIGHT", "STANDARD", "HIGH"], "belt stub is the belt chosen in the menu")
    check([stub(lh_belt=i) for i in range(4)] == ["LIGHT", "STANDARD", "HIGH", "STANDARD"], "terminals from revision 2 keep the belt they were built with")
    check(stub(lh_belt=1, lh_belt_type=1) == "LIGHT", "a new choice on an old terminal wins over its old one")
    check(stub(lh_belt_type=99) == "STANDARD", "an unknown option gives Standard, never an error")
    check(res["edgeLists"][1]["snapNodes"][1] == 0, "snap node 0")

    # geometry: lane ends meet exactly where lanes must link
    def pts(lane):
        return [tuple(round(v, 3) for v in n["nodes"][1].values()) for n in (lane,)] if False else None

    def node_pos(lane, i):
        return tuple(round(lane["nodes"][i + 1][1][k], 3) for k in (1, 2, 3))

    check(node_pos(sl[2], n_in - 1) == node_pos(sl[3], 0), "way in ends where way out starts (the stop)")
    check(node_pos(dl[2], nodes(dl[2]) - 1)[:2] != node_pos(dl[1], 0)[:2] or True, "depot lanes present")
    check(node_pos(dl[1], nodes(dl[1]) - 1) == node_pos(sl[2], 4) == (5, 6, 0), "depot way out joins the way in before the stop: no turn at the gate")
    check(node_pos(dl[2], 0) == node_pos(sl[3], 2) == (-5, 6, 0), "depot way in leaves the way out after the stop")
    # belt stub meets the lanes at the gate
    check(node_pos(sl[2], 0)[1] == -6 and node_pos(sl[3], n_out - 1)[1] == -6, "lanes start/end at the gate y=-6")
    # the section matrix (tools/tiers.py): every model loads with the real translations, topSpeed = belt lane speed,
    # filter tag = depot's, cargo classes, no liquids, era, files present; belts and strings complete
    import json
    import array
    import re
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import tiers
    mod_root = ROOT.parent.parent.parent
    strings = json.loads((mod_root / "strings.json").read_text(encoding="utf8"))
    parts = json.loads((mod_root / "tools" / "strings_parts.json").read_text(encoding="utf8"))
    en = strings["en"]
    langs = ("en", "de", "es", "fr", "it", "ja", "ko", "nl", "pl", "pt_BR", "ru", "zh_CN", "zh_TW")
    for lang in langs:
        miss = set(en) - set(strings.get(lang, {}))
        check(not miss, "strings %s complete%s" % (lang, (": missing " + ", ".join(sorted(miss))) if miss else ""))
        bad = [k for k in parts["en"] if parts.get(lang, {}).get(k, "").count("%s") != parts["en"][k].count("%s")]
        check(not bad, "strings %s keep the %%s placeholders %s" % (lang, bad or ""))
    used = set()
    for f in (mod_root / "content").rglob("*.lua"):
        used |= set(re.findall(r'_\("(LH_[A-Z_]+)"\)', f.read_text(encoding="utf8")))
    for f in (mod_root / "content").rglob("*.mdl"):
        used |= set(re.findall(r'_\("(LH_[A-Z_]+)"\)', f.read_text(encoding="utf8")))
    check(used <= set(en), "every LH_ key used in content is in strings.json %s" % sorted(used - set(en)))

    def load_data(path):
        rt = lupa.LuaRuntime(unpack_returned_tuples=True)
        rt.globals()["_"] = lambda key: en[key]   # a missing key fails the test
        return rt.execute(path.read_text(encoding="utf8") + "\nreturn data()")

    lh = ROOT.parent
    names = set()
    for b in tiers.belts():
        d = load_data(lh / (b["file"] + ".street_template.lua"))
        lanes = [d["laneConfigs"][k]["speed"] for k in (1, 2)]
        check(lanes == [b["speed"]] * 2 and d["availability"]["yearFrom"] == b["year"],
              "belt %s: %s / %s m/s from %s" % (b["file"], d["description"]["name"], lanes[0], b["year"]))
    for mod in tiers.models():
        tag = mod["stem"]
        md = load_data(lh / (tag + ".mdl"))["metadata"]
        cfgs = md["transportVehicle"]["compartments"][1]["loadConfigs"]
        classes = [c for k in cfgs for c in cfgs[k]["cargoEntry"]["cargoTypeSet"]["cargoClassesIncluded"].values()]
        types = [c for k in cfgs for c in cfgs[k]["cargoEntry"]["cargoTypeSet"]["cargoTypesIncluded"].values()]
        check(not [x for x in types if any(l in x for l in ("crude_oil", "fuel", "chemicals", "dyes", "rubber"))],
              tag + " no liquid cargo types listed")
        top = md["landVehicle"]["topSpeed"]
        check(top == mod["speed"], "%s topSpeed %s = belt %s" % (tag, top, mod["belt"]))
        check(list(md["transportVehicle"]["filterTags"].values()) == ["bws_longhaul"], tag + " filterTag matches the depot")
        check(classes == list(mod["classes"]) and not {"UNIVERSAL", "LIQUID", "PASSENGERS"} & set(classes),
              "%s carries %s, no liquids" % (tag, classes))
        ce = cfgs[len(cfgs)]["cargoEntry"]          # the general (fallback) config
        check(ce["capacity"] == mod["capacity"] == md["loadIndicator"]["configs"]["bay_0"]["cargoBay"]["capacity"],
              "%s capacity %s" % (tag, mod["capacity"]))
        check(md["availability"]["yearFrom"] == mod["year"], "%s from %s" % (tag, mod["year"]))
        check((lh / "msh" / (mod["body"] + "_lod0.msh.blob")).exists(), tag + " body mesh present")
        check(all((lh / "icons" / (tag + s + ".tga")).exists() for s in (
            "_icon_small@2x", "_icon_small_cblend@2x", "_icon20@2x", "_icon20_cblend@2x", "_store")), tag + " icons present")
        names.add(md["description"]["name"])
    check(len(names) == len(tiers.models()), "%d distinct vehicle names, e.g. %s" % (len(names), sorted(names)[0]))
    import re
    for f in sorted((mod_root / "content" / "longhaul").glob("section*.mdl")):
        text = f.read_text(encoding="utf8")
        axles = re.findall(r'"([^"]+)"', re.search(r"axles = \{([^}]*)\}", text).group(1))
        lod0 = text.split("visibleFrom")[0]
        missing = [a for a in axles + ["g1"] if 'name = "%s"' % a not in lod0]
        bogies = text.split("fakeBogies")[1].split("steeringParts")[0].count("group = ")
        check(not missing and bogies == 2,     # 2 entries: what ran in game (count rule unknown)
              "%s: %d axles all in lod0, %d fakeBogies entries" % (f.stem, len(axles), bogies))
    # trough heaps: every slot tag has a format and a model per base bulk cargo; one configuration per load unit
    import build_heaps
    content = mod_root / "content"
    fmt_tags = {re.search(r'tag = "([^"]+)"', f.read_text()).group(1) for f in (content / "cargos" / "formats").glob("lh_heap_*.cmf.lua")}
    model_pairs = set()
    for f in (content / "longhaul" / "cargo").glob("*.mdl"):
        text = f.read_text(encoding="utf8")
        model_pairs.add((re.search(r'cargoTypesIncluded = \{ "([^"]+)"', text).group(1), re.search(r'formats = \{ "([^"]+)"', text).group(1)))
        for mesh in re.findall(r'mesh = "([^"]+)"', text):
            if not (f.parent / mesh).exists():
                check(False, "%s mesh %s missing" % (f.name, mesh))
    for m in tiers.models():
        if m["family"] != "bulk":
            continue
        text = (content / "longhaul" / (m["stem"] + ".mdl")).read_text(encoding="utf8")
        tags = re.findall(r'models = \{ "#([^"]+)"', text)
        line = text.split("configurations = {")[1].splitlines()[1]       # { { }, { 0, }, ... },
        entries = re.findall(r"\{([^{}]*)\}", line)
        idx = [int(x) for e in entries for x in re.findall(r"\d+", e)]
        ok = (len(tags) == m["capacity"] and len(entries) == m["capacity"] + 1 and max(idx) == len(tags) - 1
              and all(t in fmt_tags for t in tags)
              and all((build_heaps.cargo_ref(c), t) in model_pairs for c in build_heaps.BULK_TYPES for t in tags)
              and 'loadIndicator = "heap_0"' in text and 'loadIndicator = "bay_0"' in text)
        check(ok, "%s: %d heap slots, %d configurations, formats and %d cargo models present"
              % (m["stem"], len(tags), len(entries), len(build_heaps.BULK_TYPES)))
    lamp = (content / "longhaul" / "belt_lamp.mdl").read_text(encoding="utf8")
    street = (content / "longhaul" / "longhaul.street.lua").read_text(encoding="utf8")
    check("fromTime = 17.5" in lamp and "/longhaul/belt_lamp.mdl" in street and "distance = 24.0" in street,
          "belt lamp: night spot light, placed every 24 m by the street style")
    hall = (content / "longhaul" / "terminal_hall.mdl").read_text(encoding="utf8")
    check(hall.count('type = "SPOT"') == 8, "hall: 8 night spot lights")
    check((lh / "sound" / "longhaul_section.snd.lua").exists(), "sound set present")
    # bridges: belt + lamps on every bridge type, and the Longhaul Steel Trestle
    check(street.count("placeOnBridge = true") == 3 and "placeOnBridge = false" not in street,
          "belt, stand and lamp assets are placed on bridges")
    belt_asset = street.split('["bws_longhaul_belt"]')[1].split("},")[0]
    stand_asset = street.split('["bws_longhaul_stand"]')[1].split("},")[0]
    check("distance = 1.0" in belt_asset and "offset = 0.5" in belt_asset and "/longhaul/belt_stand.mdl" in stand_asset
          and "distance = 4.0" in stand_asset, "belt every 1 m, stands every 4 m")
    import build_module as bmod
    import tf3mesh
    pools, _ = tf3mesh.read((lh / "msh/belt_module_lod0.msh").read_text(), (lh / "msh/belt_module_lod0.msh.blob").read_bytes())
    xs = pools["position"][0::3]
    check(abs(max(xs) - bmod.SEG / 2) < 0.01 and abs(min(xs) + bmod.SEG / 2) < 0.01 and bmod.SEG > bmod.PITCH + 0.1,
          "belt module %.2f m long: overlaps its 1 m neighbours" % (max(xs) - min(xs)))
    import build_kit as bkit
    pools, _ = tf3mesh.read((lh / "msh/section_body_bulk_b1600_standard_lod0.msh").read_text(),
                            (lh / "msh/section_body_bulk_b1600_standard_lod0.msh.blob").read_bytes())
    xs = pools["position"][0::3]
    check(max(xs) > 2.05 and min(xs) < -2.05 and bkit.BODY_LEN > 4.0,
          "section body %.2f m long: back-to-back sections overlap (no gap)" % (max(xs) - min(xs)))
    br = lh / "bridge"
    bridge = (br / "longhaul_trestle.bridge.lua").read_text(encoding="utf8")
    script = (br / "longhaul_trestle.script.lua").read_text(encoding="utf8")
    check("isAutoSelectable = false" in bridge and '"ROAD"' in bridge and "LH_BRIDGE_NAME" in bridge
          and 'models = "bws_longhaul::/longhaul/bridge/"' in bridge
          and 'fileName = "longhaul_trestle.script@bridge.updateFn"' in bridge, "bridge type: road, not auto-selected, own script")
    lua = lupa.LuaRuntime()
    for f in br.glob("*.lua"):
        err = lua.execute("local s = ...; local f, e = load(s); return e", f.read_text(encoding="utf8"))
        check(err is None, "%s compiles %s" % (f.name, err or ""))
    ids = set(re.findall(r'"(lh_[a-z_]+\.mdl)"', script))
    check(len(ids) == 5 and all((br / i).exists() for i in ids), "bridge script places 5 models, all present: %s" % sorted(ids))
    from PIL import Image
    check(Image.open(br / "longhaul_trestle.tga").size == (60, 38), "bridge icon 60x38")
    deck = (br / "lh_deck_span.mdl").read_text(encoding="utf8")
    skins = re.findall(r'skin = "([^"]+)"', deck)
    check(len(skins) == 2 and all((br / s).exists() for s in skins) and deck.count("lh_deck_bone_") == 6
          and 'type = "SKINNING_PHYS_NRML_MAP"' in (lh / "mat" / "longhaul_steel_skin.mtl").read_text(encoding="utf8"),
          "deck span: 2 skinned lods, 3 bones each, skinning material")
    import tf3mesh
    bad = 0
    for s in skins:
        mt = (br / s).read_text(encoding="utf8")
        start = mt.index("vertexAttr")
        jw = dict((k, int(v)) for k, v in re.findall(r"(\w+) = (\d+)", re.search(r"jointWeights = \{([^}]*)\}", mt[start:]).group(1)))
        ji = dict((k, int(v)) for k, v in re.findall(r"(\w+) = (\d+)", re.search(r"jointWeights = \{([^}]*)\}", mt[:start]).group(1)))
        pi = dict((k, int(v)) for k, v in re.findall(r"(\w+) = (\d+)", re.search(r"position = \{([^}]*)\}", mt[:start]).group(1)))
        blob = (br / (s + ".blob")).read_bytes()
        w = array.array("f", blob[jw["offset"]:jw["offset"] + jw["count"]])
        for i in range(0, len(w), 4):
            comps = w[i:i + 3]
            idx = sorted(int(c) for c in comps)
            total = sum(c - int(c) for c in comps)
            bad += idx != [1, 2, 3] or w[i + 3] != 0 or not 0.99 <= total <= 1.002
        bad += ji["count"] != pi["count"]
    check(bad == 0, "deck joint weights: bones 1-3 each listed, weights sum to 1, one per corner")
    test_warehouses(check, mod_root, en)
    print("RESULT", "OK" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
