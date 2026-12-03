-- The timed stone game check's behaviour mod (spec "Statuses inflicted", stone with seconds). Player 0 (this machine's):
--   t 12 s: hod.add_status(p, "stone", 3)   (the runner presses nothing: the engine should cure it at about t 15)
-- Logs every 0.25 s the statuses and the player's hp.
local t, step, next_log = 0, 0, 0
local function say(...) hod.log("info", "ST", ...) end
hod.on("stage_start", function() t, step, next_log = 0, 0, 0 say("stage_start") end)
hod.on("after_update", function(p, dt)
  if p.index ~= 0 then return end
  t = t + dt
  if step == 0 and t >= 12 then
    step = 1
    say("t", t, "add stone 3 s:", tostring(hod.add_status(p, "stone", 3)))
  end
  if t >= next_log then
    next_log = t + 0.25
    say("t", string.format("%.2f", t), "stone", tostring(hod.has_status(p, "stone")), "hp", p.hp)
  end
end)
