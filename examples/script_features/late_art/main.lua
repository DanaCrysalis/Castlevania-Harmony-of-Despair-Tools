-- Example: art that may load late (the proxy's art_keep now keeps looking for the whole stage). Needs a HoD proxy
-- after 0.6.1 for the late look; the script itself is plain.
-- A mod's sprite (hod.sprite, declared once while the script loads) is requested with the stage. In a busy stage its
-- file can still be queued for many seconds, and a draw before then shows nothing. The engine logs
--   behaviour-art: art <path> not loaded <n> s into the stage ...   and later   ... found <n> s into the stage
-- in hodproxy.log. Your script's part: check hod.sprite_ready(sprite) and draw only when it is true, so a late sprite
-- just appears when it turns up, and do not treat "not ready yet" as "missing".

local ART = hod.sprite("data/example/late_art.opd")   -- a path your mod's package or recipe makes (placeholder here)

hod.on("after_update", function(p, dt)
  if not p.alive or not hod.sprite_ready(ART) then return end   -- not there yet: try again next update
  hod.draw(ART, 0, p.x, p.y - 40, {relative = "after_body"})      -- frame 0 above the player
end)
