local transf = require "::/scripts/mat4.tl"
local vec3 = require "::/scripts/vec3.tl"

-- Update function of the Longhaul Steel Trestle. Written by tools/build_bridge.py.
-- Input and output as the base bridges use them (infrastructure/bridge/bridgeutil2.lua):
--   params.pillarHeights[i]           pillar frame: z = 0 at the foot, z = height at line level, y = 0 on the axis
--   params.hasAbutment[1/2], params.abutmentHeight[1/2]
--   params.railingIntervals[i]        .length and .lanes[k].offset (deck frame: x along, z = 0 at line level)
--   result.pillarModels[i]            rows of { id, transf }; abutments follow the pillars
--   result.railingModels[i]           the same per interval
-- Pieces are whole-width models on the bridge axis, so no left / middle / right sets.

local function bentRows(p, height)
	local rows = { }
	rows[#rows + 1] = { { id = p.models .. "lh_bent_foot.mdl", transf = transf.transl(vec3.new(0.0, 0.0, 0.0)) } }
	local free = height - p.headHeight - p.footHeight
	if free > 0.05 then
		local count = math.max(1, math.floor(free / p.legHeight + 0.5))
		local scale = free / (count * p.legHeight)
		for n = 1, count do
			rows[#rows + 1] = { {
				id = p.models .. "lh_bent_leg.mdl",
				transf = transf.scaleXYZRotZTransl(vec3.new(1.0, 1.0, scale), 0.0,
					vec3.new(0.0, 0.0, p.footHeight + (n - 1) * scale * p.legHeight)),
			} }
		end
	end
	rows[#rows + 1] = { { id = p.models .. "lh_bent_head.mdl", transf = transf.transl(vec3.new(0.0, 0.0, height)) } }
	return rows
end

local function abutmentRows(p, height)
	local wall = math.max(0.2, height - p.girderDepth)
	local count = math.max(1, math.ceil(wall))
	local scale = wall / count
	local rows = { }
	for n = 1, count do
		rows[n] = { {
			id = p.models .. "lh_abutment.mdl",
			transf = transf.scaleXYZRotZTransl(vec3.new(1.0, 1.0, scale), 0.0, vec3.new(0.0, 0.0, (n - 1) * scale)),
		} }
	end
	return rows
end

local function deckRows(p, interval)
	local lanes = interval.lanes
	local centerY = #lanes % 2 == 0 and 0.5 * (lanes[#lanes / 2].offset + lanes[#lanes / 2 + 1].offset) or lanes[(#lanes + 1) / 2].offset
	local count = math.max(1, math.floor(interval.length / p.spanLength + 0.5))
	local step = interval.length / count
	local rows = { }
	for n = 1, count do
		rows[n] = { {
			id = p.models .. "lh_deck_span.mdl",
			transf = transf.scaleXYZRotZTransl(vec3.new(step / p.spanLength, 1.0, 1.0), 0.0, vec3.new((n - 1) * step, centerY, 0.0)),
		} }
	end
	return rows
end

function data()
	return {
		bridge = {
			updateFn = function(p, params)
				local result = { pillarModels = { }, railingModels = { } }
				for i = 1, #params.pillarHeights do
					table.insert(result.pillarModels, bentRows(p, params.pillarHeights[i]))
				end
				for k = 1, 2 do
					if params.hasAbutment[k] then
						table.insert(result.pillarModels, abutmentRows(p, params.abutmentHeight[k]))
					end
				end
				for i = 1, #params.railingIntervals do
					table.insert(result.railingModels, deckRows(p, params.railingIntervals[i]))
				end
				return result
			end,
		},
	}
end
