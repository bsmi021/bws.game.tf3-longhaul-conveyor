-- Look of the Longhaul line: an old country road bed; the twin belt as a 1.24 m piece every 1 m (overlapping, so
-- curves stay closed: street assets cannot bend) and one stand set (idlers, sleeper, legs, posts) every 4 m.
-- Belt and lamps are placed on bridges too (placeOnBridge), so an elevated line looks like the ground line on any bridge type.
function data()
return {
	roadType = "STREET",
	categoryList = {
		categories = { "bws_longhaul", },
	},
	materials = {
		streetPaving = {
			name = "::/infrastructure/street/country/mat/country_old_medium_paving.mtl",
			size = { 6.0, 6.0 },
		},
	},
	assets = {
		-- The asset stands beside the road axis with +y pointing to it; the mesh is authored offset by that distance,
		-- so each placement centres both belts on the road.
		["bws_longhaul_belt"] = {
			name = "/longhaul/belt_module.mdl",
			offset = 0.5,
			distance = 1.0,
			prob = 1.0,
			offsetOrth = 0.0,
			randRot = false,
			oneSideOnly = true,
			alignToElevation = true,
			avoidFaceEdges = false,
			placeOnBridge = true,
		},
		["bws_longhaul_stand"] = {
			name = "/longhaul/belt_stand.mdl",
			offset = 2.0,
			distance = 4.0,
			prob = 1.0,
			offsetOrth = 0.0,
			randRot = false,
			oneSideOnly = true,
			alignToElevation = true,
			avoidFaceEdges = false,
			placeOnBridge = true,
		},
		-- Lamp mast every 24 m at the outer handrail line; night-only spot light (17:30-06:30, as base street lights).
		["bws_longhaul_lamp"] = {
			name = "/longhaul/belt_lamp.mdl",
			offset = 2.0,
			distance = 24.0,
			prob = 1.0,
			offsetOrth = 0.0,
			randRot = false,
			oneSideOnly = true,
			alignToElevation = true,
			avoidFaceEdges = true,
			placeOnBridge = true,
		},
	},
	priority = 5,
}
end
