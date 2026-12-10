-- Longhaul conveying section. Written by tools/make_sounds.py.
-- A belt runs at one speed, so both tracks fade in with the first few percent of speed and then stay level.
-- Short reference distance: a line holds hundreds of sections, the sound should only be heard close by.
local soundsetutil = require "::/scripts/soundsetutil.lua"

function data()

local data = soundsetutil.makeSoundSet()

soundsetutil.addTrackParam01(data, "longhaul_section/belt_drive.wav", 8.0,
		{ { 0.0, 0.0 }, { 0.15, 0.6 }, { 1.0, 0.6 } },
		{ { 0.0, 0.85 }, { 1.0, 1.1 } }, {"vehicle", "speed01"})

soundsetutil.addTrackParam01(data, "longhaul_section/idlers.wav", 8.0,
		{ { 0.0, 0.0 }, { 0.15, 0.45 }, { 1.0, 0.45 } },
		{ { 0.0, 0.8 }, { 1.0, 1.15 } }, {"vehicle", "speed01"})

return data

end
