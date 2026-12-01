# Local co-op: is the PS3 couch co-op hidden in the Xbox 360 code?

Research only (2026-11-29). Nothing was built, launched or changed. Code looked at: Wrexxial's HarmonyRecomp v0.6.0
(`recomps/wrexxial/HarmonyRecomp`, its generated PowerPC-to-C++ in `generated/Default`, and `rexglue-sdk`).

## Summary

- **PS3:** up to **4 local players on one shared screen** (no split screen), using the game's existing zoom to keep
  everyone in view. Online stays at 6. It was a PS3-only feature; the Xbox version never got it.
- **Xbox code: partly there, not switchable.** The engine's input layer is built for 4 pads, and every player object
  carries its own pad index. But the game only ever makes **one local player**, fed by the one "active" pad picked on
  the title screen. There is no hidden menu entry or flag that turns local co-op on. (Strings in `default.xex` could
  not be searched: the file is compressed.)
- **The recomp:** by default every controller drives player 1 (`merge_controllers = true`). Switched off, each pad is
  its own user, but the runtime only signs in **user 0**, so pads 2-4 have no profile.
- **Realistic route: two (or more) game windows on one PC, joined through Wrexxial's online code**, with a local
  copy of Wrexxial's room server. Each player gets their own window, camera and HUD (side by side, like split
  screen). It needs no exe or runtime change, but it does need a small piece of proxy code. Two instances can't both
  bind the game port, and each one needs its own pad. **Medium effort, and untested.**
- **True one-window couch co-op** (like PS3) would mean creating extra local players, signing in users 1-3, and a
  shared camera, all through hooks. **Hard**, and full of "the one local player" assumptions. Not recommended.

## 1. The PS3 version's local co-op

| Point | Finding | Source |
| --- | --- | --- |
| Players | Up to 4 local players on one console; online up to 6 | [Game Informer, 2011-07-07](https://www.gameinformer.com/games/castlevania_harmony_of_despair/b/ps3/archive/2011/07/07/castlevania-harmony-of-despair-finally-coming-to-playstation-network-adds-local-co-op.aspx) ("4-player local co-op play"); [Siliconera](https://www.siliconera.com/castlevania-harmony-of-despair-with-couch-co-op-coming-to-psn-next-week/) |
| Exclusive | PS3-only; the Xbox version is internet co-op only | [Wikipedia](https://en.wikipedia.org/wiki/Castlevania:_Harmony_of_Despair) |
| Screen | One shared screen, no split; the view zooms out to fit everyone, so characters get small | [GamingBolt review](https://gamingbolt.com/castlevania-harmony-of-despair-ps3-review) |
| Bundled | Julius, Yoko and Chapter 7 (paid DLC on Xbox) | Game Informer, Wikipedia |

Not confirmed by any source found: which modes allow local players (co-op chapters, Survival, versus), whether local
and online players can mix, how the HUD shows per-player HP/MP, and why Xbox never got it. No Xbox title update ever
added it.

The Xbox game already has the zoom the PS3 reused (right stick). On Xbox, though, the camera follows only the local
player.

## 2. What the Xbox code has

All addresses are guest addresses in the v0.6.0 recompiled code.

### Input: built for 4 pads (CONFIRMED in code)

- `sub_82765818` is the game's `XInputGetState` wrapper (it calls `XamInputGetState`). Its only caller is the
  engine's pad poller `sub_8260FC50`, which reads the user index at pad+16. The device manager `sub_8260BD10` keeps
  an array of pads and refuses indices of 4 or more. This is ordinary 4-pad engine code.
- The input manager `*(0x8291DA20)` maps ports to pads (`+736 + 4·port`) and keeps a mask block per pad
  (`+752 + 144·pad`), as `FAST_PLAY.md` already notes. `sub_825C3FC0(button, user)` reads any user 0-3, and user 4
  means "any of the 4 pads".
- `sub_82445228` / `sub_824451B0(button, user)` take a fast path when `user` equals the active user
  (GAME_STATE+4), and otherwise ask the input manager for that user's pad.

### Players: each one has a pad index, but only one is local (CONFIRMED in code; meaning of the fields INFERRED)

- The player's input builder `sub_824495E8` reads every game button through `sub_82445228` and friends with
  **user = player+2356**. It only runs when player+2352 is 1 (local) and player+2380 is 1.
- The stage loader `sub_82479998` makes the players:
  - **single player** (GAME_STATE+4038 set): one player through `sub_8245CD58`, with +2352 = 1 and
    **+2356 = GAME_STATE+4**, the active user;
  - **online:** a loop over the session members (`sub_82441B70(i)`). A member is local (+2352 = 1) when it equals
    `sub_82441B00()`, the session member for the active user; every other member is remote (+2352 = 2). Each one is
    made by `sub_8247B9D0`, which for a local player again sets **+2356 = GAME_STATE+4**.
- So the per-player pad index is real, but it is only ever written from the one active user. Nothing makes a second
  local player.

### Active user: picked on the title screen (CONFIRMED in code)

- `sub_82223C30(user)` stores GAME_STATE+4, for user < 4.
- The title/menu controller `sub_824802F8` loops over pads 0-3 and checks Start (5) or A (13). The pad that pressed
  is checked with `sub_82655E68` (likely "signed in") and becomes the active user. This is the standard Xbox "press
  Start on any pad" pattern, not local co-op.

### Remote players can't be driven by a second pad

A remote player (+2352 = 2) skips the input builder. Its state comes from the network: packets are pushed by the
net thread and drained in the player's update (`RESEARCH_BEHAVIOUR_FACTS.md`, `824626F0`). Turning one into a
"local" player on the same machine would mean two local broadcasters sharing one session member. That doesn't work
without a real second peer.

### Menus, strings, debug flags

- **No local-co-op menu entry, flag or debug switch was found.** The only player-making paths are the two above.
- `default.xex` is compressed (`XEX2`, no plain strings), so a string search needs the loaded image. That would be a
  memory dump during a game test, which wasn't done.
- The camera and HUD code were not traced.

## 3. What the recomp does with several controllers

- `rexglue-sdk/src/input/input_system.cpp`:
  - **On (default):** `merge_controllers` makes all pads drive user 0. Pads 1-3 report "not connected".
  - **Off:** in F6 > Controls this is "All controllers control player 1"; each pad is its own user.
- The input backend is `input_backend` (SDL by default, or XInput). SDL hands out the slots itself. Input isn't gated
  on window focus by the runtime, but SDL's own default drops pad events when the window is in the background. The
  environment variable `SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS=1` should lift that; not tested. The XInput backend
  reads pads regardless of focus.
- **Only user 0 has a profile.** `XamUserGetSigninState` returns signed in only for user 0, both in the SDK
  (`xam_user.cpp`) and in Wrexxial's netplay hooks. `XamUserGetSigninInfo` answers "no such user" for anyone else.
  So pressing Start on pad 2 likely leads to a sign-in prompt or a refusal (not tested).

## 4. Verdict

**Partly there, not switchable.** The 4-pad input layer and the per-player pad index are engine plumbing that local
co-op would need. Everything above that is missing: a second local player, profiles for users 1-3, a camera for
several players and menus per player. The PS3 port added those itself.

### Route A: two windows through the online code (recommended if wanted; Medium)

Each player runs their own copy of the game. The copies join each other as an online game, through a **local** copy
of Wrexxial's room server (`server/hrnp_server.py`, standard-library Python, UDP 47660), with `netplay_server =
127.0.0.1`. The game's own co-op sync does the rest. Up to 4 windows fit HoD's online limit of 6.

What it needs, none of it an exe or runtime change on disk:

1. **Separate game copies, each with its own `harmonyrecomp.toml`:** `netplay_enabled = true`, its own
   `netplay_name` (the XUID is a hash of name and host name), its own `netplay_port` (47658, 47659, …), and its own
   `user_data_root` (so the saves stay apart).
2. **The game-port clash (proxy).** The game binds its UDP port 1000. Wrexxial maps that to host port 49000
   (`gamesock.cpp`, `kHostPortOffset`), and a failed bind fails session creation, so the second copy can't host or
   join. Over the virtual network the real port isn't needed, because game ports travel inside Wrexxial's own packets.
   So the HoD proxy (`dxgi.dll`, in memory only) can hook the host's `bind`/`getsockname` imports in copy 2+, bind
   port 0, and report 49000 back. The alternative is to ask Wrexxial upstream for a `netplay_host_port_offset`
   setting (a few lines).
3. **One pad per window (proxy or config).** Every copy must play as user 0, because only user 0 is signed in. So
   copy N needs physical pad N to appear as pad 0. With `input_backend = "xinput"`, a proxy hook on the host's
   `XInputGetState`/`XInputSetState` imports can swap the slots per copy (a few dozen lines). With SDL,
   `SDL_GAMECONTROLLER_IGNORE_DEVICES` only works if the pads are different models.
4. **A launcher** (Mod Loader or Play): it makes the copies, writes the settings, starts the local server and the
   copies, and places the windows side by side. Then one window hosts and the others join by room code.

What it gives: each player has their own camera and HUD, a better view than PS3's shared, zoomed-out screen. The cost
is running 2-4 full game instances (GPU, memory) and joining through the online menus each time.

Unknowns to test, after the user's go-ahead (on game copies, with the lock):
- that both copies start and run at full speed together;
- that a copy whose real bind went to port 0 still hosts and joins over the virtual network;
- that the copies reach each other directly through the local endpoints Wrexxial exchanges (`online.cpp`), not
  only through the relay;
- that pads are read in the background;
- that audio from 2-4 copies is acceptable.

### Route B: real one-window couch co-op (Hard; not recommended)

Hooks through the proxy would need to:
- create 1-3 more local players in `sub_82479998`/`sub_8247B9D0`, with +2356 = 1..3;
- answer sign-in, XUID and profile calls for users 1-3;
- give each extra player a session member (online) or a stand-in (offline);
- write a shared camera that zooms to fit;
- make the pause and inventory menus work per player;
- find every place that treats the active user as "the" player (saves, HUD focus, results screen).

Most of this is game semantics that can only be checked in game, so it means many RE and test rounds. The proxy is
owned by the behaviour-engine session.

## Not verified

- Every in-game claim above. No game was launched.
- The strings in the loaded game image.
- The camera and HUD code.
- What `sub_82655E68` really checks.
- Whether the player's +2380 is "controllable" or something else.
- The PS3 details marked "not confirmed" in section 1.
