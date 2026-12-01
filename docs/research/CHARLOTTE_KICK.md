# Charlotte's kick in Harmony of Despair

Question: can Charlotte Aulin's kick (from Portrait of Ruin) be restored in HoD on Dojutsu's or Wrexxial's build, or has either build already restored it?

**Short answer:** no build has restored it. Nothing was cut in HoD that could be switched back on: the game has no kick frames, no kick animation and no kick state for Charlotte. Portrait of Ruin never let the player kick with her either. The jump kick appears only in PoR's opening cutscene. A kick would be a **new move**: new sprite art (data) plus a new player state in `dllCharlotte` (game code). That is not easy, and the code part cannot ship through our Mod Loader.

Confidence tags: **[data]** read from a shipped file, **[code]** read from the game's instructions, **[web]** from a public source, **[inferred]** a reasonable reading that is not fully proven. Nothing was run in the game.

---

## 1. What "the kick" is

- **Jump kick (dive kick).** This is the move people usually mean: a diagonal or straight-down kick in mid-air that bounces off what it hits. Jonathan has it in PoR and in HoD. The Castlevania Wiki's *Jump Kick* page names Charlotte as one of the "notable exceptions" among characters who can double jump. It adds that she is seen kicking a Mummy in PoR's opening cutscene, "although in the actual game it's impossible for her to perform one". **[web]**
- **Slide.** Charlotte's feet-first slide is the one kicking attack she really has, in PoR and in HoD. It is present and working in HoD (see 2.1).

So there is no PoR move to restore. The cutscene kick was never a playable move.

## 2. Evidence in the game

### 2.1 Sprite data: `data/opd/player/tpf/p_tpf.opd` (Charlotte)

Read with `tools/hodlib/sprites.py` (`Opd`/`Sprite`). It has 238 frames and 53 animations. **[data]**

- **No kick pose anywhere.** We rendered all 238 frames. They show standing, walking, jumping, book attacks (`at100`–`at106`), crouching (`sit00`–`sit04`), broom (`houki00`–`05`), hurt and down poses, stone (`stone0000/0001`), petrified frames, dual-crush (`gattai_taiki/start/loop`), spell learning (`learning stand/down/jump`) and `bust up`. None is a jump kick.
- **Attack boxes.** Player frames carry attack boxes in the opd hitbox list. Charlotte has only three frames with boxes, frames 70–72 (`sit04`), which are her slide. Each has a box over the legs, `(4,-12,25,12)`, plus a small one `(-4,-12,4,8)`. Animations 15 and 16 use them. Frame 28, a lying pose, has one tiny box and is not used by any animation. **[data]**
- **Unused frames:** 28, 41–43, 56, 57, 77, 83–85, 112, 131, 132, 160–162, 194, 237. They are spare book-attack, standing, crouching, jumping and stone frames, plus a downed pose and the bust-up. None is a kick. **[data]**
- **Comparison with characters who do kick:**
  - **Jonathan** (`tpm/P_TPM.OPD`): frames 138–140 (`2dan00`, diagonal kick, animation 29) and 141–142 (straight-down kick, animation 30), each with a leg attack box, for example `(0,-14,20,23)` and `(-8,-24,16,34)`. **[data]**
  - **Shanoa** (`syanoa/p_rplay.opd`): frames 173–174 are named `kick` (animation 49) and have boxes. **[data]**

  Charlotte's sprite has no counterpart to these.
- `p_tpfb.opd`, the other opd in the `tpf` folder (21 frames), has no boxes and no kick.

Scratch renders: `(research scratch folder, not in the repository)\kick\tpf.png` (all frames), `...\kick\unused.png`, `...\kick\c1.png`, `...\kick\c2.png`, `...\kick\tpm.png`.

### 2.2 Code: player state tables in `dllJonathan` vs `dllCharlotte`

The player modules were decrypted from `game/game-data/data/player_dll/*.dll` with the project's existing `work/re/notes_enemy_flags/xexdump/xexdump.exe` into the scratchpad only. We also read the TU2 code that both recomps generate, from `external/Harmony-of-Despair/generated/dll{jonathan,charlotte}`. **[code]**

- Each character DLL has a constructor that fills a table of **player states**. Each entry is a 20-byte object with a 5-entry vtable, stored at `owner + (slot+23)*4`. Slots run from 0 to 53, and the free/replace helper rejects 54 or more. Jonathan's constructor is `sub_83130090` and his free helper `sub_83131410`. Charlotte's are `sub_831C00F8` and `sub_831C1308`. Entry 0 of each vtable runs on entering the state. It writes a global **action id** to `owner+0x248` and the state's velocity and gravity to `+0x150..+0x15C`.
- Jonathan fills slots 1–28, 30–43 and 53. Charlotte fills slots 1–39 and 53. Their shared slots run the same code, with the same action ids and the same physics: 1–28, 30–32 and 34–35, and 33 too, which in Charlotte is moved into a shared helper.
- **Jonathan-only states:** slots 36, 38, 39, 40, 41, 42 and 43, with action ids 237, 224, 217, 33, 234, 235 and 187.
  - Slot 40 sets velocity −300 (up) with gravity 580. It asks the character for logical motion 10 (vtable `+0x45C`), then returns to the falling state (15) when the motion ends. That reads like the bounce after a kick connects. **[code; the meaning is inferred]**
  - The other Jonathan-only states are his whip and sub-weapon work. Slots 38 and 39 set fast horizontal motion (1500 and 1000).
- **Charlotte-only states:** slot 29 (action 253) and slots 37–39 (actions 258, 259 and 260). They are her spell casting and learning. No Charlotte state sets a kick-like velocity, and none points at kick frames, which do not exist anyway.
- **No dormant kick.** Charlotte's DLL has no unused or stubbed state left over from Jonathan's kick. Her table simply stops at the spell states. Slot 33 is the only one that looks like a stub, and it is the shared backdash-style state, not a kick.

Addresses below are the same in the base and TU2 data. Function addresses are TU2, as the recomps run them. Base-image functions in this area are about 0x20 higher.

| What | Jonathan | Charlotte |
|---|---|---|
| State-table constructor | `sub_83130090` | `sub_831C00F8` |
| Free/replace state slot | `sub_83131410` | `sub_831C1308` |
| Set animation (`owner+0x320`) | `0x8313CF80` (base) | `0x831CBC80` (base) |
| Pick an air/attack state from `owner+0x2B4`/`+692` | `sub_8313BD08` (sets slots 26–31) | counterpart in the same place |
| Kick-bounce candidate | slot 40, vtable `0x831234C0` | none |

### 2.3 Upstream builds

Read with `curl` on the GitHub API on 2026-11-08. **[web]**

- **Dojutsu/Harmony-of-Despair:**
  - all 176 commits;
  - its one release (v2026.10.18);
  - README;
  - issues: none listed, and the API returns an empty list.

  No mention of Charlotte, a kick, or restored or cut moves. The only "restore" commit, `bbec671` ("Restore six player modules and Soma overrides"), is about recompiled module files, not gameplay. `src/` mentions Charlotte only in data-file lists (`game_data.cpp`).
- **Wrexxial/HarmonyRecomp:**
  - all 58 commits, up to 2026-11-04;
  - 14 releases, from v0.2.0-beta to v0.5.1;
  - 22 issues and PRs;
  - README.

  No mention of a kick, of Charlotte's moves, or of restored content. The only Charlotte reference is the DLL load address in the README. Issue #12 ("MOD Support") is a general request. Our clone's `harmonyrecomp_dllcharlotte.toml` only adds one function boundary for the code generator.
- **birabittoh/rexglue-sdk:** 500+ commits, 42 releases and 2 issues, all about the recompiler, kernel, GPU and audio. Nothing game-specific.

Both builds recompile the same TU2 `dllCharlotte` unchanged, so both behave like the Xbox 360 game here.

## 3. What restoring would take

Since nothing is disabled, "restoring" means building the move from scratch. Three parts:

1. **Sprite art and animation (data)**
   - Draw about 3–6 kick frames in Charlotte's HoD style. PoR has no in-game frames to borrow, and the cutscene art is a different drawing.
   - Add the frames, an animation and leg attack boxes to `p_tpf.opd`, and put the pixels on a new or free `f_tpf*.csr` page.
   - Our `hodlib/sprites.py` reads opd files but cannot write them, so it needs an opd writer.
   - Effort: about 1–2 days of tooling, plus the art.
2. **Player state (game code)**
   - Add a new state class to Charlotte's table, in a free slot (40–52 are empty).
   - On entry it sets an action id, the kick animation, velocity and gravity.
   - While active it needs: attack-box damage, bounce on hit, landing, and cancel rules.
   - Add an input check (down + jump in mid-air, as for Jonathan) in Charlotte's air states, so the game can enter the new state.
   - The closest template is Jonathan's code, including his slot 40 bounce.
   - In a recompiled build this means host C++ hooks or overrides in the `dllcharlotte` module.
   - Effort: about 3–7 days for someone who knows the recomp, plus testing.
3. **Co-op.** The action id at `owner+0x248` is probably what other consoles see. Players without the change could show a wrong pose or desync. So every player needs the same build. **[inferred]**

**Data-only via our Mod Loader?** No.
- Our packages (`hodlib/chapterpack.py`) carry stage content: stage definitions, arcs, text and music. They do not carry player sprites or code.
- Even a replaced `p_tpf.opd` would do nothing on its own, because no code ever plays a kick animation for Charlotte.
- At most, a data package could change how an existing move looks.

**Game code?** Yes. It becomes a requirement for an upstream copy, per our rule never to patch our runtime.

## 4. Recommendation

- **Don't treat this as a restoration.** There is nothing hidden to unlock in either build, and the original PoR never had a playable Charlotte kick.
- **If what you want is her slide-kick:** it is already in HoD and works.
- **If the goal is a new jump kick for Charlotte:**
  - make it a feature request upstream, with the requirement below;
  - provide the art as data;
  - expect about 1–2 weeks in total, including art, tooling, code and co-op testing.

  It is low priority compared with editor and loader work.
- Nothing in the game needs testing to settle this. The sprite data and the state tables answer it, so we did not launch the game.

### Requirement text for upstream (if wanted)

> **Feature request: optional jump kick for Charlotte (new move, not a restoration)**
>
> HoD's Charlotte has no jump kick: `p_tpf.opd` has no kick frames, and `dllCharlotte`'s player state table (constructor at TU2 `0x831C00F8`, slots 1–39 and 53) has no kick state. Jonathan's has kick frames (animations 29 and 30) and extra states, for example slot 40, the kick bounce (vtable `0x831234C0`).
>
> Please add, behind an option that is off by default:
> 1. A new Charlotte player state in a free slot (40–52). On entry it sets an action id, animation N (supplied by a data package that adds kick frames with attack boxes to `data/opd/player/tpf/p_tpf.opd`), and diagonal-down velocity like Jonathan's kick. On hit it bounces like Jonathan's slot 40, then falls (state 15). On landing it returns to the normal states. Damage comes from the frame attack box, like Jonathan's kick.
> 2. Input: down + jump while airborne, after a double jump, matching Jonathan's rules. It must be checked in Charlotte's air-state update.
> 3. It must load only when the kick animation exists in the loaded `p_tpf.opd`, so stock data keeps stock behaviour.
> 4. In online play, only enable it when every player in the room has it (version or feature flag in the lobby), since other consoles cannot show an unknown action id.
>
> Acceptance: with the option on and the kick data installed, rapid frame captures show the kick frames and the bounce on hit. With the option off, or without the data, Charlotte behaves exactly as today.

## Appendix: method

- **Sprites:** rendered with `hodlib.sprites.Sprite`. Scratch scripts are in `(research scratch folder, not in the repository)\kick` (`sheet.py`, `frames.py`).
- **Code:**
  - assembly extracted from the recompiled sources (`asm.py`);
  - base DLL images decrypted with the existing local `xexdump.exe` and disassembled with capstone (`ppc.py`);
  - state tables extracted with `states.py`;
  - per-state action ids, velocities and animations read with `anim.py`, `vel.py` and `an2.py`;
  - Jonathan and Charlotte functions compared with `cmp.py`.
- **Upstream:** API dumps are in `...\kick\gh\`.
- **Web:** Castlevania Wiki pages *Jump Kick*, *Slide*, *Charlotte Aulin/Harmony of Despair* and *Portrait of Ruin Item Data/Actions*, read through the MediaWiki API.
- **Limits:**
  - We did not name every Jonathan-only state from code. Slot 40 as the kick bounce is inferred.
  - We did not trace where Jonathan's input check enters his kick.
  - The DLC characters' modules were not checked.
