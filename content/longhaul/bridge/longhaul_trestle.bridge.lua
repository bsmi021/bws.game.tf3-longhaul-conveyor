-- Longhaul Steel Trestle: plate girder deck on steel bents, for elevated Longhaul belts. Written by tools/build_bridge.py.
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
			spanLength = 4.0,
			headHeight = 1.6,
			legHeight = 3.0,
			footHeight = 0.6,
			girderDepth = 1.07,
		},
	},
}
end
