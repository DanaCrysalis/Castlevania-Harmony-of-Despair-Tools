# Review COLL: HoD proxy part of "Extended collision" (half/quarter blocks), uncommitted

Repo: C:\Users\<you>\Desktop\HoD Map Editor. Do NOT edit repo files, launch the game, download or commit. NEVER kill
processes by image name; only your own PIDs. Scratch folder: your own new folder under
C:\Users\<you>\AppData\Local\Temp\claude\5884175b14474b45\6a38c08c-66fc-47a5-a678-60e05e914204\scratchpad\collrev_<level>\
Python: .venv\Scripts\python.exe.

TIME LIMIT: about 5 minutes, then report; mark unchecked parts unverified.
SEVERITY: text issues are MINOR. MAJOR only for a game crash (including at boot), wrong in-game behaviour (above all
ANY change to stock collision when the feature is off or for stock codes), data loss, security, or touching base-game
enemies/AI.

Spec: docs/research/COLLISION_SHAPES.md (sections 2, 3 and the new 6), COLLISION_PROBES_FLOOR.md, COLLISION_PROBES_WALLS.md.
Under review:
- tools/hodproxy/collshapes.h (new: the ports, the self-check, the 14-byte entry jumps);
- tools/hodproxy/hodproxy.cpp (the git diff: env gate HOD_COLLSHAPES=1, byte/hash checks of 5+3 functions for
  Wrexxial v0.6.0, all-or-none patching at hook time, never in DllMain);
- tools/hodlib/enemyproxy.py (collision-shapes.keep keeps the proxy in place);
- tests: tools/hodproxy/test_collshapes.cpp/.py.
Optional: run `python tools/hodproxy/test_collshapes.py` (it compiles the game's recompiled functions; takes time).

Focus:
- exact equivalence for stock codes (the self-check's coverage: which inputs could still differ? floats, edge cells,
  negative coordinates, the override layer, moving platforms);
- the entry patch: atomicity, page protection, other threads running, a function shorter than 14 bytes, a relative
  jump inside the overwritten bytes, restoring on failure;
- DllMain size/thread_local rule (it crashed the game at boot once);
- behaviour without the env var must be byte-for-byte unchanged;
- 0x11-0x16 returned as 0x03 to other callers: any caller that could misbehave?
Report each finding as MAJOR or MINOR with file:line and how you verified it. Say plainly if there are no majors.
