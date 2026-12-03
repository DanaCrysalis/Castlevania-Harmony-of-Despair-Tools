-- The status-infliction game check's behaviour mod (spec "Statuses inflicted", S1-S4). Player 0 (this machine's):
--   from its first update: an attack rule adding poison to its weapon hits (S4, the runner whips the penned zombie)
--   t 2 s: hod.add_status(p, "curse", 5)   (S1: +2816 reads ~5, counting down, cured at 0)
--   t 12 s: hod.add_status(p, "poison")    (S2: +2812 reads 30)
--   t 18 s: modifier ability.39 (curse immunity), t 19 s: hod.add_status(p, "curse", 5) (S3: refused, no curse)
-- Logs every 0.5 s the statuses, and every hit's target and element bits.
local t, rule, step, next_log, immune = 0, nil, 0, 0, nil
local function say(...) hod.log("info", "ST", ...) end
hod.on("stage_start", function() t, rule, step, next_log, immune = 0, nil, 0, 0, nil say("stage_start") end)
hod.on("after_update", function(p, dt)
  if p.index ~= 0 then return end
  if not rule then
    rule = hod.attack_rule{player = p, add_elements = {"poison"}}
    say("attack rule", tostring(rule ~= nil))
  end
  t = t + dt
  if step == 0 and t >= 2 then
    step = 1
    say("t", t, "add curse 5 s:", tostring(hod.add_status(p, "curse", 5)))
  elseif step == 1 and t >= 12 then
    step = 2
    say("t", t, "add poison (game time):", tostring(hod.add_status(p, "poison")))
  elseif step == 2 and t >= 18 then
    step = 3
    immune = hod.modifier{player = p, stat = "ability.39", add = 1}
    say("t", t, "curse immunity grant:", tostring(immune ~= nil))
  elseif step == 3 and t >= 19 then
    step = 4
    say("t", t, "add curse 5 s while immune:", tostring(hod.add_status(p, "curse", 5)))
  end
  if t >= next_log then
    next_log = t + 0.5
    say("t", string.format("%.1f", t), "poison", tostring(hod.has_status(p, "poison")), "curse",
        tostring(hod.has_status(p, "curse")), "stone", tostring(hod.has_status(p, "stone")))
  end
end)
local nhit = 0
hod.on("hit", function(a, tg, lost, el)
  nhit = nhit + 1
  if nhit <= 12 then say("hit", hod.debug.dump(a), "->", hod.debug.dump(tg), "lost", lost, "el", el) end
end)
