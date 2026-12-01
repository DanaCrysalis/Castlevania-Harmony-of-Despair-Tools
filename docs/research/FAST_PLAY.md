# Fast Play: boot straight into a stage through the HoD proxy

Static reading of the TU2 `default.xex` (both recomps' generated `default` module) and of both SDKs (2026-11-13).
Nothing here was run in the game. [seen] = read in code; [inferred] = concluded from code, not checked.
Addresses are guest addresses unless they are SDK file:line references. See ENEMY_DLLS.md §6 for the proxy.

## 1. Hooking guest functions from the proxy

### 1.1 How indirect calls dispatch

| | Dojutsu (`external/rexglue-sdk` checkout; the installed release v2026.10.18 imports `ResolveIndirectFunction` and has the exports below) | Wrexxial (`recomps/wrexxial/rexglue-sdk`, v0.6.0) |
| --- | --- | --- |
| Call site | `REX_CALL_INDIRECT_FUNC` → `rex::runtime::ResolveIndirectFunction(target)` every time (`generated/default/harmonyrecomp_pch.h:358-370`; `ResolveIndirectFunction` `function_dispatcher.cpp:86`) [seen] | reads the guest table inline: `*(PPCFunc**)(base + 0x8C000000 + (target − 0x82220000) × 2)`; only a null slot or an out-of-range target goes to `ResolveIndirectFunction` (`generated/default/harmonyrecomp_init.h:240-264`) [seen] |
| Source of truth | host `std::unordered_map<u32, PPCFunc*>` in `FunctionDispatcher` (`function_dispatcher.h:138`, `GetFunction` `function_dispatcher.cpp:405`). The guest table is "a compatibility mirror, never a source of callable host pointers" (pch comment) [seen] | the guest table at 0x8C000000 (`HarmonyRecomp/CMakeLists.txt:58`), same map behind it for the fallback [seen] |
| Table entry | 8 bytes = host `PPCFunc*` per 4-byte guest instruction: slot = table + (addr − code base) × 2 (`xmemory.cpp` `Memory::SetFunction`, Dojutsu :885, Wrexxial :764) [seen] | same [seen] |
| Exe table | 0x8C000000, size (0x6AC8C8 + 0x10000) × 2 | 0x8C000000 (DLLs packed from 0x8D000000) |

- `FunctionDispatcher::SetFunction(addr, fn)` writes **both** the host map and the guest slot in both SDKs
  (Dojutsu `function_dispatcher.cpp:377-403`, Wrexxial `:261-283`) [seen]. So one call redirects an indirect target in
  either build.
- When the tables are filled: `Runtime::Setup` registers every exe function from `PPCFuncMappings`
  (Dojutsu `runtime.cpp:212-245`); only after that does the app call `register_modules(kernel_state)`
  (`ui/rex_app.cpp:253`, Wrexxial `:203`), i.e. the exe's first `RegisterRecompiledModule` call, which the proxy
  already hooks. No guest thread runs yet [seen]. That call is the moment to install hooks.
- Exports both runtimes have (checked in `rexruntimerd.dll` of the release and `rexruntime.dll` of v0.6.0) [seen]:
  `?instance@Runtime@rex@@SAPEAV12@XZ`, `?GetFunction@FunctionDispatcher@runtime@rex@@QEAAP6AXAEAUPPCContext@@PEAE@ZI@Z`,
  `?SetFunction@FunctionDispatcher@runtime@rex@@UEAA_NIP6AXAEAUPPCContext@@PEAE@Z@Z`,
  `?virtual_membase@Runtime@rex@@QEBAPEAEXZ`, `?ResolveIndirectFunction@...`. `Runtime::function_dispatcher()` is
  inline (not exported).
- Finding the dispatcher [inferred, simple to make safe]: `FunctionDispatcher`'s only virtual is `SetFunction`
  (`IModuleRegistrar`, header :47 / :46), so its vtable[0] is the exported `SetFunction`. Scan the first ~0x400 bytes
  of `Runtime::instance()` for a pointer whose vtable[0] equals it; accept it only if `GetFunction(0x8247F3D8)` returns
  a pointer inside the exe's image. (Fallback: hook the exe's import of `SDLAudioSystem::Create(FunctionDispatcher*)`.)
- A hook is `void hook(PPCContext& ctx, uint8_t* base)` (x64: rcx, rdx). Keep `orig = GetFunction(addr)` before
  `SetFunction(addr, hook)` and call `orig(ctx, base)`. `PPCContext` starts `r3, r0, r1, r2, r4 … r31, lr, ctr`
  (8 bytes each) in both SDKs (`ppc/context.h:223`, Wrexxial `:251`; Wrexxial's exe defines no `*_AS_LOCAL`) [seen].
  Guest calls from a hook: set `ctx.r3…`, call `GetFunction(target)(ctx, base)`; `r1` is a valid stack there.
- Only **indirect** calls are redirected. A `bl` is a direct C++ call to `sub_X` (weak alias of `__imp__sub_X`,
  replaceable only at link time) [seen]. Dojutsu's exe already overrides `sub_82225238`, `sub_822252D0`,
  `sub_8240A058`, `sub_8240B550` that way (`src/chapter_unlock_hooks.cpp`); Wrexxial's overrides none of the
  functions below.
- All functions below are identical in both generated trees (asm compared, all in `PPCFuncMappings` of both) [seen],
  so one address list serves both recomps.

### 1.2 Scenes are called through vtables

`sub_825CBC80` (scene vtable +12, message handler) [seen]:
- msg 257 (tick): first tick calls vtable **+16 (enter)** once (flag 0x100 at +60), then **+24 (update)** every tick;
- msg 513 (a child finished, value in r5): calls **+32 (child done)**; msg 514 sets the child (+64);
- `sub_825CBB30` calls +20 (leave). All through `bctrl` → hookable.
Book pages (menu screens) are called through their vtables too (`sub_82417A60` → page vtable +12) [seen].

## 2. Boot and scene flow

### 2.1 The task tree

| Scene | vtable | Methods (+16 enter, +20 leave, +24 update, +28 draw, +32 child done) |
| --- | --- | --- |
| Boot sequencer (made by `sub_82222AF0`), state +72 | 0x821E9EF4 | enter `sub_8247F370` (makes the logo, state 0); child done `sub_8247F3D8` |
| 0 Logos (`data/arc/seq_logo.arc`, ESRB) | 0x821E9E88 | `sub_8247DD08`, `sub_8247DD70`, `sub_8247DDB8`, `sub_8247E250` |
| 1 Title ("Press START"), 436 bytes, state +72 (0-19) | 0x821E9FE4 | `sub_82480100`, `sub_824802B0`, update `sub_824802F8`, draw `sub_82480F70` |
| 2 Main menu | 0x821E9EAC | `sub_8247E620`, `sub_8247E650`, update `sub_8247E680` |
| 3 Single Player sequence; +72 → 24-byte controller | 0x821E9F18 | enter `sub_8247EB20`, leave `sub_8247F750`, update `sub_8247F7E0`, child done `sub_8247F878` |
| 4 Online sequence | 0x821E9ED0 | |
| Stage task (240-byte state at +72) | 0x821E9E34 | enter `sub_82479490`, leave `sub_82479568`, update `sub_82479620` |

- `sub_8247F528(n)` makes scene n (heap 0x828F5778+44, `sub_825FC4B0`) [seen].
- Sequencer `sub_8247F3D8(this, result)` [seen]: result −1 or state 0 → title (state 1); title result 0 → scene 2;
  scene 2: 2 or 4 → scene 3, 3 → scene 4, 1/other → title; scene 3/4: 1-4 → scene 2, 5-6 → title, 7 → scene 4.
- The logos only load their arc and textures (`sub_8247DD08`); no other loader was found behind them. The title's
  state 0 waits for its own files (title +432, +132/+140, entries of the list at 0x8291D9E8) [seen]. Whether
  anything else (DLC, chapter list) still loads during the ~13 s of logos is not known [to check].

### 2.2 Presence mode = "lobby screen"

`sub_82224210(mode, sub)` stores GAME_STATE (0x82933588, `sub_82223348`) +4112 / +4116 and sets rich presence [seen].
`dev_unlock_lib.LOBBY_SCREEN` (+0x1013) is the low byte of that u32. Setters: title ctor 0; scene 2 → 2; scene 3 → 3;
stage enter `sub_82479490` → 4; many in-stage places → 5; chapter-select page `sub_8240A058` → 6; lobby page ctors → 7.

### 2.3 The title (`sub_824802F8`, jump table 0x821DF2E0) [seen]

- 0: wait for files → 1 → 2: **wait for Start** — `sub_825C3F18(5 = Start, port)` or `(13 = A)` for ports 0-3.
  On a press: `sub_82655E68(port)` (signed in?) → `sub_82223C30(port)` (active user = GAME_STATE+4, profile info),
  state 3, next +76 = 7 (or 14 with GAME_STATE+19280, the online path); not signed in → sign-in UI (+76 = 5).
- 3/4: wait while GAME_STATE+65 (system UI) → 7: save manager 0x82931EB8 (+32 = error: 1223 cancelled, 18, 1392
  corrupt, 21/112/1167 device) → `sub_8259E7B8(mgr, 3, 0)` → 11: on success `sub_824811C8`, GAME_STATE+19224 = 1
  (save loaded [inferred]) → 12 → 14: fade; character defaults (4033 from the character table 0x8291D968 if 0 or
  > 16; 4034, 4035 stage, 4036 difficulty = 0) → 15 → 16: opens the menu book on page 39
  (`ui+917 = 1`, `ui+920 = 39`), makes 0x8291D950 if missing, sends 513 (result 0) → sequencer → main menu.
- Errors and "no save" go through message boxes (`sub_822290B8`, box manager 0x8291D8EC, +40 = −2 while open).

### 2.4 The menu book (UI manager, `*(0x8291D954)`) [seen]

- +800 + 8i: page slots (4), +832 active slot, +916 state (3 closed, 4 opening, 5 open, 6 closing), +917 open
  request, +920 page type to open. `sub_824172F8` (its update) opens on +917 in state 3; `sub_82416FC8` builds page
  +920 (`sub_82417E48(ui, type, dir, 0)`).
- Page: +128 type, +136 next type, +140 direction, +153 done, +156 page data. Done → `sub_82417A60` switches to +136.
- Page factory (`sub_82417E48`, jump table 0x821DF3B0, types 2-63): 2 `sub_82409320` (3-option page), 3
  `sub_8240CC50`, 8/10/16 `sub_8240F2A8`, 12 host lobby (`sub_82407260`, handler `sub_824071E0` → `sub_824077B8`), 13
  joined lobby (`sub_824057E0`, handler `sub_82405AD0`), 15 `sub_82409DD0` (chapter select, calls `sub_8240A058`),
  **34/35 loading page** (`sub_82422A10`), 37, 39 main menu (`sub_8243D938`), 40 `sub_8243CAD0`, 41.
- Only the two lobby handlers request page 34 [seen]. Which page the Single Player page is, and its cursor field,
  were not pinned down (the host lobby keeps a cursor at page +92 and a ready flag +113; Play's own cursor search finds
  rows 0-4 with Start the Game on row 4) [to check].

### 2.5 How a stage starts [seen]

1. The lobby's "Start the Game" (host lobby `sub_824077B8`): random seed `sub_825FCF60`, net message 21
   (`sub_82441518`), `sub_825C07C8(seed)`, `sub_82401E90(lobby, seed)`, lobby (GAME_STATE+19228) +235 = 1, page →
   34, `sub_82402560(lobby)`.
2. The SP controller (`sub_8247F938`, state +8, jump table 0x821DF4F8): state 2 waits for the book open (4-6); state 3
   reads the active page type: 39 → leave (back to the main menu); **34/35** → GAME_STATE+4024 = 0, +4040 = (type 35),
   for 35 the character comes from `*(*(0x8291D9C0)+36)+1624`; state 4; `sub_824793C8` makes the stage task;
   `sub_825CBC20(scene3, task)` attaches it.
3. The stage task: enter `sub_82479490` (mode 4); update → `sub_82479998` loads the stage from GAME_STATE+4035
   (`0xFC3`, list position), difficulty +4036, character +4032/+4033; when lobby+235 is still 0 and the local player
   hosts, it does step 1's seeding itself; it flags page 34 ready (the Dojutsu midasm at 0x8247A4C8).
4. Back from the stage: `sub_8247F878` → controller state 5: book reopens on page 37.

## 3. Options

- **(a) Skip logos and title only, keep Play's menu driving.** Hooks H0 + H1 below. Low risk.
- **(b) Drive the menus from inside** (recommended). H0-H4: the game's own pages run (session, lobby, seeding);
  buttons are injected into the game's input state on the game thread, so no window focus, no key bindings
  (`--mnk_mode`, Wrexxial F6) and no polling delays.
- **(c) Jump to the stage:** after the title, go to scene 3 (`sub_8247F3D8(seq, 2)` with +72 = 2) and rewrite
  `ui+920` 39 → 34, so the controller starts the stage at once. Skips pages 2/3/lobby, so the session object
  (0x829034E0 +32) and the lobby members (lobby +284..+288) may not exist: `sub_82441B00` is then 0 (no seeding) and the
  stage may start without a player (the crash Play saw with a bad character position). Not recommended without
  more RE.

Input injection [seen layout, inferred meaning]: input manager `*(0x8291DA20)`: physical pad `c = [+736 + 4·port]`,
binding of logical button b `[+16 + 180·c + 4·b]`, per-frame pressed mask `[+752 + 144·c]` (rebuilt each frame by
`sub_825C46E8`); `sub_825C3F18` = binding & mask. For the active user, `sub_82445228` reads `*(0x8291D964)`: mask
`+0`, binding `+4·(22 + b)`. Buttons: 5 Start, 13 A, 14 B, 1/17 and 2 directions. Inject = OR the binding into the
mask right before calling the original update, restore after.

## 4. Plan for option (b)

| Hook | Guest | Called via | Does |
| --- | --- | --- | --- |
| H0 | `sub_8247F370` | sequencer vtable 0x821E9EF4 +16 | instead of the logo: `sub_8247F3D8(this, −1)` → title now, state 1 |
| H1 | `sub_824802F8` | title vtable 0x821E9FE4 +24 | title +72 == 2 and GAME_STATE+159 == 0 and no box open → Start (b 5) on port 0 for this call |
| H2 | `sub_8247F3D8` | sequencer +32 | sees title done (+72 == 1, r4 == 0): save loaded, lists built |
| H3 | `sub_8247E680` | main menu vtable 0x821E9EAC +24 | book state 5, active page 39, no box → A on the active port (Single Player is the default row, as Play relies on); retry after ~30 frames if still 39 |
| H4 | `sub_8247F7E0` | SP vtable 0x821E9F18 +24 | write the lobby (stage position by name from 0x8291D9C8 +0xCC, +0xFC4, +0xFC0/+0xFC1/+0x42E0, clear flags as `play_chapter.set_lobby`); on the SP page put the cursor on Start the Game and press A [cursor field to find in game]; fallback: page +136 = 34, +140 = 0, +153 = 1 (skips `sub_82407088`, `sub_82402560`; seeding is redone by the stage loader) |
| H5 | `sub_82479490` | stage vtable 0x821E9E34 +16 | stage started: restore the clear flags Play changed, disarm, log |

- Request: `HOD_FASTPLAY=<nonce>` in the game's environment (only Play's launch sets it; the release launcher passes
  its environment on, as `HARMONY_MNK_MODE` shows) **and** `hodmods\fastplay.json` with the same nonce, stage name,
  difficulty, character, unlock. The proxy reads it once in `DllMain`, renames it to `fastplay.used`, and does
  nothing without both. A missing hook target or dispatcher, or a stage/character not in the game's lists, disarms
  it (logged in `hodproxy.log`); the game then just boots normally.
- Timeouts per step (e.g. 600 frames); any box (0x8291D8EC +40 == −2), title state 3/5/18/19 or a sign-in UI disarms
  injection, leaving the player in control.
- Play from a running game: restart it (the fast boot should beat menu driving); keep today's path as fallback.

## 5. Built and checked in the game: step 1 (logos and title) — 2026-11-13

- `tools/hodproxy/hodproxy.cpp`:
  - armed only by `HOD_FASTPLAY` = the nonce in `hodmods\fastplay.json` (renamed `fastplay.used` at once);
  - at the exe's first `RegisterRecompiledModule` it finds the dispatcher (vtable[0] == exported `SetFunction`,
    `GetFunction(0x8247F3D8)` a function inside the exe image) and redirects H0 (`sub_8247F370` → child-done with −1) and H1 (`sub_824802F8`:
    Start OR'd into port 0's pressed mask `+752 + 144·c` while the title is in state 2 and no box is open).
- `tools/play_chapter.py` `fastplay_request` (`enemyproxy.prepare_fastplay`): when Play launches the game it puts
  the proxy next to it (kept from then on: `hodmods\fastplay.keep`, which `sync` honours) and writes the request.
  `--no-proxy-start` turns it off for a run; an empty `hodmods\fastplay.off` turns it off for good (the proxy then
  goes when no module needs it).
- Seen in `hodproxy.log` on both recomps: "armed by Play", "hooks in place", "logos skipped", "Start pressed on the
  title (after 171 updates)" (the title waits about 3 s for its files first).
- Timings, cold launch to the stage (Play's own steps):

  | | main menu | stage started |
  | --- | --- | --- |
  | Dojutsu release, old way (`--no-proxy-start`) | 16.0 s | 26.3 s |
  | Dojutsu release, fast start | 8.2 s | 18.5 s |
  | Wrexxial v0.6.0, fast start | 7.9 s | 18.2 s |

- Step 2 (the menus) is built: section 7.

## 6. To check in the game (step 2)

1. The dispatcher scan finds it in both runtimes; `GetFunction` returns exe addresses; a hook on H0 fires.
2. Logos skipped: the title comes up and later the chapter list (0x8291D9C8) and character table (0x8291D968) are
   complete (nothing else was loading behind the logos).
3. The injected Start: confirm which mask is "pressed this frame" (+752 vs +756/+760/+764) and that port 0 is the
   keyboard/pad the runtime signs in.
4. The Single Player page's type, its cursor field (relative to the page or page +156) and the Start row index.
5. The stage loads the chosen stage, difficulty and character; clear flags restored; nothing saved differently;
   achievements untouched; returning to the lobby after the stage works.
6. Same on Wrexxial v0.6.0 (online path GAME_STATE+19280 at the title).

## 7. Built and checked in the game: step 2 (the menus) — 2026-11-13 12:30-12:42

Found in the game (Dojutsu release, a probe beside Play's own cursor follower):
- The UI manager is `*(*(0x8291D954))` (one pointer further than 2.4 says); its page slots are at +800 + 8i.
- The Single Player page is page **type 40** (vtable 0x821E914C, made by `sub_8243CAD0`); its data at page +156; the
  **cursor is the u32 at data +80** (rows 0-4, Start the Game = 4). Its handler, vtable +12 = `sub_8243CCF8`
  (`lwz r3,156(r3); b sub_8243CE40`), reads the cursor (`lwz r29,80(r31)`) and then A (13) through `sub_82445228`.
- The main menu page is type 39 (vtable 0x821E9168, made by `sub_8243D938`); handler vtable +12 = `sub_8243DB80`.
  Its default row is Single Player.
- `sub_82445228(button, user)` for the active user (GAME_STATE +4): pressed mask `*(*(0x8291D964))`, binding
  `*(*(0x8291D964) + 4·(22 + button))`.
- The vtables' contents differ in the base `default.xex`: the title update (`default.xexp`) is applied at load, so
  read them from the running game.

Built (`tools/hodproxy/hodproxy.cpp`, `tools/play_chapter.py`):
- Two more hooks, H3 `sub_8243DB80` and H4 `sub_8243CCF8`, through the same `SetFunction`.
- Play still writes the lobby (stage, difficulty, character, clear flags) from outside, then writes
  `hodmods\fastplay.menu`; the main menu handler then gets A for one call. On the Single Player page Play writes the
  lobby again, then `hodmods\fastplay.start`; the proxy sets the cursor to 4 and presses A for one call. A is OR'd
  into the active user's mask and put back afterwards. Each step presses at most 3 times, 60 handler calls apart,
  never while a message box is open. `prepare_fastplay` clears the two signal files when it writes a request.
- Play waits 4 s for the Single Player page and 6 s for the stage after each signal; otherwise its key driving
  takes over as before (no window focus is needed when the proxy does it). Play removes each signal file once that
  wait ends (in a `finally`), and the proxy presses only while the file is there, so no press is left for later.
- H5 `sub_82479490` (the stage task's enter, stage vtable 0x821E9E34 +16): once a stage starts, the menu steps are
  off for the rest of that game session ("the stage started: menu steps off"). The main menu step also ends when the
  Single Player page comes up after its signal.
- Play reads this start's `hodmods\hodproxy.log` (the proxy writes it anew each start; `prepare_fastplay` moves the
  previous one to `hodproxy.prev.log`, else removes or empties it). When it shows "hooks in place (logos, title)"
  within 5 s, Play sends no Start keys on the logos and title for up to 20 s (the proxy does that); only then does
  its key loop run. It writes the menu signals only when the log shows "hooks in place (menus)".
- Re-checked in the game at 13:05 after the H5 and signal-removal changes: 10.8 s to the stage, all log lines, no signal file left.
- `hodproxy.log`: "hooks in place (menus)", "A on the main menu (Single Player), press 1", "Start the Game on the
  Single Player page, press 1".

Timings, cold launch to the stage (Play's "started" line, Dojutsu release, chapter 1):

| | main menu | stage started |
| --- | --- | --- |
| step 1 only (this session, same machine) | 12.0 s | 21.6 s |
| step 2 | 8.1-9.5 s | 10.8-12.2 s |
| step 2, Wrexxial v0.6.0 (15:17-15:24) | 7.6-10.9 s | 10.5-13.8 s |

Screenshot after the start: chapter 1's opening camera pan with the HUD (Soma), so the stage runs.
Wrexxial v0.6.0 (recomps/wrexxial/game, tools switched with use_game.py for the test): the same five log lines
(hooks in place for logos/title and menus, A on the main menu, Start the Game, the stage started), no signal
file left behind, and 12 s after the start chapter 1 runs with the HUD and the 29:59 timer.
