# Custom enemy voice banks: runtime facts (static RE, 2026-11-29, nothing game-tested)

**Game-tested 2026-11-29, two corrections:** (1) 825993B0's gate words are at +0x18, +0x24 and +0x28 (a null test
between the first two), not three in a row. (2) The sound lists' arrays (and the stage manager) live above 0xE0000000,
which the SDK maps 0x1000 further on in host memory (REX_PHYS_HOST_OFFSET): read them at address + 0x1000
(tools/enemyai/hodai_sound.h host()). With both, the bank list names are exactly as section 1 says (seen in memory:
`DLC13:\data\sound\VX_ENEMY_B_imp_090.xsb` / `.xwb`), the load is ready within a second, and the cues are heard.

[seen] = read in the PPC code (TU2 image via tools/ppc.py); [inferred] = not checked. Builds on the "Research" section
of enemy-sounds-handover.md, and corrects it in places (marked **correction**).

## 0. Globals (all [seen])

| Address | What |
|---|---|
| `0x82930B10` | loader mutex handle (wait `82657aa8(h,-1)`, release `82657ab0(h)`) |
| `0x82902838` | loader control: `+4` state (0 idle, 1 queued, 2 kicked), `+8` live request count, `+0xC` write index, `+0x10` read index (both mod 32) |
| `0x8291A2A0` | **request ring**, 32 x 0x10C: `+0` type (0 free, 1 load, 2 unload), `+4` step, `+8` job ptr, `+0xC` char[0x100] path (load requests) |
| `0x8291C420` | **job table**, 64 x 0x1C: `+0` -1 free / 0xEFFF used, `+4` kind (1 xsb, 2 in-memory xwb, 3 streaming xwb), `+8` group, `+0xC` data ptr, `+0x10` size, `+0x14` owns-data byte, `+0x18` bank index (-1 none) |
| `0x8291CCE4` / `CCF4` / `CCF8` | sound-bank list: count / capacity (64) / **pointer** to the array |
| `0x8291CCE8` / `CCEC` / `CCF0` | wave-bank list: count / capacity (64) / pointer to the array |
| `0x8291CB84` | voice-language flag (non-zero: VX_ -> VXJ_) |
| `0x8291D9C8` | stage manager (0x110 heap object); `+8` flags, `+0x50` elapsed seconds (float) |

Capacities 64/64 and 96 cue slots come from the sound init `82590ED0` (config 0x74 = 0x40, 0x78 = 0x40, 0x70 = 0x60) [seen].
The loader runs on **its own thread** (`82590930`: `Sleep(8)`, lock, `8258FED8`, unlock, loop) [seen].

## 1. The sound-bank list (answer to Q1)

- **correction:** `0x8291CCF8` is a pointer to the array, not the array. Entry = 0x10C: `+0` char[0x100] name,
  `+0x100` XACT sound-bank handle, `+0x104` data, `+0x108` size [seen 825CEFA0].
- **In use:** `+0x100 != 0`. Free entries are all zero: the array is zeroed at init (825CEBD8), and a free does
  `memset(name,0,0x100)` + zero `+0x100..+0x108` (825CF188) [seen]. The name is stored by `strncpy(n = strlen)`, so
  it is NUL-terminated only thanks to the zeroing. A plain strcmp is safe.
- **Text at +0:** the exact string that `825912B8` gave to `82590680`, i.e. the **path after the VX/VXJ swap, with
  ".xsb"**. For example `DLC01:\data\sound\VXJ_ENEMY_X.xsb` when the flag is set. The worker (kind 1, step 3) copies
  the request's `+0xC` into its buffer and passes that to `825CEFA0` [seen 82590158, 82590478].
  - Base-game table banks have no request path. They get `[0x8291CB20]` + a table name instead.
- **When set:** at load completion, not at queue time. The flow is: step 5 of the request, after the file is read,
  then `CreateSoundBank` (XACT vtable +0x20) succeeds [seen].
  - While a bank is queued, its path is only in the request ring.
  - A failed open, read, alloc or create leaves no list entry.
- **When cleared:** at the unload request's step 2 (`825CF188(index)`), after step 7 waits for the bank's sounds to
  stop (category 1 for group 1, 0x11 for groups 2/3; a 100-pass counter at `0x8291A29C`) [seen].
- **The swap rule (825912B8) [seen]:** `fname` = text after the last `\`, `pfx` = fname up to the first `_`.
  - `pfx=="VX"`: flag 0 -> unchanged, group 2.
  - `pfx=="VX"`, flag set:
    - name ending in `SEL` -> `dir+"\VX"+rest`, **group 4** (never unloaded);
    - otherwise `dir+"\VXJ"+rest`, group 2.
  - `pfx=="VXJ"`: flag set -> unchanged; flag 0 -> `dir+"\VX"+rest`.
  - `pfx=="BGM"`: unloads group 1 first.
  - Anything else: returns, nothing queued.
  - `rest` = fname from its first `_`.
  - => Never end a tag in "SEL".

**"Loaded or queued" test** (exact compares; reading without the mutex is fine, a torn read can only cause one
extra load):
```
P  = mount ":" "\data\sound\" "VX_ENEMY_<TAG>"           // what we pass (<=122 chars)
E  = flag(0x8291CB84) ? dir(P)+"\VXJ"+strchr(fname(P),'_') : P
X  = E ".xsb" ;  W = E ".xwb"
queued   = any ring rec i<32: u32(rec+0)==1 && strcmp(rec+0xC, X)==0 || ==W
loaded   = any sb entry j<u32(0x8291CCF4): u32(e+0x100)!=0 && strcmp(e+0, X)==0
unloading= any ring rec: u32(rec+0)==2                    // stage-end unload still running
ready    = loaded && !(ring rec type 1 naming W) && (wave list entry: +0x100!=0 && name==W)
```
- `queued` -> wait.
- `loaded && !unloading` -> nothing to do.
- Otherwise call `825912B8(P)` once (see the per-stage flag in section 2).
- Play only when `ready`. The .xwb request is cleared at step 8, after `825CC968` reports the wave bank prepared
  [seen].

## 2. Per-stage identity (answer to Q2)

- **No store to `0x8291D918` found [seen]:** all 549 references are loads, so its writer goes through a pointer.
- **It can repeat [inferred]:** it is a heap object, and the same allocation order per stage gives the same address.
  Don't use it as an identity.
- **Recommended generation:** the stage manager's elapsed time `[0x8291D9C8]+0x50` (float).
  - It is 0 at each stage start and only grows (TIME_LIMIT.md, game-tested).
  - New stage = the manager pointer changed, or elapsed < last seen.
  - Keep one "tried this stage" bit per bank. A failed load must not be retried every frame, because each try holds
    2 jobs until stage end.
- **The list guard resets itself [seen]:** stage end queues unloads of groups 2/3 kinds 1+2 and kicks
  (`8247B834..884` in `82479998`, `825AF0A8..0F8` in `825AEEE0`). Both flows then poll `82591728` (loader busy) until
  idle, before going on (`8247B890`, `825AEF90`, `82479C0C/C48`).
  - The window where the list still says loaded but an unload is pending exists only during that teardown. The
    `unloading` term covers it.
  - A load queued then is processed after the unloads (FIFO, new job entries), so it is safe anyway.
- **Unknown [inferred]:** whether a same-stage retry or continue goes through the unload. The list test is right
  either way.

## 3. Path form (answer to Q3)

- **The stand-in's prefix [seen]:** its `+0xF3B4` std::string is set in the stand-in constructor `82250B78`
  (82250C38..C4C): `assign(mount)`, then `append(":")`.
  - The mount is `8259B9C0([0x8291D9D4], pkg)`, the char[0x24] entry, e.g. `DLC01` (the case as in the runtime
    log, ENEMY_DLLS.md:898).
  - So it holds `"DLC01:"`, with no backslash.
  - std::string layout: `+4` inline text or data pointer (pointer when `+0x18` cap >= 0x10), `+0x14` length.
- **The real caller [seen]:** the stand-in's Init `822510C8` (82252200..82252294) builds
  `F3B4 + "\data\sound\" (0x821E1924) + slot103name`, stores it at `+0xF35C`, and calls `825912B8`.
  - Dracula's DLL answers `VX_ENEMY_FC_DRACULA`. The game passes `"DLCnn:\data\sound\VX_ENEMY_FC_DRACULA"` (no
    extension), and the list then holds `...VX(J)_ENEMY_FC_DRACULA.xsb` (open seen in the runtime log,
    ENEMY_DLLS.md:154).
  - Players do the same at `824537B8`: the mount + ":", or `"game:"` (0x821E9224).
- **The proxy [seen]:** `pkg_entry` = `8259B9C0` returns the same char[0x24] mount name **without** the colon. Build
  `"%s:\\data\\sound\\VX_ENEMY_%s"`.
  - Don't reuse the opd form `%s:data/...`: it has no backslash.
- **The backslash is required [seen]:** `825912B8` does `strrchr(P,'\\')`. With no backslash it runs
  `strlen(NULL)`, i.e. reads guest address 0 and garbage follows.
- **Max length [seen]:** two 0x80 stack buffers. The result is `len(P)+1` (the VXJ swap) `+4` (".xsb") `+ NUL <= 0x80`,
  so **len(P) <= 122**.
  - Cue names: the cue slot stores them in 0x80 bytes (`+6`), and the swap buffer is 0x90, so keep cue names
    <= 120.

## 4. Function checks, arguments, threads (answer to Q4)

- **`825912B8(const char* P)` -> r3 = 0 always (void) [seen].**
  - Check words `825912B8: 7D8802A6 481C53F9 9421FE80 7C7D1B78 38A00080 38800000`.
  - It copies P into its stack buffers, and the queue copies it into the ring, so P may die after the call.
  - It locks the loader mutex inside `82590680` / `82590878`.
- **`82239218(const char* name, int x, int y, u8 force)` -> handle `(gen<<16)|slot`, or -1 [seen].**
  - Check words `82239218: 7D8802A6 9181FFF8 9421FF80 7C8B07B4 7CAA07B4 F9610050`, plus the inner `825993B0` gate
    words `+0x18: 817FD9C8 816B0008 556BA7FE`.
  - x and y become floats (the position).
  - -1 only when the gate refuses or no slot is free; an unknown cue still gets a handle.
  - **The name is copied:** `825919B0` swaps it into a stack buffer, and `825CE970` strncpy's it into the slot at
    `+6`. The game itself passes a stack buffer, so the name need not live on.
- **The gate [seen]:** force 0 plays only if `[0x8291D9C8]+8 & 0x1000` (rlwinm 20,31,31 = bit 12 LSB-0; the
  handover's "bit 11" names the same bit).
  - **Set** together with 0x20 at stage start in `82479998` (8247A6C8..6D0), right after the stage BGM is started
    with `82591818`.
  - **Cleared** in stage teardown `8247C4E0` (8247C7C8..7D8, from `82479998` / `82479568`), which also sets `+0x94 = 2`.
  - No other direct writers were found. A pause clearing it was not found [inferred: the bit means "stage running";
    menus or cutscenes inside a stage were not checked].
  - Use force 0.
- **Threads [seen]:** both are called on the game thread today. `82239218` runs from the enemy-think drain
  `82257310`; `825912B8` from the stand-in Init and `824537B8`.
  - Their locks: the loader mutex `0x82930B10`, and the cue mutex `0x82931704`.
  - The loader thread holds `0x82930B10` only for one worker pass. It unlocks around the blocking open (82590254),
    so a wait from the game thread is short.

## 5. Timing (answer to Q5)

- **Steps [seen]:** each request goes 1 -> 3 (open, blocking) -> 4 (async read, polled) -> 5 (register).
  - xsb: done (8) at 5.
  - xwb: 6 (wait for prepared, `825CC968`) -> 8.
  - The worker pass returns whenever a read or prepare is pending, and runs again ~8 ms later.
- **Estimate [inferred]:** a small bank is ready in about 2-6 passes, i.e. **1-3 frames**. A 1 MB xwb takes a little
  more. Poll `ready` (section 1) instead of counting frames.
- **Playing early:** a cue played before the xsb is registered gets a slot with the name copied, and resolves to
  nothing.
  - The handover found "unknown cue plays nothing", seen in the call path. Whether a pending slot is retried later
    [inferred: no] is not checked.
  - Safe, but wasted: wait for `ready`.

## 6. Unloading and limits (answer to Q6)

- **Don't unload [seen]:** the game unloads **all** group-2/3 jobs at stage end, ours included (section 2).
  - For each matching job `82590788` makes an unload request.
  - A job whose load failed (`+0x18 = -1`) still goes 7 -> 2 and is freed (the free calls accept -1 and NULL).
  - So nothing leaks past the stage.
- **Limits [seen]:**
  - **Request ring, 32:** `825908D0` refuses at 32 live requests, and each bank takes 2.
    - If the xsb queue fails, nothing happens.
    - If the xwb queue fails, the xsb stays queued **without a kick** (8259171C skips `82590878`).
    - So queue **one bank per frame**, and only when `u32(0x82902840) <= 28`.
  - **Jobs, 64:** each bank holds 2 until stage end, failed or not.
    - Before calling, check that >= 2 (better 4) are free (`+0 == -1`).
  - **Sound-bank and wave-bank lists, 64 each:** `825CEFA0` / `825CED10` fail when the count reaches capacity, so the
    load fails silently.
  - **Heap, 16 MiB:** the file is read whole into it (`82590ac8(size, ..., 0x800)`). If the allocation fails, the
    request is dropped silently (no crash; Charlotte's bank failed this way, SOUND_HEAP.md:231).
    - The stock budget is tight: boot banks 4.94 MB, a player voice bank about 1.25 MB, BGM up to about 5 MB
      (SOUND_HEAP.md).
    - **10 x 1 MB will not fit.** Budget about 64 KB per bank, a few hundred KB per level in total (soundbudget.py).
- **Same bank twice:** both copies load (more heap, jobs and slots). Cue lookup takes the first match, so it is
  harmless but wasteful. That is why the guard above exists.
