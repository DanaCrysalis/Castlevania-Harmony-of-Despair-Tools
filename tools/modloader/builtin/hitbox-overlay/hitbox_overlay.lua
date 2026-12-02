-- Hitbox overlay: draws the game's attack hitboxes, hurtboxes and collision cells over the world in different colours,
-- with a legend; keyboard keys (and optionally holding the left stick click) turn each layer and the whole overlay on and off.
-- Design: docs/research/HITBOX_OVERLAY_DESIGN.md. Everything here is read from the game as it runs, through the HoD
-- proxy's debug view (hod.collision_boxes, hod.cell_runs, hod.cell_mask, hod.key); nothing is re-derived.
-- Data: "overlay" (overlay.json: the colour sets, your own colours, opacity, legend), "options" (the player's choices
-- in the Mod Loader: the keys, shown at start and the pad hold, the colour set, the box line width and fill). Art: the debug-font-art recipe's sprite (frame 0 a white block,
-- frames 32-126 a 5x7 font), tinted per vertex.
-- Needs a HoD proxy with the debug view (2026-12-03). An older proxy has none of these calls: the script then only
-- logs once and draws nothing.

local CFG = hod.data("overlay") or {}
local OPT = hod.data("options") or {}
local ok_api = type(hod.collision_boxes) == "function" and type(hod.cell_runs) == "function" and
               type(hod.key) == "function" and type(hod.cell_mask) == "function"
if not ok_api then hod.log("warn", "Hitbox overlay: this HoD proxy has no debug view (hod.collision_boxes): nothing is drawn") end

local ART = hod.sprite("data/opd/skill/dbg/p_dbg00.opd")

-- ---------------------------------------------------------------------------------------------------- settings
local function key_opt(id, default)
  local v = OPT[id]
  if v == nil then v = default end
  if v == "off" or v == "" then return nil end
  return v
end
local KEYS = {all = key_opt("key_all", "F8"), hit = key_opt("key_hit", "F5"), hurt = key_opt("key_hurt", "F9"),
              cells = key_opt("key_cells", "F1")}
local START = OPT.start or "shown"          -- shown | hidden | shown_pad | hidden_pad (the pad: hold the left stick click 1 s)
local PAD = START == "shown_pad" or START == "hidden_pad"
local shown = START ~= "hidden" and START ~= "hidden_pad"
local layer = {hit = true, hurt = true, cells = true}

-- Colours: the chosen set of overlay.json's "schemes" (option colors), then overlay.json's "colors" on top of it (a
-- colour named there wins: for your own colours, edit that file)
local SCHEMES = CFG.schemes or {}
local SCHEME = SCHEMES[OPT.colors or "standard"] or SCHEMES.standard or {}
local COL = CFG.colors or {}
local function rgb(name, default)
  local v = COL[name] or SCHEME[name] or default
  if type(v) == "string" then v = tonumber(v, 16) end
  return (v or 0xFFFFFF) & 0xFFFFFF
end
local function alpha(v, d) return math.floor(math.max(0, math.min(255, tonumber(v) or d))) end
local FILL_A = alpha(CFG.fill_alpha, 0x48)   -- (the cells' fill)
local LINE_A = alpha(CFG.line_alpha, 0xE0)
-- Boxes: option fill = outline_fill (an outline and a see-through fill), outline (no fill), light (a faint fill), solid
-- (a strong fill, no outline); option line = the outline's width in screen pixels (at a 1280-wide view)
local FILL_MODE = OPT.fill or "outline_fill"
local BOX_FILL_A = FILL_MODE == "outline" and 0 or FILL_MODE == "light" and 0x20 or FILL_MODE == "solid" and 0xA0 or FILL_A
local BOX_LINE = FILL_MODE ~= "solid"
local LINE_PX = tonumber(OPT.line) or tonumber(CFG.line_px) or 2
local LEGEND = CFG.legend ~= false
local C = {
  attack_player = rgb("attack_player", 0xFF8000), attack_enemy = rgb("attack_enemy", 0xFF2020),
  hurt = rgb("hurt", 0x30FF60), guard = rgb("guard", 0xFFE040), body = rgb("body", 0xC0C0C0),
  solid = rgb("solid", 0x3070FF), oneway = rgb("oneway", 0x40E0FF), ceiling = rgb("ceiling", 0xA060FF),
  half = rgb("half", 0x80A8FF), slope = rgb("slope", 0x20C0A0), hazard = rgb("hazard", 0xFF30C0),
  water = rgb("water", 0x2040C0), shape = rgb("shape", 0xFFFFFF),
}

-- ---------------------------------------------------------------------------------------------- cell classes
-- Each code 0-255 gets a class: a list of pieces {colour name, top row, bottom row (exclusive), fill only}. Codes with
-- the same pieces share a class (1-127, merged into row runs by the proxy); slopes and collision_shapes cells are
-- drawn per cell (classes 128+). From the game's cell reads (COLLISION_SHAPES.md, the probes): 0x01 floor, 0x02
-- ceiling and walls, 0x04 hazard (not on a slope, not with 0x08, piece 0 or 1), 0x08 water, 0x20 / 0x30 the top /
-- bottom half, 0xC0 the slope's gradient, 0xFF a full block, 0x11-0x16 the collision_shapes codes.
local SLOPE, SHAPE = 129, 130
local CLASS = {}      -- class number -> pieces
local CODE_CLASS = {} -- code -> class number
local CLASS_BYTES     -- the 256-byte class string hod.cell_runs takes
local function pieces_of(c)
  if c == 0 then return nil end
  if c == 0xFF then return {{"solid", 0, 16}} end
  if c >= 0x11 and c <= 0x16 then return SHAPE end
  if c & 0xC0 ~= 0 then return SLOPE end
  local low, piece, haz, wat = c & 3, c & 0x30, c & 4 ~= 0, c & 8 ~= 0
  local out = {}
  if piece == 0x20 or piece == 0x30 then
    if haz then   -- (0x24 / 0x34 act as full cells: ledges like 0x01, or solid)
      out[#out + 1] = low == 3 and {"solid", 0, 16} or {"oneway", 0, 3}
    else
      local top = piece == 0x20 and 0 or 8
      if low == 1 then out[#out + 1] = {"oneway", top, top + 3}
      else out[#out + 1] = {"half", top, top + 8} end
    end
    if wat then out[#out + 1] = {"water", 0, 16, true} end
    return out
  end
  if haz and not wat then
    out[#out + 1] = {"hazard", 0, 16}
    return out
  end
  if low == 3 then out[#out + 1] = {"solid", 0, 16}
  elseif low == 1 then out[#out + 1] = {"oneway", 0, 3}
  elseif low == 2 then out[#out + 1] = {"ceiling", 0, 16} end
  if wat and low ~= 3 then out[#out + 1] = {"water", 0, 16, true} end
  return #out > 0 and out or nil
end
do
  local sig = {}
  local bytes = {}
  for c = 0, 255 do
    local p = pieces_of(c)
    local k = 0
    if p == SLOPE or p == SHAPE then
      k = p
    elseif p then
      local s = {}
      for i, q in ipairs(p) do s[i] = q[1] .. ":" .. q[2] .. ":" .. q[3] end
      s = table.concat(s, ",")
      k = sig[s]
      if not k then
        k = #CLASS + 1
        CLASS[k], sig[s] = p, k
      end
    end
    CODE_CLASS[c], bytes[c + 1] = k, string.char(k)
  end
  CLASS_BYTES = table.concat(bytes)
end

-- ---------------------------------------------------------------------------------------------- quads
local MAX_QUADS = 500   -- (hod.draw_quads: 2048 vertices a frame; a few left for safety)
local POOL, V = {}, {}   -- the vertex tables (reused frame to frame) and this frame's list of them
local nv, limit = 0, MAX_QUADS * 4
local function vert(x, y, u, v, col)
  nv = nv + 1
  local t = POOL[nv]
  if not t then t = {0, 0, 0, 0, 0}; POOL[nv] = t end
  t[1], t[2], t[3], t[4], t[5] = x, y, u, v, col
  V[nv] = t
end
local function quad(ax, ay, bx, by, cx, cy, dx, dy, col)   -- (top-left, top-right, bottom-right, bottom-left)
  if nv >= limit then return false end
  vert(ax, ay, 0, 0, col) vert(bx, by, 1, 0, col) vert(cx, cy, 1, 1, col) vert(dx, dy, 0, 1, col)
  return true
end
local function rect(x0, y0, x1, y1, col) return quad(x0, y0, x1, y0, x1, y1, x0, y1, col) end
local function line(ax, ay, bx, by, w, col)
  local dx, dy = bx - ax, by - ay
  local len = math.sqrt(dx * dx + dy * dy)
  if len <= 0 then return true end
  local nx, ny = -dy / len * w * .5, dx / len * w * .5
  return quad(ax + nx, ay + ny, bx + nx, by + ny, bx - nx, by - ny, ax - nx, ay - ny, col)
end
local function argb(a, rgbv) return (a << 24) | rgbv end

-- ---------------------------------------------------------------------------------------------- boxes
local function role(b)
  local f = b.flags
  if b.query or f & 2 ~= 0 then return b.owner == "enemy" and "attack_enemy" or "attack_player", "hit" end
  if f & 0x10 ~= 0 then return "guard", "hurt" end
  if f & 8 ~= 0 then return "hurt", "hurt" end
  return "body", "hurt"
end
local CIRCLE = 12
local PASSES = {"hit", "hurt"}   -- (the box layers in draw order: hurtboxes over the hitboxes' fill)
local VIEW = {0, 0, 0, 0}   -- this frame's view with a margin (a box larger than the view is cut to it)
local function draw_box(b, name, w)
  local fill, edge = BOX_FILL_A > 0 and argb(BOX_FILL_A, C[name]), BOX_LINE and argb(LINE_A, C[name])
  local big = b.x1 - b.x0 > VIEW[3] - VIEW[1] or b.y1 - b.y0 > VIEW[4] - VIEW[2]
  if big then   -- (a stage-wide shape: drawn as its bounds cut to the view, whatever its kind)
    b = {kind = "rect", x0 = math.max(b.x0, VIEW[1]), y0 = math.max(b.y0, VIEW[2]), x1 = math.min(b.x1, VIEW[3]),
         y1 = math.min(b.y1, VIEW[4])}
  end
  if b.kind == "circle" then
    local px, py = {}, {}
    for i = 0, CIRCLE do
      local a = i * 2 * math.pi / CIRCLE
      px[i], py[i] = b.cx + math.cos(a) * b.r, b.cy + math.sin(a) * b.r
    end
    if fill then
      for i = 0, CIRCLE - 2, 2 do quad(b.cx, b.cy, px[i], py[i], px[i + 1], py[i + 1], px[i + 2], py[i + 2], fill) end
    end
    if edge then for i = 0, CIRCLE - 1 do line(px[i], py[i], px[i + 1], py[i + 1], w, edge) end end
  elseif b.kind == "quad" then
    local q = b.quad
    if fill then quad(q[1], q[2], q[3], q[4], q[5], q[6], q[7], q[8], fill) end
    for i = 0, edge and 3 or -1 do
      local j = (i + 1) % 4
      line(q[i * 2 + 1], q[i * 2 + 2], q[j * 2 + 1], q[j * 2 + 2], w, edge)
    end
  else
    local x0, y0, x1, y1 = b.x0, b.y0, b.x1, b.y1
    if fill then rect(x0, y0, x1, y1, fill) end
    if edge then
      line(x0, y0, x1, y0, w, edge) line(x1, y0, x1, y1, w, edge) line(x1, y1, x0, y1, w, edge) line(x0, y1, x0, y0, w, edge)
    end
  end
end

-- ---------------------------------------------------------------------------------------------- cells
local SHAPE_COL = {solid = "shape", platform = "oneway", hazard = "hazard", ["hazard-platform"] = "hazard"}
local function slope_cell(x, y, c)
  -- height in the cell: ((c >> 4) & 3) * 4 + (x' >> ((c >> 6) - 1)), x' = 15 - x when c & 0x04 (the probes' formula)
  local shift, off = (c >> 6) - 1, ((c >> 4) & 3) * 4
  local function h(px) if c & 4 ~= 0 then px = 15 - px end return off + (px >> shift) end
  local h0, h1 = h(0), h(15) + 1
  if h0 > 16 then h0 = 16 end
  if h1 > 16 then h1 = 16 end
  local col = argb(FILL_A + 0x20 <= 255 and FILL_A + 0x20 or 255, C.slope)
  if c & 2 ~= 0 then   -- (a ceiling slope: solid from the cell's top down to the height)
    quad(x, y, x + 16, y, x + 16, y + h1, x, y + h0, col)
    if c & 8 ~= 0 then quad(x, y + h0, x + 16, y + h1, x + 16, y + 16, x, y + 16, argb(FILL_A, C.water)) end
  else                 -- (a floor slope: solid from the height up from the cell's bottom)
    quad(x, y + 16 - h0, x + 16, y + 16 - h1, x + 16, y + 16, x, y + 16, col)
    if c & 8 ~= 0 then quad(x, y, x + 16, y, x + 16, y + 16 - h1, x, y + 16 - h0, argb(FILL_A, C.water)) end
  end
end
local function shape_cell(x, y)
  local kind, water, rows = hod.cell_mask(x + 8, y + 8)
  if not kind then return rect(x, y, x + 16, y + 16, argb(FILL_A, C.shape)) end
  local col = argb(FILL_A + 0x20 <= 255 and FILL_A + 0x20 or 255, C[SHAPE_COL[kind] or "shape"])
  for r = 1, 16 do
    local m, start = rows[r], nil
    for px = 0, m ~= 0 and 16 or -1 do
      local on = px < 16 and (m >> px) & 1 == 1
      if on and not start then start = px
      elseif not on and start then
        if not rect(x + start, y + r - 1, x + px, y + r, col) then return false end
        start = nil
      end
    end
  end
  if water then rect(x, y, x + 16, y + 16, argb(FILL_A, C.water)) end
  return true
end
local function draw_cells(x0, y0, x1, y1)
  local runs = hod.cell_runs(x0, y0, x1, y1, CLASS_BYTES)
  if not runs then return end
  for i = 1, #runs, 4 do
    local cx, cy, n, code = runs[i] * 16, runs[i + 1] * 16, runs[i + 2] * 16, runs[i + 3]
    local k = CODE_CLASS[code]
    if k == SLOPE then slope_cell(cx, cy, code)
    elseif k == SHAPE then shape_cell(cx, cy)
    else
      for _, p in ipairs(CLASS[k]) do
        if not rect(cx, cy + p[2], cx + n, cy + p[3], argb(p[4] and FILL_A or FILL_A + 0x20 <= 255 and FILL_A + 0x20 or 255, C[p[1]])) then
          return
        end
      end
    end
    if nv >= limit then return end
  end
end

-- ---------------------------------------------------------------------------------------------- legend
local TEXT = {}   -- this frame's text (drawn after the quads, so it lies on the legend's backing)
local function text(s, x, y, scale, rgbv) TEXT[#TEXT + 1] = {s, x, y, scale, rgbv} end
local function draw_text()
  local draws = 0
  for _, t in ipairs(TEXT) do
    local s, x, y, scale, rgbv = t[1], t[2], t[3], t[4], t[5]
    local o = {scale_x = scale, scale_y = scale, tint = rgbv, list = 6, depth = 1e6}
    for i = 1, #s do
      local b = s:byte(i)
      if b > 32 and b < 127 and draws < 480 then
        hod.draw(ART, b, x + (i - 1) * 6 * scale, y, o)
        draws = draws + 1
      end
    end
  end
end
local LEGEND_QUADS = 16   -- (the backing and up to 13 swatches: kept free of the cells)
local LEGEND_ROWS = {
  {"hit", "attack_player", "PLAYER ATTACK"}, {"hit", "attack_enemy", "ENEMY ATTACK"},
  {"hurt", "hurt", "HURTBOX"}, {"hurt", "guard", "GUARD"}, {"hurt", "body", "OTHER BODY"},
  {"cells", "solid", "SOLID"}, {"cells", "oneway", "ONE-WAY FLOOR"}, {"cells", "ceiling", "CEILING/WALL"},
  {"cells", "half", "HALF BLOCK"}, {"cells", "slope", "SLOPE"}, {"cells", "hazard", "HAZARD"},
  {"cells", "water", "WATER"}, {"cells", "shape", "MOD SHAPE"},
}
local function key_hint()
  local t = {}
  if KEYS.all then t[#t + 1] = KEYS.all .. " ALL" end
  if KEYS.hit then t[#t + 1] = KEYS.hit .. " HIT" end
  if KEYS.hurt then t[#t + 1] = KEYS.hurt .. " HURT" end
  if KEYS.cells then t[#t + 1] = KEYS.cells .. " CELLS" end
  return table.concat(t, "  ")
end
local HINT = key_hint()
local function draw_legend(vx0, vy0, s)
  local x, y = vx0 + 8 * s, vy0 + 8 * s
  local rows = {}
  for _, r in ipairs(LEGEND_ROWS) do if layer[r[1]] then rows[#rows + 1] = r end end
  local h = (#rows + 1) * 10 * s + 6 * s
  rect(x - 4 * s, y - 4 * s, x + math.max(130, #HINT * 4.5 + 6) * s, y + h, argb(0x90, 0x000000))
  for i, r in ipairs(rows) do
    local yy = y + (i - 1) * 10 * s
    rect(x, yy, x + 7 * s, yy + 7 * s, argb(LINE_A, C[r[2]]))
    text(r[3], x + 11 * s, yy, s, 0xFFFFFF)
  end
  text(HINT, x, y + #rows * 10 * s + 2 * s, s * .75, 0xC0C0C0)
end

-- ---------------------------------------------------------------------------------------------- keys and frame
local frame_no, seen = 0, {}
local PAD_HOLD, held_pad = 60, 0
local was, keys_now, keys_frame = {}, {}, -1
local function key_now(name)   -- (one read per key a frame: two actions on one key both see a tap)
  if keys_frame ~= frame_no then
    if keys_frame < frame_no - 2 then was, held_pad = {}, 0 end   -- (after a gap, a menu or a load: old taps are ignored)
    keys_now, keys_frame = {}, frame_no
  end
  local v = keys_now[name]
  if v == nil then
    local okk, d = pcall(hod.key, name)
    v = okk and d or false
    keys_now[name] = v
  end
  return v
end
local function pressed(action, name)   -- (edge state per action)
  if not name then return false end
  local down = key_now(name)
  local p = down and was[action] == false   -- (nil: the first read after a gap: ignored)
  was[action] = down
  return p
end
hod.on("frame", function() frame_no = frame_no + 1 end)
hod.on("stage_start", function() seen = {} end)

local function drawer(p)   -- (this machine's lowest-numbered player that updated lately draws, once a frame)
  seen[p.index] = frame_no
  for i = 0, p.index - 1 do
    if seen[i] and seen[i] >= frame_no - 2 then return false end
  end
  return true
end

local logged = false
hod.on("after_update", function(p)
  if not ok_api or not p.is_local or not drawer(p) then return end
  if pressed("all", KEYS.all) then shown = not shown end
  for _, l in ipairs({"hit", "hurt", "cells"}) do
    if pressed(l, KEYS[l]) then
      if shown then layer[l] = not layer[l] else shown, layer[l] = true, true end
    end
  end
  if PAD then
    held_pad = key_now("PAD_LS") and held_pad + 1 or 0   -- (held 1 s: the right stick click is the camera zoom)
    if held_pad == PAD_HOLD then shown = not shown end
  end
  if not shown then return end
  if not hod.sprite_ready(ART) then
    if not logged then hod.log("info", "Hitbox overlay: waiting for its art (data/opd/skill/dbg/p_dbg00.opd)") logged = true end
    return
  end
  local vx0, vy0, vx1, vy1 = hod.camera()
  if not vx0 then return end
  local s = (vx1 - vx0) / 640             -- (world pixels per screen pixel at a 1280-wide view, x2)
  local w = LINE_PX * s * .5
  VIEW[1], VIEW[2], VIEW[3], VIEW[4] = vx0 - 64 * s, vy0 - 64 * s, vx1 + 64 * s, vy1 + 64 * s
  nv, limit, TEXT = 0, (MAX_QUADS - (LEGEND and LEGEND_QUADS or 0)) * 4, {}
  if layer.hit or layer.hurt then
    local boxes = hod.collision_boxes()
    for _, pass in ipairs(PASSES) do   -- (hitboxes first: the hurtboxes draw over their fill and stay readable)
      if layer[pass] then
        for i = 1, #boxes do
          if nv >= limit then break end
          local b = boxes[i]
          if b.x1 >= vx0 and b.x0 <= vx1 and b.y1 >= vy0 and b.y0 <= vy1 then
            local name, l = role(b)
            if l == pass then draw_box(b, name, w) end
          end
        end
      end
    end
  end
  if layer.cells then draw_cells(vx0, vy0, vx1, vy1) end
  limit = MAX_QUADS * 4
  if LEGEND then draw_legend(vx0, vy0, s) end   -- (last: on top of the boxes and cells)
  for i = nv + 1, #V do V[i] = nil end
  if nv > 0 then hod.draw_quads{source = {ART, 0}, verts = V, list = 6, depth = 1e6} end
  draw_text()
end)
