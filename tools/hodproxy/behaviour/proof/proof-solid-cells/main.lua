-- proof-solid-cells: script-made solid terrain (spec "Solid cells", Dana's request 1), a stand-in for Order of
-- Ecclesia's Cubus without its art or glyph. A new press of Y (0x40 in p.held) by this machine's live player forms a
-- block 24 px in front of the body centre, 8 px up, its column snapped to the 16 px grid; it flashes for 14 updates,
-- falls (0.4 px per update squared, at most 8 px per update, 1 px steps), lands on the stage floor or on another landed
-- block (so blocks stack), stands 150 updates, crumbles 14 and goes. While it stands, its 16x16 cell is solid for every
-- walker (hod.solid_box, owned by the player who made it); when the block under it goes, it falls again and keeps the
-- standing time it had used. The proof draws nothing (Dana's glyph brings the art): watch hodproxy.log ("landed",
-- "fell again", "crumbled") and stand on the blocks.
-- Times are the player's own updates (one per frame). Each machine runs its own copy: the press is this machine's.
-- Dana's writeup CUBUS_TECHNICAL.md §5 is the state machine; the "landed block below" test uses this script's own list
-- first (exact) and the game's floor probe hod.floor_push second, which also sees other mods' cells and the stage.
local BTN = 0x40
local FLASH, STAY, CRUMBLE, MAX_FALL = 14, 150, 14, 240
local GRAVITY, MAX_VY = 0.4, 8
local MAX_BLOCKS = 16

local blocks = {}       -- {owner, x, y, vy, phase, t, aux, landed, solid}
local last_held = {}    -- per player index

local function below(b)   -- another landed block whose top the probe (bottom + 1) is in
  local probe = b.y + 9
  for _, o in ipairs(blocks) do
    if o ~= b and o.landed and math.abs(o.x - b.x) < 16 and probe >= o.y - 8 and probe < o.y + 8 then return o end
  end
end

local function on_floor(x, y)   -- the stage's floor push-out at the probe (also counts ledges and every solid cell)
  local push = hod.floor_push(x, y)
  return push ~= nil and push ~= 0
end

local function set_solid(b, on)
  if on then
    -- the rest of its standing time plus a margin: the cell holds even if the frame marks run ahead of its updates
    local n = hod.solid_box(b.owner, b.x - 8, b.y - 8, b.x + 8, b.y + 8, STAY - b.t + 2)
    if n == 0 and b.solid ~= false then hod.log("info", "solid-cells: the cell is not empty, not solid", b.x, b.y) end
    b.solid = n > 0
  elseif b.solid then
    hod.solid_clear(b.owner, b.x - 8, b.y - 8, b.x + 8, b.y + 8)
    b.solid = nil
  end
end

local function phase(b, ph, t)
  b.phase, b.t = ph, t or -1
end

local function step(b)
  if b.phase == 0 then   -- forming
    if b.t >= FLASH then b.vy, b.aux = 0, 0 phase(b, 1) end
  elseif b.phase == 1 then   -- falling
    b.vy = math.min(b.vy + GRAVITY, MAX_VY)
    local landed = false
    for _ = 1, math.ceil(b.vy) do
      local o = below(b)
      if o then b.y, landed = o.y - 16, true break end
      if on_floor(b.x, b.y + 9) then landed = true break end
      b.y = b.y + 1
    end
    if landed or b.t >= MAX_FALL then
      -- snapped so its bottom is flush on the 16-px top the probe found (the probe is 1 px below the bottom, so the
      -- block stops 1 px high, or at a fraction): exactly one cell, and the stack above stays on the grid
      b.y = math.floor((b.y + 9) / 16) * 16 - 8
      b.landed, b.vy = true, 0
      phase(b, 2, b.aux - 1)
      set_solid(b, true)   -- (solid from the update it lands)
      hod.log("info", "solid-cells: landed", b.x, b.y)
    end
  elseif b.phase == 2 then   -- standing
    if not below(b) and not on_floor(b.x, b.y + 9) then
      b.aux, b.landed = b.t, false
      set_solid(b, false)
      phase(b, 1)
      hod.log("info", "solid-cells: fell again", b.x, b.y)
    elseif b.t >= STAY then
      b.landed = false
      set_solid(b, false)
      phase(b, 3)
    else
      set_solid(b, true)   -- (a refresh each update: the owner's own cell gets the new time)
    end
  elseif b.phase == 3 and b.t >= CRUMBLE then   -- crumbling
    hod.log("info", "solid-cells: crumbled", b.x, b.y)
    return false
  end
  b.t = b.t + 1
  return true
end

hod.on("after_update", function(p)
  local held = p.held or 0
  local fresh = held & BTN ~= 0 and (last_held[p.index] or 0) & BTN == 0
  last_held[p.index] = held
  if fresh and p.is_local and p.alive and #blocks < MAX_BLOCKS then
    local dir = p.facing == -1 and -1 or 1
    local x = math.floor((p.x + dir * 24) / 16) * 16 + 8
    blocks[#blocks + 1] = {owner = p, x = x, y = p.y - 8, vy = 0, phase = 0, t = 0, aux = 0, landed = false}
  end
  local keep = {}
  for _, b in ipairs(blocks) do
    if b.owner == p then
      if step(b) then keep[#keep + 1] = b end
    else
      keep[#keep + 1] = b
    end
  end
  blocks = keep
end)

hod.on("stage_start", function() blocks, last_held = {}, {} end)   -- (the engine clears the cells itself)
