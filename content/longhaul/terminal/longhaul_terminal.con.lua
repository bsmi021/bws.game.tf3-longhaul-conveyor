function data()
	return {
		configureHudIconsScript = {
			fileName = "::/gui/construction/construction_desc_hud_icons.script@configureStationHudIconsFn",
			params = { cargo = true, },
		},
		namePrefix = _("LH_TERMINAL_NAME"),
		subConstructionNamePrefix = "{constructionName}",
		description = {
			name = _("LH_TERMINAL_NAME"),
			description = _("LH_TERMINAL_DESC"),
			icon = "longhaul_terminal.tga",
			previewIcon = "longhaul_terminal_preview.tga",
			attributes = {
				noise = { 3, -1 },
				pollution = { 3, -1 },
				maintenanceCost = { 6000, -1 },
				cost = { 40000, -1 },
			},
			cargoTypeSet = {
				cargoClassesIncluded = { "UNIVERSAL", },
			},
		},
		soundConfig = {
			soundSet = { name = "" },
			builderAudioRes = "::/gui/construction/sound/buildoze_construction_large.builder_audio",
		},
		availability = { yearFrom = 1880, yearTo = 0, },
		order = 100,
		params = {
			{   -- belt type of the stub at the gate: match the belt you will connect (Light is the only one before 1925)
				key = "lh_belt_type",                  -- number of the chosen value, counted from 1; "lh_belt" was the old, misread one
				name = _("LH_PARAM_BELT"),
				values = { _("LH_TIER_LIGHT"), _("LH_TIER_STANDARD"), _("LH_TIER_HIGH"), },
				defaultIndex = 1,
			},
		},
		updateScript = {
			fileName = "longhaul_terminal.script@updateFn",
			params = {
				catchmentRadius = 120,
				beltTemplates = {
					"bws_longhaul::/longhaul/longhaul_light.street_template",
					"bws_longhaul::/longhaul/longhaul.street_template",
					"bws_longhaul::/longhaul/longhaul_high.street_template",
				},
			},
		},
		menuCategory = {
			categories = {
				{ category = "bws_longhaul_build", order = 100, },
				{ category = "road_buildings", order = 9100, },
			},
		},
	}
end
