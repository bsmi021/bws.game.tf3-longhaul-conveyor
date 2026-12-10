-- Longhaul belt, light tier. Written by tools/build_belts.py from tools/tiers.py - edit those, not this file.
-- Two lanes only Longhaul sections may use: left lane runs back, right lane runs forward.
function data()
return {
	availability = {
		yearFrom = 1880,
		yearTo = 0,
	},
	borderGroundTex = "::/infrastructure/street/shared/old_country_border.gtex",
	cost = 80,
	country = true,
	defaultWithCrosswalk = false,
	description = {
		description = _("LH_BELT_DESC_LONGHAUL_LIGHT"),
		icon = "::/infrastructure/street/country/country_old_small.tga",
		name = _("LH_BELT_NAME_LONGHAUL_LIGHT"),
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
			speed = 3.0,
			transportModes = { "TRUCK", },
			width = 2,
		},
		{
			forward = true,
			height = 0,
			offset = 0,
			speed = 3.0,
			transportModes = { "TRUCK", },
			width = 2,
		},
	},
	maintenanceCost = 12,
	-- rules v0 (RULES.md), verified in game: slope is a plain grade, radius is metres.
	maxSlopeBuild = 0.25,
	maxSlope = 0.28,
	maxSlopeShape = 0.30,
	minCurveRadiusBuild = 120,
	minCurveRadius = 80,
	menuCategory = {
		categories = {
			{
				category = "bws_longhaul_build",
				filterCategories = { },
				order = 100,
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
