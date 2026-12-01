# Chapters 33–99: the plan for one game mod, single player and online, save-safe

Started 2026-11-08 at the user's request: "Just make a mod that works for both SP and online" and "Make sure the mod is
Save safe, even if it doesn't record records at a certain point." The limits it lifts are in
[DLC_99_AND_HODPATCH.md](DLC_99_AND_HODPATCH.md) §3.2–3.3 (S1–S6, C1–C7) and §3.1 (P7 online masks).

## Rules

1. **Save-safe first.** The game's save holds records for exactly 32 chapters (C4: `[32]` arrays, 15,104 bytes, full).
   For a chapter above 32 the mod **skips every write** that would land past those arrays (best time, high score,
   clear flags, music picks) and makes the matching **reads return "no record" / the stage's own music**. Records for
   33–99 are not kept at first; a records file owned by the loader can come later without touching the save.
2. **No machine code in the mod.** A `.hodmod` names loader functions and gives them inputs (the rule from
   2026-11-07). Code injection is one more loader capability, `code-inject`, made of a few **templates** the loader
   itself turns into x86 code (below); the mod gives each template its parameters: where, which guest value, which
   limit, which branch. The loader warns before such a mod is turned on, as it does for `code-patch`.
3. **Guarded.** Every hook site is found by pattern inside the host function of a named guest function and checked
   byte for byte against what the mod expects (as code patches are now). Any mismatch: the mod is incompatible.
4. **Both builds.** Dojutsu's (MSVC/clang-cl, release v2026.10.18) and Wrexxial's (clang, v0.5.1 and its setup
   builds) compile the same guest code differently: each site has its own parameters per build family.
5. **Online needs everyone.** The mod changes what the game sends between consoles (chapter numbers above 32, masks):
   every player in a session needs it, set the same way, with the same chapters installed at the same numbers. The
   loader says so. Chapter 32 stays kept for the editor's Play.
6. **Behind a tick.** The loader allows chapters above 31 only while this mod is on and the user ticks the option
   (the user's rule of 2026-11-07); without both, nothing changes.

## What the recompiled code looks like (Dojutsu, `sub_82479998`, the best-time write C5)

Guest code (`harmonyrecomp_recomp.3.cpp`): `r11 = ((r30*2 + difficulty) + 3319) * 4`, `r10 = load(r29 + r11)`
(old best time), `cmpw cr6,r31,r10`, `bge skip`, `stwx r31,r11,r29`. Compiled (host rva 0x1C35E2…):

```
lea  rax,[rcx*4+0x33dc]        ; the byte offset of best_time[ch-1][d] in the save block
add  eax,[rdi+0xe8]            ; + r29 (save block)          rdi = the guest context, rsi = guest memory
...  load, bswap -> [rdi+0x50] (r10)
cmp  eax,ecx                   ; r31 (new time) vs old
jge  0x1c3660                  ; 7d 24: no new record -> skip the store
bswap eax / mov ecx,[rdi+0xe8] / ... store to [rsi + r29 + r11]
```

Guest registers live in the context struct (rN at `[ctx + 8*N]`, cr fields at `+0x13c..`), so a hook can read
`r30` (chapter − 1) at `[rdi+0xf0]` right there. The store is guarded by one conditional jump: the hook is "also take
this jump when r30 ≥ 32".

## Templates (loader functions; x86 made by the loader)

| Template | Does | Parameters |
|---|---|---|
| `branch-if-above` | At a conditional jump (rel8/rel32), also take it when a guest register (32-bit, unsigned) is ≥ a limit | site, ctx register (rdi/rbx/…), guest register number, limit |
| `skip-if-above` | Jump over a run of instructions (a store) when a guest register is ≥ a limit | site, length, ctx register, guest register, limit |
| `value-if-above` | After a load, replace the loaded guest value (a record read) with a default when a guest register is ≥ a limit | site, ctx register, guest register to test, guest register to set, limit, value |
| `clamp-shift` | Make a shift by ≥ 32 give 0 (the online masks: package 64–99 and chapter 33+ bits stop aliasing) | site, mask immediate |

Mechanics: the loader allocates an executable block within ±2 GB of the exe in the game process, writes the cave
(the template's check, then the original instructions it displaced, then a jump back) and replaces the site with a
`jmp rel32` plus NOPs. Displaced instructions must be position-independent (no relative jumps or rip-relative
operands); the mod builder (`tools/make_hodmods.py`) checks that with a disassembler, the loader checks the exact
bytes. Applied early (as the game starts, before it reaches the chapter screens).

## Sites (single player)

| # | Where | Template | Note |
|---|---|---|---|
| S1 | chapter-select slots (`stage-list-99`, 72 code sites in both builds) | code-patch (exists) | room for 99 entries |
| S2 | Dojutsu's unlock hook, 64 entries | code-patch | raise to 99 entries |
| C1 | `sub_82225238`, `sub_822251E0`: `(ch−1) ≥ 32` → locked | code-patch + `branch-if-above` | 33–99 always unlocked (C2's mask has 32 bits per difficulty) and C3's 32-entry lobby table is never read for them |
| C5 | `sub_82479998`: best time, high score writes | `branch-if-above` | skipped for 33+ (clear flags are already bounded) |
| C6 | `sub_82415780` score/time panel; `sub_82593438` stage-start music keys | `value-if-above` | "no record"; the stage's own music |
| T | text bank 64–99 (`sub_825B3890`, id splitters) | later | names for packages 64–99 (R13) |

## Sites (online)

| # | Where | Template | Note |
|---|---|---|---|
| C3 | lobby stepping loops `sub_824073A0`, `sub_8240B700` (unbounded upward over a 32-pointer table) | `branch-if-above` | stop at 32 table entries; chapters 33+ use the always-unlocked path |
| C7 | chapter presence mask (bit ch−1, `sub_82594168`), the profile message's 32 chapters of music keys (`sub_823EF8F0`) | `clamp-shift`, `value-if-above` | 33+ never set wrong bits; their music keys are the default |
| P7 | DLC masks (`sub_82442168`, `sub_82477BD0`/`sub_824766A0`) | `clamp-shift` | packages 32–99 are invisible to the masks (as 32–63 already are) instead of 64–95 aliasing 0–31 |

Online then works for chapters 33–99 and packages above 31 among players who all have the mod and the same installs;
the game cannot tell a player without them apart (its masks have 32 bits), so the loader warns.

## Testing

- Builder: every site found once in each build; displaced bytes position-independent (capstone).
- Single player, both builds: a chapter installed as 45 is listed, selectable, starts and ends; the save file's bytes
  outside the 32-chapter arrays are unchanged after finishing it (save-safe check); chapters 1–32 keep their records.
- Online: two game instances on this PC over LAN with the mod on both: lobby opens, chapter 45 is chosen and played
  by both, no crash; same with a package above 63.

## Status

- 2026-11-08: plan written; the C5 site read in Dojutsu's exe (above). Next: the remaining sites in both builds,
  then the templates in `hodlib/hodmod.py`, then the loader option and the tests.
- 2026-11-08, later: save audit done. Only the best-time and high-score writes (C5) are unbounded; the score panel and
  the stage-start music (C6) read past the records; the music menu never lists a chapter above 32 (it lists cleared
  chapters only, and those can't be marked cleared). Dojutsu and Wrexxial v0.5.1 compile these spots byte for byte the
  same. The user wants one combined mod ("Chapters and packages up to 99").
- **Paused** at the user's choice the same day, before any of it ran in the game. If it resumes, the upstream route
  (source changes in `external/Harmony-of-Despair-more-dlc`, see its `docs/MORE_DLC_PACKAGES.md`) is the way.
