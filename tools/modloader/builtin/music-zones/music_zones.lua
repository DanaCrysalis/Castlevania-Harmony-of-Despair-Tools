-- Music zones: places in a level that change the music when a player walks in (the Level Editor's Music zones layer).
-- Research: docs/research/MUSIC_SWITCH.md; the zones: tools/hodlib/musiczones.py.
--
-- The Mod Loader writes the installed chapters' zones into the data file "zones" at each start:
--   {"stages": {"stage31_99": [{"x": 256, "y": 192, "w": 512, "h": 384, "cue": "BGM_DLC01_05"}, ...]}}
-- (stage pixels, y down, the Level Editor's frame). A player is in a zone where its feet are (p.feet_x / p.feet_y:
-- the middle of its box's bottom edge, the point it stands on; p.y is its box's centre, about half its height
-- higher, so a thin zone along a floor would miss it; game-checked 2026-12-04 on three characters). When one of
-- this machine's players goes into a zone (from outside it, or from another zone), the music switches to the
-- zone's track with hod.music: the game's own switch, which does nothing when that track is already playing, so
-- walking back and forth never restarts it. Standing in a zone does nothing more: a boss fight's music, once it
-- starts, is never taken back by the zone the player stands in; walking into another zone during the fight does
-- switch it away (game-checked 2026-12-04: keep zones out of boss rooms).
-- Where zones overlap, the one listed last (drawn on top in the editor) counts.
-- Each machine plays its own music: online, a zone changes the music only for the player who walked in. With two
-- players on one machine, the last one to enter a zone picks the track.
-- Needs from the HoD proxy: hod.music and hod.stage (2026-12-02). An older proxy has neither: the zones do nothing.
-- A proxy without the feet fields (before 2026-12-04): p.x / p.y.

local Z = hod.data("zones")
local STAGES = Z and Z.stages

local zones       -- this stage's zones as plain tables {x0, y0, x1, y1, cue}, false: none here, nil: not read yet
local inside = {} -- player -> the zone it was in at its last update (nil: none)
local want        -- the track asked for that the game hasn't taken yet ("not now": the intro, a jingle, a switch)
local has_feet   -- the proxy knows the feet fields (nil: not tried yet; false: an older proxy, p.x / p.y)

local function feet(p)
  if has_feet ~= false then   -- (hod.get raises on a field the proxy doesn't know; p.feet_x would only be nil)
    local ok, x = pcall(hod.get, p, "feet_x")
    if ok then
      has_feet = true
      return x, hod.get(p, "feet_y")
    end
    has_feet = false
  end
  return p.x, p.y
end

hod.on("stage_start", function()
  zones, inside, want = nil, {}, nil
end)

local function stage_zones()
  if zones ~= nil then return zones end
  local name = hod.stage()
  if not name then return false end   -- (no stage name yet: asked again at the next update)
  local list = STAGES and STAGES[name]
  zones = false
  if list and #list > 0 then
    zones = {}
    for i = 1, #list do
      local z = list[i]
      zones[i] = {z.x, z.y, z.x + z.w, z.y + z.h, z.cue}
    end
  end
  return zones
end

local function zone_at(zs, x, y)
  for i = #zs, 1, -1 do   -- (the last one listed wins where zones overlap)
    local z = zs[i]
    if x >= z[1] and x < z[3] and y >= z[2] and y < z[4] then return i end
  end
  return nil
end

hod.on("after_update", function(p, dt)
  if not hod.music or not hod.stage or not p.is_local then return end
  local zs = stage_zones()
  if not zs then return end
  local x, y = feet(p)
  if not x or not y then return end
  local at = zone_at(zs, x, y)
  if at ~= inside[p] then
    inside[p] = at
    if at then want = zs[at][5] end   -- (walked into a zone: its track; walking out keeps the music as it is)
  end
  if want then
    local r = hod.music(want)   -- true: switching (or already playing); false: no such track here; nil: not now
    if r ~= nil then want = nil end
  end
end)
