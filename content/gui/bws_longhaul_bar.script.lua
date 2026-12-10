-- Main-toolbar button "Conveyors", next to Roads and Warehouses.
--
-- The game builds its toolbar from React-style recipes whose adjacent leaf recipes are private. This script puts a
-- button into the Roads group and a "Conveyors" tab into the construction window by wrapping three recipes. Every
-- step is checked first and every change runs under pcall: if anything about the game's layout is not as expected, the
-- script changes nothing, logs one line, and the Conveyors tab in the Roads menu (menu_categories/) is used instead.
local ID = "bws_longhaul"
local BUTTON = "menu.construction." .. ID
local TAB = "bws_longhaul_build"
local ICON = "bws_longhaul::/gui/bws_longhaul_tool.tga"
local LOG = "[Longhaul] "

-- recipe offsets from the exported root recipes (checked against the game's own layout in install)
local BUTTON_OFFSET, GROUP_OFFSET, ROOT_SPAN = 8, 9, 15

local function tabOf(category)
	local wanted = "menu.construction." .. tostring(category.id) .. "." .. TAB
	for position, sublist in ipairs(category.getSublists()) do
		if sublist.tabId == wanted then
			return position, sublist
		end
	end
end

-- construction window: append our own category built from the tab the game made for us in the Roads menu
local function addCategory(categories)
	if type(categories) ~= "table" or type(categories[1]) ~= "table" or type(categories[2]) ~= "table"
		or categories[1].id ~= "road" or categories[2].id ~= "rail" then
		return nil
	end
	local roads
	for index, category in ipairs(categories) do
		if type(category) ~= "table" then
			return nil
		end
		if category.id == ID then
			return index
		end
		if category.id == "roads" then
			roads = category
		end
	end
	if roads == nil or type(roads.getSublists) ~= "function" then
		return nil
	end
	local position, tab = tabOf(roads)
	if tab == nil or type(tab.getDefinitions) ~= "function" then
		return nil
	end
	local index = #categories + 1
	local lists = {
		{ name = _("Search..."), tabId = BUTTON .. ".search", isSearchTab = true, getDefinitions = tab.getDefinitions },
		{ name = tab.name, icon = tab.icon, tabId = BUTTON .. ".build", getDefinitions = tab.getDefinitions },
	}
	categories[index] = {
		id = ID,
		name = _("LH_MENU"),
		styleClass = "construction-menu-category",
		dynamic = false,
		getSublists = function() return lists end,
	}
	table.remove(roads.getSublists(), position)   -- one home for the conveyor types
	return index
end

-- toolbar: copy of the button group with our button before Warehouses (or right after Roads)
local function addButton(props)
	if type(props) ~= "table" or type(props.props) ~= "table" then
		return props
	end
	local group = props.props[1]
	if type(group) ~= "table" or type(group.buttonData) ~= "table" then
		return props
	end
	local after, roads, before
	for index, button in ipairs(group.buttonData) do
		if button.id == BUTTON then
			return props
		end
		if button.id == "menu.construction.roads" then
			after, roads = index + 1, button
		elseif button.id == "menu.construction.warehouse" then
			before = index
		end
	end
	if roads == nil then
		return props
	end
	local buttons = { table.unpack(group.buttonData) }
	table.insert(buttons, before or after, { id = BUTTON, gameCtx = roads.gameCtx })
	local newGroup, newProps, list = {}, {}, { table.unpack(props.props) }
	for key, value in pairs(group) do newGroup[key] = value end
	for key, value in pairs(props) do newProps[key] = value end
	newGroup.buttonData = buttons
	list[1] = newGroup
	newProps.props = list
	return newProps
end

local installed = false

local function install()
	if installed then
		return
	end
	local react = ug_require("::/gui/main/react.lua")
	local builtin = ug_require("::/gui/main/builtin.lua")
	local bar = ug_require("::/gui/game_bar/game_bar.tl")
	local window = ug_require("::/gui/construction/construction.tl")

	local first = react.GetRecipeId(bar.MainRadialMenu)
	local last = react.GetRecipeId(bar.GameBar)
	local windowId = react.GetRecipeId(window)
	local internals = _react
	if not first or not last or last - first ~= ROOT_SPAN or not windowId or type(internals) ~= "table"
		or type(internals.recipes) ~= "table" or type(internals.recipeReplace) ~= "table"
		or type(internals.originalRecipeFn) ~= "table" then
		print(LOG .. "toolbar layout not as expected; the Conveyors tab stays in the Roads menu")
		return
	end
	local buttonId, groupId, listId = first + BUTTON_OFFSET, first + GROUP_OFFSET, windowId - 1
	local previousButton = internals.recipeReplace[buttonId] or internals.originalRecipeFn[buttonId]
	local previousGroup, previousList = internals.recipes[groupId], internals.recipes[listId]
	if type(previousButton) ~= "function" or type(previousGroup) ~= "function" or type(previousList) ~= "function" then
		print(LOG .. "toolbar recipes missing; the Conveyors tab stays in the Roads menu")
		return
	end

	local tabIndex, pending = nil, false
	local function openTab()
		if tabIndex then
			pending = false
			api.gui.fireReactEvent("constructionMenuSetTab", { tabIndex = tabIndex, allowStacking = false })
		end
	end

	local buttonRecipe = react.RegisterRecipe("BwsLonghaulConstructionButton", function(param)
		react.setMouseTransparent(true)
		local ref = react.useNodeRef()
		react.useInputAction("ACTION_CLICK", react.iaForward(ref))
		react.onStep(function()
			if pending then openTab() end
		end)
		return builtin.BoxLayout {
			children = {
				builtin.ToolButton(react.ref(ref), {
					meta = { id = BUTTON, tooltip = _("LH_MENU") },
					content = builtin.ImageView { path = ICON, scaling = builtin.type.ImageViewScaling.AutoFit },
					toolName = "Construction",
					toolVariant = ID,
					toolStack = param.gameCtx.toolStack,
					showFn = function()
						api.gui.byId.setVisible("menu.construction.react", true)
						pending = true
						openTab()
					end,
					hideFn = function()
						pending = false
						react.fireEvent(nil, "closeConstructionWindow")
					end,
				}),
			},
		}
	end)

	internals.recipeReplace[buttonId] = function(...)
		local param = select(-1, ...)
		if type(param) == "table" and param.id == BUTTON then
			return buttonRecipe(...)
		end
		return previousButton(...)
	end

	internals.recipes[groupId] = function(ctx, props)
		local ok, changed = pcall(addButton, props)
		return previousGroup(ctx, ok and changed or props)
	end

	internals.recipes[listId] = function(ctx, props)
		local original = react.useStateLazy
		react.useStateLazy = function(generate)
			return original(function(...)
				local value = generate(...)
				local ok, index = pcall(addCategory, value)
				if ok and index then
					tabIndex = index
					print(LOG .. "toolbar category registered at index " .. index)
				elseif not ok then
					print(LOG .. "toolbar category skipped: " .. tostring(index))
				end
				return value
			end)
		end
		local ok, result = pcall(previousList, ctx, props)
		react.useStateLazy = original
		if not ok then
			error(result, 0)
		end
		return result
	end
	installed = true
end

function data()
	return { install = install }
end
