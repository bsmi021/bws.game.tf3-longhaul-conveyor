"""The Longhaul matrix, plain data shared by build_kit, build_belts, the icon tools and the tests.

Belts (street types): one per speed tier.
Sections (vehicles): cargo family (Bulk, Unit) x belt width (B800, B1200, B1600) x speed tier (Light, Standard, High) = 18.

Model file names: Unit B800 keeps the original `section*.mdl` names (saves already hold vehicles of that model);
the others are `section[_bulk][_b1200|_b1600][_light|_high].mdl`. A section's topSpeed equals its belt's lane speed.
Balancing notes and the reasoning behind every number: runs/2026-12-08-conveyor-mod/RULES.md ("Balance v1").
"""

# key, label key, belt template file, speed m/s, texture kind, colour word, yearFrom, belt cost, belt upkeep, power factor
TIERS = (
    ("light", "LH_TIER_LIGHT", "longhaul_light", 3.0, "tier_light", "green", 1880, 80, 12, 0.7),
    ("standard", "LH_TIER_STANDARD", "longhaul", 4.5, "tier_std", "blue", 1925, 140, 20, 1.0),
    ("high", "LH_TIER_HIGH", "longhaul_high", 6.5, "tier_high", "red", 1965, 220, 32, 1.5),
)

# key, label, width mm, body width m, yearFrom, size factor (troughed cross-section ~ (0.9 B - 0.05)^2, B800 = 1)
WIDTHS = (
    ("b800", "B800", 800, 0.8, 1880, 1.0),
    ("b1200", "B1200", 1200, 1.2, 1925, 2.3),
    ("b1600", "B1600", 1600, 1.6, 1955, 4.3),
)

# Cargo classes of the base game: BULK, LIQUID, FLATBED, GOODS, PASSENGERS (+ UNIVERSAL, which contains all of them).
# Liquids never ride a belt, so no section includes UNIVERSAL or LIQUID.
FAMILIES = {
    "bulk": {
        "name_key": "LH_SECTION_BULK",
        "desc_key": "LH_BULK_DESC",
        "stem": "section_bulk",
        "classes": ("BULK",),
        "excluded_types": (),
        "capacity": {"b800": 8, "b1200": 18, "b1600": 32},
    },
    "unit": {
        "name_key": "LH_SECTION_UNIT",
        "desc_key": "LH_UNIT_DESC",
        "stem": "section",
        "classes": ("GOODS", "FLATBED"),
        "excluded_types": ("::/cargos/vehicles/vehicles.cargo", "::/cargos/machines/machines.cargo"),
        "capacity": {"b800": 6, "b1200": 14, "b1600": 24},
    },
}

BASE_POWER = 40   # kW of a Standard-speed B800 section; scales with speed tier and belt size


# Warehouses (native game warehouses, one per cargo family). Each bay is one stock and holds one cargo type at a time.
# bays: (cargo class, count). Sizes and prices follow the base warehouses per unit stored (500 units: 300 000 / 50 000).
# The classes and exclusions are the family's own, so a warehouse never stores what no section can carry.
WAREHOUSES = {
    "bulk": {"bays": (("BULK", 3),), "bay_capacity": 200, "name_key": "LH_WH_BULK_NAME", "desc_key": "LH_WH_BULK_DESC"},
    "unit": {"bays": (("GOODS", 2), ("FLATBED", 2)), "bay_capacity": 150,
             "name_key": "LH_WH_UNIT_NAME", "desc_key": "LH_WH_UNIT_DESC"},
}
WAREHOUSE_YEAR = 1900          # as the first base warehouses
WAREHOUSE_LOAD_SPEED = 2.0     # as the base warehouse modules
WAREHOUSE_COST_PER_UNIT = 600
WAREHOUSE_UPKEEP_PER_UNIT = 100
PASSENGERS = "::/cargos/passengers/passengers.cargo"


def warehouses():
    """Every warehouse as a dict: family, one cargo class per bay, exclusions, capacity and price."""
    out = []
    for fkey, w in WAREHOUSES.items():
        bays = [cls for cls, count in w["bays"] for _ in range(count)]
        assert set(bays) == set(FAMILIES[fkey]["classes"]), "bays must cover exactly what the sections carry"
        total = len(bays) * w["bay_capacity"]
        out.append(dict(family=fkey, stem="longhaul_warehouse_" + fkey, bays=bays, bay_capacity=w["bay_capacity"],
                        capacity=total, classes=FAMILIES[fkey]["classes"],
                        excluded_types=(PASSENGERS,) + FAMILIES[fkey]["excluded_types"],
                        cost=total * WAREHOUSE_COST_PER_UNIT, upkeep=total * WAREHOUSE_UPKEEP_PER_UNIT,
                        year=WAREHOUSE_YEAR, load_speed=WAREHOUSE_LOAD_SPEED, name_key=w["name_key"], desc_key=w["desc_key"]))
    return out


def models():
    """Every section vehicle as a dict: model stem, family, width, tier and all its numbers."""
    out = []
    for fkey, f in FAMILIES.items():
        for wkey, wlabel, wmm, wm, wyear, wsize in WIDTHS:
            for tkey, tlabel, belt, speed, kind, colour, tyear, _c, _u, pfac in TIERS:
                stem = f["stem"] + ("" if wkey == "b800" else "_" + wkey) + ("" if tkey == "standard" else "_" + tkey)
                cap = f["capacity"][wkey]
                out.append(dict(
                    stem=stem, family=fkey, width=wkey, tier=tkey, belt=belt, speed=speed, kind=kind, colour=colour,
                    width_label=wlabel, width_mm=wmm, body_w=wm, year=max(wyear, tyear),
                    capacity=cap, load_speed=max(3, round(cap / 2)),           # a section fills in about 2 s
                    power=round(BASE_POWER * pfac * (0.6 + 0.4 * wsize)),
                    effort=round(BASE_POWER * pfac * (0.6 + 0.4 * wsize) / 5),
                    weight_empty=round(150 + 250 * wm), payload=cap * 250,
                    classes=f["classes"], excluded_types=f["excluded_types"],
                    name_key=f["name_key"], desc_key=f["desc_key"], tier_key=tlabel,
                    body="section_body_%s_%s_%s" % (fkey, wkey, tkey)))
    return out


def belts():
    return [dict(file=belt, tier=tkey, tier_key=tlabel, speed=speed, year=tyear, cost=cost, upkeep=upkeep)
            for tkey, tlabel, belt, speed, kind, colour, tyear, cost, upkeep, pfac in TIERS]
