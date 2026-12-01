-- The character host's smoke mod (CHARACTER_HOST_DESIGN.md H6 "a tiny offline smoke script first for the runner"):
-- the smallest use of H5's surface, for the game-test runner's first look once H5 is in (design §10 H1/H2, local
-- part). One script state on the Simon host, entered by the script 2 s after the character spawns and every 4 s
-- after, a short push right with a strike, back to idle; every handler logs one line, so hodproxy.log shows
-- whether each piece ran:
--   "smoke: spawn character=smoke seat=13 walk_base=90 atk=.. grounded=true"   character_spawn, hod.character, fields
--   "smoke: enter from=1"  "smoke: update n=1 vx=120"  ...  "smoke: exit to=1"   state_replace, set_state, velocity
--   "smoke: strike ok"     hod.strike from a script state (owner-update rules)
--   "smoke: display"       (second machine only) the state record
-- Expected in game: the character slides ~60 px right every 4 s, then stands; nothing else changes. No art, no data.
local NAME = "smoke"
local BY_CHARACTER = {filter = {character = NAME}}
local function log(fmt, ...) hod.log("info", "smoke: " .. string.format(fmt, ...)) end

hod.state{
  id = "push", motion = nil, cancel = {},
  enter = function(p, from) hod.vars(p).push = {t = 0, n = 0} log("enter from=%s", tostring(from)) end,
  update = function(p, dt)
    local k = hod.vars(p).push
    if not k then hod.set_state(p, 1) return end
    k.t, k.n = k.t + (dt or 1 / 60), k.n + 1
    hod.set(p, "velocity.x", 120)
    if k.n == 1 then
      log("update n=1 vx=%s", tostring(hod.get(p, "velocity.x")))
      local s = hod.strike{owner = p, x = p.x + 20, y = p.y - 24, hw = 16, hh = 16, power = 1, key = 0, life = 0.1}
      log("strike %s", s and "ok" or "nil")
    end
    if k.t >= 0.5 - 1e-6 then
      hod.set(p, "velocity.x", 0)
      log("update n=%d leaving", k.n)
      hod.set_state(p, 1)
    end
  end,
  exit = function(p, to) hod.set(p, "velocity.x", 0) hod.vars(p).push = nil log("exit to=%s", tostring(to)) end,
  display = function(p, args) log("display") end,
}

hod.on("character_spawn", function(p)
  log("spawn character=%s seat=%s walk_base=%s atk=%s grounded=%s local=%s", tostring(hod.character(p)),
      tostring(hod.get(p, "seat")), tostring(hod.get(p, "walk_base")), tostring(p.atk), tostring(hod.grounded(p)),
      tostring(p.is_local))
  if not p.is_local then return end
  hod.after(2, function()
    hod.every(4, function()
      if p.alive and hod.grounded(p) and hod.get(p, "state") == 1 then hod.set_state(p, "push") end
    end)
  end)
end, BY_CHARACTER)
