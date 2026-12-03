-- The stone game check's behaviour mod (spec "Statuses inflicted", owed stone). Player 0 (this machine's):
--   from its first update: an attack rule adding stone to its weapon hits (the runner whips the penned zombie)
--   t 12 s: hod.add_status(p, "stone")     (no timer: the runner waits 6 s unmashed, then mashes the pad)
--   t 34 s: modifier ability.40 (stone immunity), t 35 s: hod.add_status(p, "stone") (expected: refused)
-- Logs every 0.25 s the statuses, the player's state number and its hp.
local t, rule, step, next_log = 0, nil, 0, 0
local function say(...) hod.log("info", "ST", ...) end
hod.on("stage_start", function() t, rule, step, next_log = 0, nil, 0, 0 say("stage_start") end)
hod.on("after_update", function(p, dt)
  if p.index ~= 0 then return end
  if not rule then
    rule = hod.attack_rule{player = p, add_elements = {"stone"}}
    say("attack rule", tostring(rule ~= nil))
  end
  t = t + dt
  if step == 0 and t >= 12 then
    step = 1
    say("t", t, "add stone:", tostring(hod.add_status(p, "stone")))
  elseif step == 1 and t >= 34 then
    step = 2
    say("t", t, "stone immunity grant:", tostring(hod.modifier{player = p, stat = "ability.40", add = 1} ~= nil))
  elseif step == 2 and t >= 35 then
    step = 3
    say("t", t, "add stone while immune:", tostring(hod.add_status(p, "stone")))
  end
  if t >= next_log then
    next_log = t + 0.25
    say("t", string.format("%.2f", t), "stone", tostring(hod.has_status(p, "stone")), "poison",
        tostring(hod.has_status(p, "poison")), "curse", tostring(hod.has_status(p, "curse")), "hp", p.hp)
  end
end)
