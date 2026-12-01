-- proof-bench, the Lua variant (WASM_LOADTIME_COMPILE.md B5): the same fixed work every frame as bench-wasm/main.c,
-- in timed windows, for the Lua-vs-WASM(-vs-compiled) comparison. Notes: bench_lua_wasm_game_checks_2026-11-30.md.
-- Schedule (frames counted from this mod's first frame with a player): `lead_frames` idle, then math, array, calls, and
-- all three in one frame, each window `window_frames` long with `gap_frames` idle between (the idle gaps are the
-- frame-time baseline). "only" in settings.json: 0 = all five windows, 1 math, 2 array, 3 calls, 4 div (just that one; the "all" window = math+array+calls, no div).
-- "reps" registers that many frame handlers (1-4) that each do the work once: every handler has its own 200,000
-- instruction budget (the mod's frame budget is 1,000,000), so reps scales the load past one handler's budget.
-- Every window logs "bench-lua: BEGIN <name> frame=<n>" and "bench-lua: END <name> frame=<n> sum=<checksum>"; hod.log
-- lines carry the log's own timestamp (seconds), and the engine has no in-script clock. The checksum must equal
-- bench-wasm's for the same settings: the two variants do the same work. The engine's "budget peak" lines at stage end
-- give the instruction cost.
local S = hod.data("settings")
local LEAD, GAP, WIN, REPS = S.lead_frames, S.gap_frames, S.window_frames, S.reps
local NI, NF, NA, NS, NC, ND = S.int_iters, S.float_iters, S.array_n, S.sort_n, S.calls, S.div_iters
local ONLY = ({[0] = "all", "math", "array", "calls", "div"})[S.only or 0]
assert(ONLY, "settings: only is 0 (all), 1 (math), 2 (array), 3 (calls) or 4 (div)")
for _, v in ipairs({LEAD, GAP, WIN, REPS, NI, NF, NA, NS, NC, ND}) do
  assert(math.type(v) == "integer", "settings: whole numbers")
end
assert(WIN >= 1 and LEAD >= 0 and GAP >= 0 and REPS >= 1 and REPS <= 4 and NS >= 1 and NS <= NA and NC >= 4 and ND >= 0,
       "settings: window_frames >= 1, reps 1-4, sort_n <= array_n, calls >= 4")

-- the workloads: each returns a checksum (a whole number below 2^32) so the variants can be compared
local function work_math()
  local x, acc = 12345, 0
  for _ = 1, NI do                                 -- integer: a 32-bit LCG and mixing
    x = (x * 1664525 + 1013904223) & 0xFFFFFFFF
    acc = ((acc ~ (x >> 7)) + (x & 255)) & 0xFFFFFFFF
  end
  local y, f = 1.0, 0.0
  for i = 0, NF - 1 do                             -- float: + - * only (no libm, no divide), the same in every variant
    y = y * 0.999 + 0.5 * (1.0 - i * 0.0001)
    f = f + y * 0.25
  end
  return (acc + math.floor(f * 1000.0)) & 0xFFFFFFFF
end

local arr = {}
local function work_array()
  for i = 0, NA - 1 do arr[i + 1] = (i * 7919 + 13) & 1023 end                  -- fill
  for i = 2, NS do                                                              -- insertion sort of the first NS
    local v, j = arr[i], i - 1
    while j >= 1 and arr[j] > v do arr[j + 1] = arr[j]; j = j - 1 end
    arr[j + 1] = v
  end
  local s = 0
  for i = 1, NA do s = (s + arr[i] * (((i - 1) & 7) + 1)) & 0xFFFFFFFF end             -- weighted sum
  return s
end

local player
local function work_calls()
  local s = 0.0
  for _ = 1, NC // 4 do
    s = s + hod.get(player, "hp") + hod.get(player, "x") + hod.get(player, "y") + hod.get(player, "mp")
  end
  return math.floor(s) & 0xFFFFFFFF
end

-- div: the divisions the other windows avoid (wasm3's gas model charges each f64 or integer divide/remainder
-- 36,000 units = 720 ops, an add or multiply 45 = 0.9 ops); `div_iters` of each per frame
local function work_div()
  local acc, f = 0, 0.0
  for i = 0, ND - 1 do
    acc = (acc + (i * 7919 + 13) % 1009) & 0xFFFFFFFF
    f = f + 1.0 / (1.0 + i)
  end
  return (acc + math.floor(f * 1000.0)) & 0xFFFFFFFF
end

local function work_all() return (work_math() + work_array() + work_calls()) & 0xFFFFFFFF end
local WORK = {math = work_math, array = work_array, calls = work_calls, div = work_div, all = work_all}

-- the schedule: {name, from, to} in frames
local plan, t = {}, LEAD
for _, name in ipairs(ONLY == "all" and {"math", "array", "calls", "div", "all"} or {ONLY}) do
  plan[#plan + 1] = {name = name, from = t, to = t + WIN}
  t = t + WIN + GAP
end
local DONE = t
local frame, sum, active = 0, 0, nil

-- handler 1 keeps the schedule and logs; every handler runs the active window's work once
local function on_frame(k)
  return function()
    if not player then
      local ps = hod.players()
      player = ps and ps[1]
      if not player then return end
    end
    if k == 1 then
      frame = frame + 1
      active = nil
      if frame == 1 then
        hod.log("info", string.format("bench-lua: START lead=%d gap=%d window=%d reps=%d ints=%d floats=%d array=%d sort=%d calls=%d div=%d",
                                      LEAD, GAP, WIN, REPS, NI, NF, NA, NS, NC, ND))
      end
      for _, w in ipairs(plan) do
        if frame >= w.from and frame < w.to then
          if frame == w.from then hod.log("info", "bench-lua: BEGIN " .. w.name .. " frame=" .. frame) end
          active = WORK[w.name]
        elseif frame == w.to then
          hod.log("info", string.format("bench-lua: END %s frame=%d sum=%d", w.name, frame, sum))
        end
      end
      if frame == DONE then hod.log("info", "bench-lua: DONE frame=" .. frame) end
    end
    if active then sum = active() end
  end
end
for k = 1, REPS do hod.on("frame", on_frame(k)) end
