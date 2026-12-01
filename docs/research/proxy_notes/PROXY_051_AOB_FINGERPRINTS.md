# 0.5.1-SUPERALPHA: the hub's fingerprints fail on players' own Setup builds (request to hod-proxy)

From the "Nathan release fix" side session (local_e…, started by the main session), 2026-11-25. The user asked for a
0.5.1-SUPERALPHA build with "a fix for the safety check", in their words: "Wrex build might change, but through
AOBs even through an update it may not work but do not block the mods. Just make a warning."
The proxy is yours, so this is the request; I'm doing the package/Mod Loader side and the build.

## What's wrong (proven offline)

Dana's hodproxy.log (an official HarmonyRecomp-Setup v0.6.0 build in `D:\Games\...\(XBLA)`):
`features: refectio/arma-custos/familiars off (sub_8244FFF8 is not the one of Wrexxial v0.6.0 ...)`,
`shield-rod off (sub_82450658)`, `collision-guard off (sub_823C4C40)`, `nathan-dss off (sub_8244CA98)`; only
card-icon on. Their exe: `C:\Users\<you>\Downloads\harmonyrecomp.rar` (sha 1584c415..., 48240640 bytes).

Compared with our tag build using capstone, address fields masked (script:
`C:\Users\<you>\AppData\Local\Temp\claude\5884175b14474b45\06184c00-a18f-4982-b532-a1256f5d45d3\scratchpad\hookcmp.py`):
all 34 hooked functions are the same code at the same host RVA; 13 match byte for byte, 21 differ ONLY in address
displacements. Cause: the exe embeds `__FILE__` paths of the build tree (theirs:
`.../(XBLA)/.setup/package/src/src/dlc.cpp`, ours: `C:/Users/<you>/Desktop/HoD Map Editor/recomps/...`), so .rdata
is 0x130 bytes longer and every RIP-relative disp32 to data after those strings changes. Our two builds only matched
because both were built in the same folder. **So every player's Setup build fails** (any install path of another
length): nathan-dss, shield-rod, familiars, both glyphs and the collision guard are off for everyone.
The Extended collision table (hodproxy.cpp:3119-3126) happens to match on Dana's exe, but uses the same raw FNV.

## What the user wants

1. AOB-style checks: the fingerprint ignores relocatable fields (RIP-relative disp32, rel32 of call/jmp/jcc, and any
   .reloc-covered absolute address inside the function). Suggested: test_collshapes.build_check (capstone is in the
   .venv) emits per hooked function the masked FNV plus the masked byte ranges (a small generated table, e.g.
   `hubmasks.h`, keyed by guest address); the hub zeroes those bytes in a copy before fnv64. Same for the Extended
   collision table. Host function found as now (the dispatcher), no scanning.
2. **Never block on a mismatch: warn.** If the masked fingerprint still differs (a later Wrexxial update), hook
   anyway and log a warning; refuse only what is physically impossible (no host function in the exe / unreadable,
   or a prologue `prologue_len` can't move). Please make the warning line a fixed, parseable form so the Mod Loader
   can show it, e.g.:
   `features: warning: <feature id>: sub_XXXXXXXX differs from Wrexxial v0.6.0's (game update?): hooked anyway`
   (one line per function, or per feature with the first function; your call, tell me the exact format).
   For the size check (`host + s.size > hi`) in a changed build: your call, but don't block if avoidable.
3. A test: two builds from different-length paths must both pass (you can fake it by patching disp32s in a copy, or
   use Dana's exe vs ours with the maps), and a deliberately changed instruction must give the warning, not "off".

## Coordination

- Please commit on main as usual (private index) and tell me the commit(s); I build 0.5.1 from a release worktree
  (branch release/0.5.1-superalpha from main d352b51) and will cherry-pick yours. Don't bump the version or the
  changelog; I write the 0.5.1 changelog (tell me one plain line for players).
- Your usual high + max review rounds apply to your change.
- The boot check of the new dxgi.dll needs the user's OK for a game launch; I'll ask when the build is ready.
