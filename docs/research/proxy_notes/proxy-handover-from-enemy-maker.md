# HoD proxy hand-over from the Enemy Maker session ("Make-new-enemy tool for both recomps")

Written 2026-11-22 ~21:45 KST.

## 1. Open proxy work

**None uncommitted.** `git status` shows tools/hodproxy/* and tools/enemyai/hodai_exe.h clean against HEAD.

My last proxy commits:
- **99812ac** "HoD proxy: Extended collision". Files: collshapes.h (new), test_collshapes.cpp/.py (new), hodproxy.cpp, tools/hodlib/enemyproxy.py (collision-shapes.keep).
- **8e65d6c / df0c66a**: per-copy sprite names for base-game copies. hodproxy.cpp parses the `opd <name> <file>` line in baseclones.txt.
- **Comment-only edits**: collshapes.h's "rows 4 and 8 px above" comment went into 99812ac. Nothing pending.

Known small follow-ups, not done (review minors, all judged MINOR):
- The boot self-check doesn't drive the moving-platform (object) paths. They're covered offline by test_collshapes.py, and the 8-function size+hash pin ties that to v0.6.0.
- The trace labels in collshapes.h say "row 4 px away" for the 8-px row too (cosmetic).
- The page-protection restore in patch_entries ignores a VirtualProtect failure on restore (harmless).
- An idea from the main session: build_exe could reuse the tested dxgi.dll when the proxy source hash is unchanged, because rebuilds aren't byte-identical and each forced a new boot check.

## 2. Builds and tests

**Fingerprints (md5):**
- tools/bin/hodproxy/dxgi.dll: **471b2df5be67f5c5d5a6ef958aac2e46**. This is the main session's latest 0.4.0-ALPHA rebuild, from the same source as 99812ac. NOT boot-checked by me; the user said no more re-tests.
- recomps\wrexxial\game\dxgi.dll: **789e31c6674f7f1c5dbc0ff8f4e6e7f5**. The previous 0.4.0 rebuild, partly checked (part 34): collision off PASS; collision on, self-check equal and standing on a bottom quarter PASS. The game was then closed by something else, probably another session's Stop, before the 0x13/0x14 checks.
- game_fresh_v060's dxgi.dll: I didn't check it. The main session reinstalled 0.4.0 there.

**Builds tested in game with this source:**
- bd4ff976: full collision pass.
- 6a78ff05: boot off/on and the block checks PASS (part 32).

Results are in side-session-notes\local_c47badf5-ccb1-446a-9e12-c0ecf4d1d9b7\game-test-results-2026-11-15.md (parts 24-34).

**Owed in-game tests** (side-session-notes\local_c47badf5-...\owed-game-tests.md):
- **Done:** 224 (boot without the mod) PASS. 225/227/228/229 are effectively covered by parts 31-33 on bd4ff976/6a78ff05: every block from every side, landings, slopes, patrolling enemies.
- **Still owed:** 226 (Chapter 1 with the mod on), 230 (two players online), 231 (game_v060_tag build check). 232 (Play leaves another install's game running) PASSED in part 33.

## 3. Rules I followed (beyond the standing ones)

- **kMark** (hodproxy.cpp:93) = "dxgi.dll proxy for HarmonyRecomp enemy modules". enemyproxy.py uses it to recognise our dxgi.dll (file_has_mark); never change it.
- **Log lines the tools/tests parse or check:**
  - "hodproxy 2 (… AI engine N)"
  - "modules: …" (match / refused / none added)
  - "RegisterRecompiledModule hooked"
  - "baseclones: stage hook in place"
  - "fastplay: …"
  - "collshapes: on (self-check: N comparisons equal in X ms; …)" or "collshapes: off (<reason>)"
  - "bcx: line N refused: unknown"

  Play/fastplay and our test runners grep these; keep the wording stable or tell the sessions.
- **baseclones.txt** (written by tools/hodlib/enemyproxy.base_clone_settings; parsed in bcx_read_settings):
  - An `engine N` line must equal hodexe::kEngine, or the whole file is refused.
  - Then `clone <game> <mode> <spr> <hex|->`, optional `gravity <game> <k>`, and optional `opd <game> <file>`.
  - Unknown lines are refused singly ("unknown"); an old proxy must keep the clone.
  - Whole-file limit: 8 MB (enemyproxy MAX_BASE_CLONES_BYTES) and 64 clones (MAX_BASE_CLONES).
- **modules.txt**: one line per module, naming this rexruntime build (name + timestamp + size); a mismatch is refused.
- **hodexe::kEngine coupling:** hodai_exe.h's kEngine (currently 2) must equal enemyproxy.EXE_ENGINE. Bump both with any change to the base-clone AI engine in hodai_exe.h. The DLC module engine is separate: hodai_engine.cpp, its version = enemymodule.engine_version (a source hash, currently 1b48d0cdce10), and it doesn't touch the proxy.
- **Keep files** in hodmods\: fastplay.keep (unless fastplay.off) and collision-shapes.keep keep the proxy in place (enemyproxy._kept); sync never deletes collision-shapes.keep.
- **Extended collision:** only with env HOD_COLLSHAPES=1 (play_chapter --collision-shapes sets it for levels needing it) AND the size+FNV hash pin of 8 functions for Wrexxial v0.6.0. All-or-none 14-byte entry jumps at hook_register time, never in DllMain. Trace: HOD_COLLSHAPES_TRACE=1 (cap 20000).
- **Base-game rule (user):** never edit or hook original base-game enemies/AI; act only on copies (copied vtables per clone object).

## 4. How I build and boot-check

- **Build:** `tools\hodproxy\build.cmd`. It calls tools\vsenv.cmd for the MSVC libs and uses the portable LLVM in toolchain\clang+llvm-20.1.8 (clang++ -O2 -std=c++20, static, lld, dxgi.def). The output is tools\bin\hodproxy\dxgi.dll.
- **Offline tests:**
  - `python tools/hodproxy/test_collshapes.py` (compiles the game's recompiled functions plus collshapes.h with build.cmd's flags; 10 tests, includes the full self-check).
  - The keep-file test (tools/hodlib, 11 tests).
- **Boot check:** Wrexxial v0.6.0 in recomps\wrexxial\game only (Dojutsu is dropped). Through the shared lock (Desktop\COMPUTER_TEST_LOCK.md).
  1. Collision off: the editor's Play of a plain level, or a plain start via gamepaths.launch_command. Never run-game.ps1 for Wrexxial; it refuses now.
  2. Collision on: a level needing Extended collision through Play. Pass = "collshapes: on (self-check: 1596036 comparisons equal …)".

  After Play, the game's dxgi.dll must equal tools/bin's (Play's sync places it). Pass for 1 = the stage reached, normal hook lines, no collshapes line. Restore the folder afterwards (Play copy, hodmods, dlc_packages.txt in CRLF).
- **Runner scripts** are in my scratchpad (gt15\slot1.py, run_coll.py); copies of gt.py/run_m4.py are in side-session-notes\local_c47badf5-...\tools\.

hodai_exe.h (the base-clone AI engine) stays with me, unless the user decides otherwise.
