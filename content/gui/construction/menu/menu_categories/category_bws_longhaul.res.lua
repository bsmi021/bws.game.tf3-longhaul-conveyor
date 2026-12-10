-- The "Conveyors" tab. It lives in the Roads menu, which is where the game lists street types, and is also what the
-- main-toolbar button (gui/bws_longhaul_bar.script.lua) opens. If that hook cannot install, this tab is all there is.
function data()
	return {
		type = "menu_category",
		data = {
			category = "bws_longhaul_build",
			menu = "ROADS",
			order = 5100,
			name = _("LH_MENU"),
			icon = resolve("category_bws_longhaul.tga"),
		},
	}
end
