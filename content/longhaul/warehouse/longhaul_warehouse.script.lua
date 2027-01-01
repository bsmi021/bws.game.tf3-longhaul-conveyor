local transf = require "::/scripts/mat4.tl"
local vec3 = require "::/scripts/vec3.tl"

-- Longhaul warehouses, ground level. Metres; the open front and the road side face -y.
--
-- They are native game warehouses: a subconstruction with `warehouse = {}` and STORAGE_STOCK stocks, the same keys the
-- base warehouse uses. The game does the storing, the stock window and the statistics. Cargo stations serve what holds a stock
-- list in their catchment area ("no warehouse, industry or town building is in the catchment area", says the base game).
--
-- One stock per bay and one cargo type per bay at a time. A stock's tag names its bay (TAG + bay, sparse as the base slot ids): the "fix cargo type" button in
-- the stock window writes params.tagToCargoType[tag] and rebuilds the construction, so updateFn has to pass it on.

local X, FRONT, BACK = 19.5, -18.0, 14.5      -- half width and depth of the paved site
local HEIGHT = 9.0
local TAG = 1000

--Begin Generated
local bays = {
	bulk = {
		{ cargoClass = "BULK", position = { -12.4, 1.9 }, places = { { -12.4, 0.6, 0, 180 }, }, },
		{ cargoClass = "BULK", position = { 0, 1.9 }, places = { { 0, 0.6, 0, 180 }, }, },
		{ cargoClass = "BULK", position = { 12.4, 1.9 }, places = { { 12.4, 0.6, 0, 180 }, }, },
	},
	unit = {
		{ cargoClass = "GOODS", position = { -13.95, 1.9 }, places = { { -16.05, 12.6, 1.1, -90 }, { -11.85, 12.6, 1.1, -90 }, { -16.05, 1.4, 1.1, -90 }, { -11.85, 1.4, 1.1, -90 }, }, },
		{ cargoClass = "GOODS", position = { -4.65, 1.9 }, places = { { -6.75, 12.6, 1.1, -90 }, { -2.55, 12.6, 1.1, -90 }, { -6.75, 1.4, 1.1, -90 }, { -2.55, 1.4, 1.1, -90 }, }, },
		{ cargoClass = "FLATBED", position = { 4.65, 1.9 }, places = { { 2.55, 12.6, 1.1, -90 }, { 6.75, 12.6, 1.1, -90 }, { 2.55, 1.4, 1.1, -90 }, { 6.75, 1.4, 1.1, -90 }, }, },
		{ cargoClass = "FLATBED", position = { 13.95, 1.9 }, places = { { 11.85, 12.6, 1.1, -90 }, { 16.05, 12.6, 1.1, -90 }, { 11.85, 1.4, 1.1, -90 }, { 16.05, 1.4, 1.1, -90 }, }, },
	},
}
--End Generated

local function site()
	return { { -X, FRONT, 0 }, { X, FRONT, 0 }, { X, BACK, 0 }, { -X, BACK, 0 } }
end

function data()
	return {
		updateFn = function(captureParams, params)
			local result = { models = {} }
			local pinned = params.tagToCargoType or {}

			local store = {
				models = { { id = captureParams.shell, transf = transf.identity() }, },
				laneLists = {},
				stocks = {},
				emissionEmitter = {},
				warehouse = {},
			}

			for bay, config in ipairs(bays[captureParams.family]) do
				local tag = TAG + bay
				-- the models that show this bay's cargo; load indicators are 0-based indexes into models
				local indicators = {}
				for _, place in ipairs(config.places) do
					indicators[#indicators + 1] = #store.models
					store.models[#store.models + 1] = {
						id = captureParams.indicator,
						transf = transf.rotZYXTransl(vec3.degToRad(place[4], 0, 0), vec3.new(place[1], place[2], place[3])),
					}
				end
				store.stocks[bay] = {
					type = "STORAGE_STOCK",
					cargoTypes = {
						cargoClassesIncluded = { config.cargoClass },
						cargoTypesExcluded = captureParams.excluded,
					},
					cargoType = pinned[tag],
					mixedTypes = false,
					capacity = captureParams.bayCapacity,
					loadSpeedModifier = captureParams.loadSpeed,
					loadIndicators = indicators,
					tag = tag,
					position = { config.position[1], config.position[2], 0 },
				}
			end

			-- footpaths round the forecourt, linked to the road as at the base warehouse: this is how a catchment area reaches it
			store.laneLists[1] = {
				nodes = {
					{ { -17.0, -16.0, 0.0 }, { 34.0, 0.0, 0.0 }, 4.0 },
					{ { 17.0, -16.0, 0.0 }, { 34.0, 0.0, 0.0 }, 4.0 },

					{ { -17.0, -12.0, 0.0 }, { 34.0, 0.0, 0.0 }, 4.0 },
					{ { 17.0, -12.0, 0.0 }, { 34.0, 0.0, 0.0 }, 4.0 },

					{ { 17.0, -16.0, 0.0 }, { 0.0, 4.0, 0.0 }, 4.0 },
					{ { 17.0, -12.0, 0.0 }, { 0.0, 4.0, 0.0 }, 4.0 },
				},
				transportModes = { "PERSON" },
				linkable = true,
			}

			store.terrainAlignmentLists = { { type = "EQUAL", faces = { site() } }, }
			store.groundFaces = {
				{
					face = site(),
					modes = { { type = "FILL", key = "::/stations/shared/industry_floor.gtex" }, },
					loop = true,
				},
			}
			store.colliders = {
				{
					type = "BOX",
					transf = transf.transl(vec3.new(0, (FRONT + BACK) / 2, HEIGHT / 2)),
					params = { halfExtents = { X, (BACK - FRONT) / 2, HEIGHT / 2 } },
				},
			}
			store.metadata = { emissions = { { noise = 10, pollution = 25 }, { noise = 20, pollution = 50 }, } }

			result.subconstructions = { store }
			result.snapPoint = {
				transf = transf.transl(vec3.new(0, FRONT - 6, 0)),     -- 8 m ahead of the front path, as the base warehouse
				snapToBaseEdgeTypes = { "STREET" },
			}
			result.cost = captureParams.cost
			result.maintenanceCost = captureParams.upkeep
			return result
		end,
	}
end
