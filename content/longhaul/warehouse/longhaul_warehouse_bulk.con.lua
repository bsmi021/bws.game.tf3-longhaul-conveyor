-- Written by tools/build_warehouse.py from tools/tiers.py.
function data()
	return {
		configureHudIconsScript = {
			fileName = "::/gui/construction/construction_desc_hud_icons.script@configureWarehouseHudIconsFn",
		},
		namePrefix = _("LH_WH_BULK_NAME"),
		description = {
			name = _("LH_WH_BULK_NAME"),
			description = _("LH_WH_BULK_DESC"),
			icon = "longhaul_warehouse_bulk.tga",
			previewIcon = "longhaul_warehouse_bulk_preview.tga",
			attributes = {
				noise = { 10, -1 },
				pollution = { 25, -1 },
				maintenanceCost = { 60000, -1 },
				cost = { 360000, -1 },
			},
			cargoTypeSet = {
				cargoClassesIncluded = { "BULK", },
				cargoTypesExcluded = { "::/cargos/passengers/passengers.cargo", },
			},
		},
		soundConfig = {
			effects = { select = { "::/warehouses/sound/selected_warehouse.wav", }, },
			soundSet = { name = "::/warehouses/sound/warehouse.snd" },
			builderAudioRes = "::/gui/construction/sound/buildoze_construction_large.builder_audio",
		},
		availability = { yearFrom = 1900, yearTo = 0, },
		order = 110,
		params = { },
		updateScript = {
			fileName = "longhaul_warehouse.script@updateFn",
			params = {
				family = "bulk",
				shell = "/longhaul/warehouse_bulk.mdl",
				indicator = "/longhaul/warehouse_bay_bulk.mdl",
				excluded = { "::/cargos/passengers/passengers.cargo", },
				bayCapacity = 200,
				loadSpeed = 2.0,
				cost = 360000,
				upkeep = 60000,
			},
		},
		menuCategory = {
			categories = {
				{ category = "bws_longhaul_build", order = 110, },
				{ category = "warehouses", order = 9110, },
			},
		},
	}
end
