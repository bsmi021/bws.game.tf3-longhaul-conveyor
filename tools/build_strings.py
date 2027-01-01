"""Writes strings.json (mod root) from tools/strings_parts.json and tools/tiers.py.

Data files (.mdl, street templates) call only _("ONE_KEY") - no concatenation or string.format, as in the base game -
so every belt and section gets its own full key here, composed per language from the translated parts:
  LH_BELT_NAME_<FILE>, LH_BELT_DESC_<FILE>, LH_SEC_NAME_<STEM>, LH_SEC_DESC_<STEM>.
The plain parts used directly by the game (menu, terminal, option, tier names) are copied through.
"""
import json
import pathlib

import tiers

TOOLS = pathlib.Path(__file__).resolve().parent
OUT = TOOLS.parent / "strings.json"
PASS_THROUGH = ("LH_MENU", "LH_TERMINAL_NAME", "LH_TERMINAL_DESC", "LH_PARAM_BELT",
                "LH_TIER_LIGHT", "LH_TIER_STANDARD", "LH_TIER_HIGH", "LH_BRIDGE_NAME")
MAX_SLOPE_PCT, MIN_RADIUS = 28, 80


def belt_key(kind, file):
    return "LH_BELT_%s_%s" % (kind, file.upper())


def section_key(kind, stem):
    return "LH_SEC_%s_%s" % (kind, stem.upper())


def main():
    parts = json.loads((TOOLS / "strings_parts.json").read_text(encoding="utf8"))
    out = {}
    for lang, p in parts.items():
        for k, v in p.items():
            assert v.count("%s") == parts["en"][k].count("%s"), (lang, k)
        s = {k: p[k] for k in PASS_THROUGH}
        for b in tiers.belts():
            s[belt_key("NAME", b["file"])] = "%s - %s" % (p["LH_BELT"], p[b["tier_key"]])
            s[belt_key("DESC", b["file"])] = p["LH_BELT_DESC"] % (b["speed"], MAX_SLOPE_PCT, MIN_RADIUS)
        for m in tiers.models():
            s[section_key("NAME", m["stem"])] = "%s %s - %s" % (p[m["name_key"]], m["width_label"], p[m["tier_key"]])
            s[section_key("DESC", m["stem"])] = "%s\n%s" % (
                p[m["desc_key"]], p["LH_SECTION_STATS"] % (m["width_mm"], m["speed"], m["capacity"]))
        for w in tiers.warehouses():
            s[w["name_key"]] = p[w["name_key"]]
            s[w["desc_key"]] = p[w["desc_key"]] % (len(w["bays"]), w["bay_capacity"])
        out[lang] = s
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf8", newline="\n")
    print("strings.json:", len(out), "languages,", len(out["en"]), "keys each")


if __name__ == "__main__":
    main()
