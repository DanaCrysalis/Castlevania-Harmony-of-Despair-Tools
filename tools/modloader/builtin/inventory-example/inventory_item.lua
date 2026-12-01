-- Example (not shipped in any mod): an item that goes through the INVENTORY, kept for future items (user 2026-11-30:
-- "keep track of the inventory use code, we will use that later, just not with boots"). The Jump Boots and Speed Boots
-- of Enhanced Level Editor Features are eaten on touch instead (they answer `pickup` "handled").
--
-- The path: a mod adds a consumable with `item_slots` (the Mod Loader numbers it each start, writes `item <type> <index>`
-- into behaviour.txt and the number into the data file "items") -> a chest (or the shop) gives it into the inventory,
-- because chests send consumables as not instant (docs/research/ITEM_EVENTS_RE.md §3.2) -> hold LT + RT uses it, and
-- `item_use` (how "button") decides. This script answers `pickup` "native" (the game gives it as it would: a pair lying in
-- the stage is still eaten at once, as item_use how "pickup"), and `item_use` with the effect and "handled" (the game
-- then uses one up and plays the use voice and motion), or "refuse" while the effect is already on (the item is kept).
-- (A "native" answer from this mod's own handler counts as its answer: the added item row is not refused, spec v0.27.)
-- Offline tests: tools/modloader/test_item_rows.py (this file's answers, the item row plan, behaviour.txt).
-- Needs from the HoD proxy: the `pickup` and `item_use` events (ITEM_EVENTS_RE.md §5) and the "speed" modifier stat.

local IT = hod.data("items")
local EXAMPLE = IT.example and IT.example.index
assert(math.type(EXAMPLE) == "integer" and EXAMPLE >= 0, "items: example, a consumable index")
local CONSUMABLE = 13      -- the item type of consumables (hod.item_kinds)
local MINE = {kind = CONSUMABLE, index = EXAMPLE}

local boosted = {}         -- player handle -> modifier handle, this stage

local function boost(p)
  if boosted[p] then return false end
  boosted[p] = hod.modifier{player = p, stat = "speed", scale = 1.5}   -- no seconds: until the stage ends
  return true
end

hod.on("pickup", function()
  return "native"   -- (the game gives them: used at once from the stage, into the inventory from a chest)
end, {filter = MINE})

hod.on("item_use", function(p, kind, index, how)
  if how == "pickup" then   -- (touched in the stage: already taken, so used even with the effect on)
    boost(p)
    return "handled"
  end
  return boost(p) and "handled" or "refuse"
end, {filter = MINE, result = "refuse", miss = "refuse"})

hod.on("stage_start", function()
  boosted = {}
end)

hod.on("stage_end", function()
  for _, h in pairs(boosted) do
    hod.withdraw(h)
  end
  boosted = {}
end)
