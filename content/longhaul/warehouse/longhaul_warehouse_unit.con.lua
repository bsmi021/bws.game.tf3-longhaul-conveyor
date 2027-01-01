-- Written by tools/build_warehouse.py from tools/tiers.py.
function data()
	return {
		configureHudIconsScript = {
			fileName = "::/gui/construction/construction_desc_hud_icons.script@configureWarehouseHudIconsFn",
		},
		namePrefix = _("LH_WH_UNIT_NAME"),
		description = {
			name = _("LH_WH_UNIT_NAME"),
			description = _("LH_WH_UNIT_DESC"),
			icon = "longhaul_warehouse_unit.tga",
			previewIcon = "longhaul_warehouse_unit_preview.tga",
			attributes = {
				noise = { 10, -1 },
				pollution = { 25, -1 },
				maintenanceCost = { 60000, -1 },
				cost = { 360000, -1 },
			},
			cargoTypeSet = {
				cargoClassesIncluded = { "GOODS", "FLATBED", },
				cargoTypesExcluded = { "::/cargos/passengers/passengers.cargo", "::/cargos/vehicles/vehicles.cargo", "::/cargos/machines/machines.cargo", },
			},
		},
		soundConfig = {
			effects = { select = { "::/warehouses/sound/selected_warehouse.wav", }, },
			soundSet = { name = "::/warehouses/sound/warehouse.snd" },
			builderAudioRes = "::/gui/construction/sound/buildoze_construction_large.builder_audio",
		},
		availability = { yearFrom = 1900, yearTo = 0, },
		order = 120,
		params = { },
		updateScript = {
			fileName = "longhaul_warehouse.script@updateFn",
			params = {
				family = "unit",
				shell = "/longhaul/warehouse_unit.mdl",
				indicator = "::/industries/shared/stock_lane_1.mdl",
				excluded = { "::/cargos/passengers/passengers.cargo", "::/cargos/vehicles/vehicles.cargo", "::/cargos/machines/machines.cargo", },
				bayCapacity = 150,
				loadSpeed = 2.0,
				cost = 360000,
				upkeep = 60000,
			},
		},
		menuCategory = {
			categories = {
				{ category = "bws_longhaul_build", order = 120, },
				{ category = "warehouses", order = 9120, },
			},
		},
	}
end
