local transf = require "::/scripts/mat4.tl"
local vec3 = require "::/scripts/vec3.tl"
local constructionutil = require "::/scripts/construction/constructionutil.lua"
local laneutil = require "::/scripts/construction/laneutil.lua"

-- Longhaul terminal, ground level. Metres; +y runs into the terminal, the belt arrives along x = 0.
--
--   belt stub      (0,-8) -> (0,-6)   snap node at (0,-8): the player drags the line on from here
--   way in         lane x = +1, (1,-6) -> (1,0) -> round the loop to the stop at (0,11)
--   way out        from the stop round the other side of the loop, back along x = -1 to (-1,-6)
--   depot          inside the loop: its way out joins the way in at (5,6), before the stop; its way in leaves the way out at (-5,6)
--                  Not the other way round: new sections then had to turn at the gate to reach this stop, and with several of them
--                  the loop and the turn closed into a ring in which every section waited for the next one, for ever.
--
-- Engine facts this relies on (all of them cost the old conveyor mod a crash or a broken window to learn):
--   * lanes of the loop are forwardOnly, otherwise a section just reverses at the stop instead of going round;
--   * the station pool has no edges: an edge that is both a waiting edge and a pool edge trips an assertion;
--   * every terminal needs cargoTransferSpeeds, the station window reads the cargo class from it;
--   * depot lane lists are ordered way out, then way in.
-- Lane list nodes: every curve adds two nodes (laneutil.addPoints), so curve k owns nodes 2k and 2k+1.

local GATE_Y = -6
local SNAP_Y = -8

local function layout(z)
	return {
		belt = {
			{ { 0.0, SNAP_Y, z }, { 0.0, GATE_Y, z }, },
		},
		vehicleIn = {
			{ { 1.0, GATE_Y, z }, { 1.0, 0.0, z }, },
			{ { 1.0, 0.0, z }, { 1.0, 2.5, z }, { 5.0, 3.5, z }, { 5.0, 6.0, z }, },
			{ { 5.0, 6.0, z }, { 5.0, 8.76, z }, { 2.76, 11.0, z }, { 0.0, 11.0, z }, },
		},
		vehicleOut = {
			{ { 0.0, 11.0, z }, { -2.76, 11.0, z }, { -5.0, 8.76, z }, { -5.0, 6.0, z }, },
			{ { -5.0, 6.0, z }, { -5.0, 3.5, z }, { -1.0, 2.5, z }, { -1.0, 0.0, z }, },
			{ { -1.0, 0.0, z }, { -1.0, GATE_Y, z }, },
		},
		cargo = {
			{ { 3.0, 8.2, z }, { -3.0, 8.2, z }, },
		},
		depotEnter = {
			{ { -5.0, 6.0, z }, { -5.0, 5.0, z }, { -3.6, 4.4, z }, { -1.6, 4.4, z }, },
		},
		depotLeave = {
			{ { 1.6, 4.4, z }, { 3.6, 4.4, z }, { 5.0, 5.0, z }, { 5.0, 6.0, z }, },
		},
	}
end

local function rectangle(x0, x1, y0, y1)
	return { { x0, y0, 0 }, { x1, y0, 0 }, { x1, y1, 0 }, { x0, y1, 0 } }
end

function data()
	return {
		updateFn = function(captureParams, params)
			local result = {}
			local curves = layout(0)

			local station = { laneLists = {}, groundFaces = {}, tag = 1000 }
			-- every subconstruction needs a models list (the game reads it as a required key), even if empty
			local depot = { laneLists = {}, groundFaces = {}, models = {}, tag = 0 }

			-- the belt stub with its snap node
			-- lh_belt_type: the chosen option, counted from 1. Terminals built up to revision 2 do not have it. They keep the belt
			-- they were built with: lh_belt was read one too high (1 = Standard, 2 = High, 3 = Standard), none at all = Standard.
			local belts = captureParams.beltTemplates
			local beltType = belts[params.lh_belt_type or (params.lh_belt or 1) + 1] or belts[2]
			constructionutil.addEdges(curves.belt, result, "STREET", { type = beltType }, false, { 0 }, { 0 })

			-- station lane lists: 0 cargo waiting edge, 1 way in, 2 way out
			table.insert(station.laneLists, laneutil.createLane(curves.cargo, { "PERSON", "CARGO" }, 5, 4, true))
			local laneIn = laneutil.createLane(curves.vehicleIn, { "TRUCK" }, 12, 2, false)
			laneIn.forwardOnly = true
			local laneOut = laneutil.createLane(curves.vehicleOut, { "TRUCK" }, 12, 2, false)
			laneOut.forwardOnly = true
			table.insert(station.laneLists, laneIn)
			table.insert(station.laneLists, laneOut)

			station.station = {
				tag = 1,
				terminals = {
					{
						tag = 0,
						passengers = false,
						cargo = true,
						personEdges = { { 0, 0 }, },
						personNodes = { { 0, 1 }, },
						vehicleNode = { 2, 0 },            -- first node of the way out = the stop at (0,11)
						transportModes = { "TRUCK" },
						capacity = 40,
						cargoTransferSpeeds = {
							{
								cargoTypeSet = { cargoClassesIncluded = { "UNIVERSAL" }, },
								loadSpeedModifier = 1,
							},
						},
					},
				},
				pool = { edges = { }, capacity = 200 },
				catchmentAreas = { { position = { 0, 0, 0 }, radius = captureParams.catchmentRadius } },
			}

			-- depot lane lists: 0 way out, 1 way in
			local leave = laneutil.createLane(curves.depotLeave, { "TRUCK" }, 12, 2, false)
			leave.forwardOnly = true
			local enter = laneutil.createLane(curves.depotEnter, { "TRUCK" }, 12, 2, false)
			enter.forwardOnly = true
			table.insert(depot.laneLists, leave)
			table.insert(depot.laneLists, enter)
			depot.depot = {
				capacity = 10,
				transportModes = { "TRUCK" },
				inNodes = { { 1, 1 } },                    -- end of the way in
				outNodes = { { 0, 0 } },                   -- start of the way out
				catchmentArea = { radius = 400, position = { 0, 0, 0 } },
				maintenancePool = 12,
				filterTags = { "bws_longhaul" },
			}
			depot.metadata = { emissions = { { noise = 3, pollution = 3 }, { noise = 3, pollution = 3 }, } }
			depot.emissionEmitter = {}
			depot.terrainAlignmentLists = { { type = "EQUAL", faces = {} } }   -- the depot has no footprint of its own

			station.models = {
				{ id = "/longhaul/terminal_hall.mdl", transf = transf.identity() },
			}
			station.terrainAlignmentLists = {
				{
					faces = { rectangle(-7.0, 7.0, -6.0, 12.8) },
					optional = false,
					slopeHigh = 2.5,
					slopeLow = 0.75,
					triangles = { },
					type = "EQUAL",
				},
			}
			station.colliders = {
				{ type = "BOX", transf = transf.transl(vec3.new(0.0, 3.4, 2.5)), params = { halfExtents = { 7.0, 9.4, 2.5 } } },
			}
			station.groundFaces = {
				{
					face = rectangle(-7.0, 7.0, -6.0, 12.8),
					modes = { { type = "FILL", key = "::/stations/shared/industry_floor.gtex" }, },
					loop = true,
				},
			}

			-- the station first, then the depot (as the base heliport, which has hangar + station)
			result.models = {}
			result.subconstructions = { station, depot }
			result.cost = 40000
			result.maintenanceCost = 6000
			return result
		end,
	}
end
