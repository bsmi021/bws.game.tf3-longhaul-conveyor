"""Writes the three Longhaul belt street types (Light, Standard, High) from tiers.py.

Speed, era, cost and upkeep come from tiers.BELTS; slope and curve limits are shared (verified in game 2026-12-09:
slope is a plain grade, 0.28 = 28 %; curve radius is metres). Names and descriptions are translation keys (strings.json).
"""
import pathlib

import tiers

ROOT = pathlib.Path(__file__).resolve().parent.parent / "content" / "longhaul"
MAX_SLOPE, MIN_RADIUS = 0.28, 80

TEMPLATE = """-- Longhaul belt, %(tier)s tier. Written by tools/build_belts.py from tools/tiers.py - edit those, not this file.
-- Two lanes only Longhaul sections may use: left lane runs back, right lane runs forward.
function data()
return {
	availability = {
		yearFrom = %(year)s,
		yearTo = 0,
	},
	borderGroundTex = "::/infrastructure/street/shared/old_country_border.gtex",
	cost = %(cost)s,
	country = true,
	defaultWithCrosswalk = false,
	description = {
		description = _("LH_BELT_DESC_%(key)s"),
		icon = "::/infrastructure/street/country/country_old_small.tga",
		name = _("LH_BELT_NAME_%(key)s"),
		previewIcon = "::/infrastructure/street/country/country_old_small_preview.tga",
	},
	emissions = {
		noise = 0,
		pollution = 0,
		pollutionRadius = 0,
		radius = 0,
	},
	fillGroundTex = "::/infrastructure/street/shared/old_country_fill.gtex",
	laneConfigs = {
		{
			forward = false,
			height = 0,
			offset = 0,
			speed = %(speed)s,
			transportModes = { "TRUCK", },
			width = 2,
		},
		{
			forward = true,
			height = 0,
			offset = 0,
			speed = %(speed)s,
			transportModes = { "TRUCK", },
			width = 2,
		},
	},
	maintenanceCost = %(upkeep)s,
	-- rules v0 (RULES.md), verified in game: slope is a plain grade, radius is metres.
	maxSlopeBuild = 0.25,
	maxSlope = %(max_slope)s,
	maxSlopeShape = 0.30,
	minCurveRadiusBuild = 120,
	minCurveRadius = %(radius)s,
	menuCategory = {
		categories = {
			{
				category = "bws_longhaul_build",
				filterCategories = { },
				order = %(order)s,
			},
		},
	},
	modifiers = {
		maxSpeedModifier = 0,
		noiseModifier = 0,
		pollutionModifier = 0,
	},
	priority = 5,
	roadType = "STREET",
	sidewalkFillGroundTex = "::/infrastructure/shared/none.gtex",
	simBuildable = false,
	streetStyle = "/longhaul/longhaul.street",
	builderAudioRes = "::/gui/construction/sound/buildoze_street.builder_audio",
}
end
"""


def main():
    for i, b in enumerate(tiers.belts()):
        text = TEMPLATE % dict(b, key=b["file"].upper(), max_slope=MAX_SLOPE, slope=round(MAX_SLOPE * 100), radius=MIN_RADIUS, order=100 + 10 * i)
        (ROOT / (b["file"] + ".street_template.lua")).write_text(text, encoding="utf8", newline="\n")
        print(b["file"], b["speed"], "m/s from", b["year"], "cost", b["cost"], "upkeep", b["upkeep"])


if __name__ == "__main__":
    main()
