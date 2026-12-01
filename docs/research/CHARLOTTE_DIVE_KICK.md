# Charlotte's jump kick, modelled on Soma's

Question: how could Soma's downward jump kick be copied to Charlotte, using her existing sprite frames and Soma's unlock rule?

**Short answer:** Charlotte already has Soma's jump-kick code. Her `dllCharlotte` contains the same kick state, input check, physics, damage formula and bounce as `dllSoma` and `dllJonathan`. One character method switches it off: it returns 0 for Charlotte and 1 for Soma and Jonathan. So the work is small:

- **Code:** turn that switch on and point her two kick actions at new animations. This is about four data words inside her DLL, done by an upstream build behind an option.
- **Data:** add two animations to `p_tpf.opd`, made from her existing frames 139–141 plus attack boxes. No new art is needed, but our tools cannot write opd files yet.

Our Mod Loader cannot ship any of it. The total is about 3–5 days, mostly testing.

This corrects [CHARLOTTE_KICK.md](CHARLOTTE_KICK.md), which said Charlotte has no kick state and guessed that Jonathan's slot 40 is the kick bounce. The kick is shared slot 22, and the bounce is in that slot's update (section 2).

Confidence tags: **[code]** read from the game's instructions, **[data]** read from a shipped file, **[inferred]** a reasonable reading that is not fully proven. Nothing was run in the game.

Addresses are TU2, the code both recomps run, unless marked "base". Data addresses are the same in both. Module image bases: `dllSoma` 0x83090000 (code 0x830A0000), `dllCharlotte` 0x831B0000 (code 0x831C0000), `dllJonathan` 0x83120000 (code 0x83130000).

---

## 1. Soma's jump kick

### 1.1 Where it lives

- `dllSoma`'s factory `sub_830A0000` creates the 840-byte player controller ("ctrl", called the status object in [LUCK.md](LUCK.md)). Its vtable is `0x83092E50`, and its base-class constructor is `sub_830A3C68`. **[code]**
- The state-table constructor is `sub_830A00F8`, with the slot helper `sub_830A1320`. Soma fills slots 1–28, 30–39 and 53. **[code]**
- **The kick is state slot 22** (vtable `0x830933CC`):
  - entry 0, on enter: `sub_830ADF90`;
  - entry 1, update: `sub_830A2BD8`, which jumps to `sub_830AE1A8`;
  - entry 4: `sub_830AB598`, which resets ctrl+604/608/612 to the free values 6/3/6. **[code]**
- States change through `ctrl->vt[0x158](state, arg)` (`sub_830A69B0`). It stores the next state at ctrl+580. The per-frame driver `sub_830A42E8` then switches states and runs each state's entries. **[code]**

### 1.2 Input and unlock rule

`TryJumpKick` is `sub_830AB978` (base `0x830AB878`). **[code]**

```
bool TryJumpKick(State* s) {
    Ctrl* o = s->owner;
    if (!o->vt[0x258]())        return false;  // character allows the kick: Soma 1, Jonathan 1, Charlotte 0
    if (!o->doubleJumpUsed)     return false;  // ctrl+598, set when the double jump starts
    if (!(s->input->held & 8))  return false;  // Down held
    if (o->byte724)             return false;  // infinite-double-jump flag, see below
    if (o->vt[0xA8]())          return false;  // body+312: special form (see below)
    o->vt[0x158](22, 0);                       // enter the kick
    return true;
}
```

- **Callers.** Every airborne state except the first rising part of the jump calls it when Jump is pressed. The caller first checks that ctrl+556 == 1 (local control) and ctrl+608 == 6 (not attacking). The kick is tried before the double jump, `TryDoubleJump` (`sub_830ABA30`). **[code]**

  | State | Update function |
  |---|---|
  | 12 (double jump) | `sub_830ADD38` |
  | 13 | `sub_830ADB00` |
  | 14 | `sub_830ADEA8` |
  | 15 and 16 (falling) | `sub_830AD128`, via `sub_830AD320` / `sub_830AD4D0` |

- **Buttons.** Held bit 3 is Down and pressed bit 4 is Jump. The crouch update `sub_830AE818` confirms this: the same two bits start the slide (state 10). **[code]**
- **Double-jump flag.**
  - The double jump's enter function `sub_830ADC60` sets ctrl+598.
  - The jump enter `sub_830AD858` and the landing helper `sub_830ABB10` clear it. **[code]**
- **Flag +724.** It blocks the kick. It also stops the double jump from setting +598, so the double jump can repeat. It is set through ctrl vt+0x1B4. The caller was not traced, and the meaning is **[inferred]**.
- **body+312.** In this state the main module swaps the whole animation set for a few fixed indices (`sub_8244A250`). That is probably the skeleton form after dying in co-op. **[inferred]**

**Unlock rule:**

- **The move:** always available. Soma's `vt[0x258]` is `sub_830ACD10`, which is a plain `li r3,1; blr`. There is no soul, item, level or progress check anywhere on the path. **[code]**
- **Each use:** it needs the double jump to have been used during the current time in the air. The double jump is itself innate, since `TryDoubleJump` has no ability check. **[code]**
- **Input:** while airborne after the double jump, hold Down and press Jump.

### 1.3 Behaviour

**On enter** (`sub_830ADF90`) **[code]**:

- **Horizontal speed (vx).** It depends on the D-pad:
  - Left held: −260 px/s. Right held: +260.
  - Neither: 0, a straight-down kick.
  - With the analog stick deflected at least 0.2: within ±0.2π (36°) of straight down gives vx = 0. Otherwise vx = 260 × the stick's horizontal share. The angle constant ctrl+712 is π by default.
- **Vertical speed (vy):** +450 px/s (down).
- **Gravity and acceleration:** set to 0, so the kick flies in a straight line. The diagonal angle is 60° below horizontal, at about 520 px/s.
- **Action id** (ctrl+584): 46 if vx ≠ 0 (diagonal), 45 if vx = 0 (straight). Facing (ctrl+592) follows the sign of vx.
- **Other effects:**
  - It clears the bounce flag (`vt[0x1D4](0)`).
  - It sets a voice id from `vt[0x47C]()`, which returns 3 for Soma, and queues sound 2. That these are a voice line and a sound effect is **[inferred]**.
- **Constants:**

  | Value | Address |
  |---|---|
  | 260 | `0x830921B0` |
  | 450 | `0x830921B4` |
  | −260 | `0x83092E30` |

**Each frame** (`sub_830AE1A8`) **[code]**:

1. If the bounce flag (ctrl+636) is set, it adds 1 to the combo counter ctrl+600, up to 100.
2. It runs the shared attack check `sub_830AB1B0`, so an attack press can switch to the weapon attack states 26–31.
3. **On hit**, when ctrl+636 is set by the hit handler:
   - vx = 0 and vy = −300 (`0x830921C0`);
   - action 28;
   - go to state 11, the jump.

   The jump's enter function sees that the previous state was 22. It keeps the −300 speed, restores normal gravity and **clears the double-jump flag**. So Soma can double jump and kick again. The chain is unlimited, and each hit raises the combo counter.
4. **On landing** (`sub_830AC2A8`), the landing state depends on how long the kick lasted:

   | Kick time | Next state | Action |
   |---|---|---|
   | under 0.1 s | 17 | 35 |
   | under 0.15 s | 18 | 37 |
   | longer, straight kick | 19 | 38 |
   | longer, diagonal kick | 20 | 39, a forward roll for Soma |

There is no time limit: the kick lasts until it hits something or lands. The combo counter resets in `sub_830A42E8` whenever ctrl+308 is 0 or 1. The air states set it to 2 and the kick to 3, so 0 and 1 are the ground modes. **[code; the ground meaning is inferred]**

### 1.4 Damage and hit

- **Which box attacks.** The main module builds the player's boxes every frame in `sub_8244A450`:
  - box 0 of the current frame is the hurtbox (attribute 0x8);
  - box 1 is the attack box. **[code]**
- **Body attacks.** While ctrl+608 ≥ 2, which includes the free value 6 that the kick keeps, box 1 is a body attack:
  - it gets attribute 0x4, and slides (actions 23–27) also get 0x100000;
  - its damage comes from `ctrl->vt[0x3E4](action, STR, &info)`, which is `sub_830A63D0`;
  - STR is effective STR from `sub_82452658` (vt+780 plus vt+708, the same pattern as LCK in [LUCK.md](LUCK.md)). **[code]**

```
info.damage = trunc( (STR * 0.25 + 1) * (1 + bonus / 100) )
bonus (actions 45/46) = ability[3] + ability[4] * combo     // combo = ctrl+600
bonus (slides 23-27)  = ability[3]
```

- **Abilities.** Ability 3 is the **Spiked Boots** (guardset #9, value 50, so +50%). Ability 4 is the **Combo Boots** (#29, value 10, so +10% per bounce in a chain). **[data]**
- **Other fields** of `info`:
  - type 2, the bit for one of 12 elements (Strike is **[inferred]**);
  - 0.1 for kicks against 0.5 for other attacks;
  - a direction vector: x = facing (0 for the straight kick), y = 1 (down) for kicks;
  - a constant 50. **[code]**
- **How much HP the enemy loses** was not traced. As a sample of the box's own value, Soma (STR 5) does trunc(2.25) = 2 without boots and 3 with Spiked Boots.
- **Bounce trigger.** The hit handler `sub_8244B258` sets the bounce flag (`vt[0x1D4](1)`) when all three hold:
  - my attack box has attribute 0x4;
  - the target box has 0x8 or 0x10;
  - I am the local player (player+2352 == 1).

  For remote players, the flag arrives in the `PAMA` network message, handled by `sub_824626F0` (record +32). **[code]**

### 1.5 Soma's frames

`ctrl->vt[0x264]` (`sub_830A12A8`) copies a 268 × 8-byte action→animation table from `0x830922E0` into the player object (player+116). That happens at player creation (`sub_82445D78`). The main module then picks the animation with `sub_8244A250`. **[code]**

| Action | Animation in `data/opd/player/soma/p_soma.opd` | Frames and timing (1/60 s) | Boxes: box 0 hurt, box 1 attack (x, y, w, h from the feet) |
|---|---|---|---|
| 46, diagonal | anim 39 | frame 220, held 12 | (−10,−33,11,18), (−3,−12,22,22) |
| 45, straight down | anim 40 | frames 219/221 alternate 5,5,4,4,3…2 (37 keys, 97 ticks) | (−3,−35,8,16), (−7,−16,16,30) |
| 28, bounce | anim 11, the jump-up | 75, 76, 75, 76, 75, 77 | hurtbox only |
| 38 / 39, landing | anims 13 / 36 (roll) | | |

The sheet's first row shows these frames. Anim 23 (frames 116–120) looks like a kick but is action 24: the slide state switches to it when the floor angle (ctrl+80) passes π/8, so it is the slide down a slope. **[data; the slope meaning is inferred]**

### 1.6 Key addresses

| What | TU2 | Base |
|---|---|---|
| TryJumpKick | `sub_830AB978` | `0x830AB878` |
| TryDoubleJump | `sub_830ABA30` | `0x830AB930` |
| Kick enter / update | `sub_830ADF90` / `sub_830AE1A8` | `0x830ADEC0` / `0x830AE0D8` |
| Jump enter (bounce handling) | `sub_830AD858` | `0x830AD788` |
| Double-jump enter (sets +598) | `sub_830ADC60` | `0x830ADB90` |
| ctrl vt+0x258, can kick | `sub_830ACD10` (`li r3,1`) | `0x830ACC10` |
| ctrl vt+0x264, fill action table | `sub_830A12A8` | `0x830A12A0` |
| ctrl vt+0x3E4, attack info | `sub_830A63D0` | `0x830A6280` |
| Main: action→animation / box builder / hit handler | `sub_8244A250` / `sub_8244A450` / `sub_8244B258` | |

## 2. Charlotte already has the same code

| | Soma | Jonathan | Charlotte |
|---|---|---|---|
| ctrl vtable | `0x83092E50` | `0x83122E18` | `0x831B2EA0` |
| vt+0x258, can kick | `sub_830ACD10` → **1** | `sub_831364C8` → **1** | `sub_831C5560` → **0** (word at `0x831B30F8`) |
| TryJumpKick | `sub_830AB978` | `sub_8313C498` | `sub_831CB1C0` |
| Kick state 22, enter | `sub_830ADF90` | `sub_831388A8` | `sub_831C74F8` (update `sub_831C7708`) |
| vx / vy / bounce | 260 / 450 / −300 | 260 / 450 | 260 / 450 / −300 (`0x831B233C`, `0x831B2340`, `0x831B234C`) |
| Attack info | `sub_830A63D0` | `sub_83136330` | `sub_831C4F80` |
| Action 45 → anim | 40 | 30 (frames 141–142) | 30 |
| Action 46 → anim | 39 | 29 (frames 138–140) | 29 |
| Kick voice, vt+0x47C | 3 | 3 | 0 (none) |

- **The code is the same.**
  - TryJumpKick, TryDoubleJump, the kick's enter and update, and the attack-info function match Soma's after normalising addresses. Only register allocation differs.
  - Charlotte's four air states that try the kick (`sub_831CCD30`, `sub_831CCF70`, `sub_831CD0E0`, `sub_831CC330`) match Soma's. Three are identical; the fall-state helper differs only in register allocation.
  - Each of the three DLLs calls vt+0x258 exactly once, from TryJumpKick.

  **[code]**
- **The switch.** Charlotte's vt+0x258 points to her compiler-shared `return 0` function. That function is used by **43** vtable slots in her DLL, so it must not be edited. She also has a shared `return 1`, `sub_831C5118` (30 slots, including her vt+0x248). **[code]**
- **Her action table** (`0x831B2390`, copied by `sub_831C1290`) is a copy of Jonathan's for these entries. Action 45 → anim 30 is at `0x831B24F8`, and action 46 → anim 29 at `0x831B2500`.
  - In her sprite, anim 29 is her air book attack (frames 35–40, 166–172). Anim 30 is a landing.
  - Neither has an attack box, and both are also used by her actions 73 and 77.

  **[data]**
- **If only the switch were turned on,** she would dive at the right angle and speed, but show a book-attack or landing pose. She would deal no damage and never bounce. **[code + data; inferred result]**
- **The bounce and landing already work for her:**
  - action 28 → her anim 11, the jump-up;
  - actions 38 and 39 → her anims 13 and 26, crouch landings.

  **[data]**

## 3. Charlotte's best frames

All 238 frames of `data/opd/player/tpf/p_tpf.opd` were reviewed, and the candidates were rendered at 3–4×. The sheet is [charlotte_dive_kick_frames.png](charlotte_dive_kick_frames.png) (made from the game's sprites, so it is kept out of the public repository; render it with `hodlib.sprites` from your own copy).

![Soma's kick frames and the chosen Charlotte frames](charlotte_dive_kick_frames.png)

HoD's kick pose has one leg thrust out and the body leaning back: Soma 219–221, Jonathan 138–142. The chosen frames:

- **Diagonal kick (action 46): frames 140 ↔ 141, alternating.**
  - The body leans back with the hair streaming behind, and both legs reach forward and down (+x). That matches the diagonal's direction in the default right-facing frame.
  - The two frames differ only in hair and arm, which gives the flutter Soma's straight kick uses.
- **Straight-down kick (action 45): frame 139, held.**
  - One leg is thrust almost straight down, with the other knee tucked. That is the same idea as Soma's 219/221 and Jonathan's 141/142.
- **Rejected:**
  - The slide frames 70–72 are her only frames with an attack box, but she lies horizontally on them.
  - The fall frames 33, 34, 89 and 90 read as falling, not kicking. Frame 89 is the fallback for the straight kick.
  - The leap frames 63/64, 113–115, 157–159 and 185/186 point their legs backward.
  - Frame 28 is a downed pose.

What is missing:

- **Attack boxes.** Frames 139–141 have no boxes. They need box 0 (hurt) and box 1 (legs, attack), in that order. Starting values, shown dashed on the sheet:
  - 140/141: (−12,−38,16,18), (−5,−16,18,22);
  - 139: (−10,−42,16,20), (−7,−18,14,26).
- **The boxes must go on copies.** Frames 139–141 belong to her blown-back animation (anim 25, action 70), and 89/90 to her fall. Any frame with a box 1 becomes an attack whenever ctrl+608 ≥ 2, which is true in most free states. So the boxes must go on new frame records that reuse the same pixels, not on the originals. **[code]**
- **The pose is only close.**
  - These are her blown-back frames, so her arms flail and the expression may read as hurt.
  - Frame 139's leg is about 10–15° off vertical.
  - Opd parts can only be mirrored, not rotated. There are no wind-up frames, but Soma's kick has none either.
- **No boots bonus.** The Spiked Boots and Combo Boots have the character mask 0x63F. That excludes Charlotte: her id is 7, bit 0x40, from vt+0x240 `sub_831C1218`. So her kick does trunc(STR × 0.25 + 1) unless guardset.dat changes. **[data]**
- **No voice.** Her vt+0x47C returns 0, so the kick has no voice line.

## 4. What it would take

### 4.1 Code (upstream only; never our runtime)

1. Point Charlotte's ctrl vtable slot vt+0x258 (word `0x831B30F8`) at her existing `return 1` (`0x831C5118`), so it no longer points at the shared `return 0` (`0x831C5560`). No new code is needed.
2. Set her table entries `0x831B24F8` (action 45) and `0x831B2500` (action 46) to the new animation indices: 53 and 54 if appended as below.
   - This must happen before a Charlotte player object is created, because the table is copied at that point.
   - Instead of writing the words, the upstream build could override `sub_831C1290` to copy the table and then fix the two entries.
3. Optional: point vt+0x47C (word `0x831B331C`) at a function that returns one of Charlotte's voice ids. The id is not identified yet.
4. Optional: add Charlotte to the boots' masks in guardset.dat.

Nothing else is needed: the input, physics, damage, bounce, landing and network sync are already in her DLL and the main module.

### 4.2 Data

- **No new art.** Append to `p_tpf.opd`:
  - three frame records, 238–240, copying frames 139, 140 and 141 with the two boxes added;
  - anim 53: [(238, 12)], straight;
  - anim 54: [(239, 4), (240, 4)], diagonal.
- **Our tools cannot write opd files.** `hodlib/sprites.py` only reads them.
  - An appender would add records to sections 3 (frames) and 4 (animations), then update their counts, section sizes, later offsets and the total size at 0x20.
  - It should copy the unknown and tool bytes from the source records.
  - Then re-read the file with `Opd` and check renders.
  - Section 0's role is unknown.
- **Code-only prototype.** For a test without data, point actions 45 and 46 at her slide animation, anim 16. Frames 70–72 carry an attack box, so damage and bounce work. But she dives in a lying pose and shows the stand-up frames after 23 ticks.

### 4.3 What our Mod Loader can and cannot ship

| Part | Shippable by the Mod Loader? | Why |
|---|---|---|
| vt+0x258 word, table entries, voice hook | No | Inside `dllCharlotte.dll` (an encrypted XEX plus its TU2 `.dllp` patch). Game code, so it becomes an upstream requirement. |
| Extended `p_tpf.opd` | No | Base player data in `data/opd/player/tpf/`. Packages carry stage content only: stage definitions, arcs, text, music. Installing loose files would change the game. |
| guardset.dat masks | No | Player data, not stage content. |

The data has to ship with the upstream feature. Our tools could produce the opd once an appender exists.

**Superseded (2026-11-08).** The Mod Loader now ships the kick as `tools/modloader/mods/charlotte-jump-kick.hodmod`:
guarded writes into `dllCharlotte.dll`'s data while the game runs, and the extended `p_tpf.opd` made on the player's
machine from their own copy (the mod carries only the recipe, `hodlib/opd.py`; no game file is shipped). See
[DLC_99_AND_HODPATCH.md](DLC_99_AND_HODPATCH.md) section 8 and section 6 below.

### 4.4 Online co-op

- **No protocol change.** State 22, actions 45/46 and the bounce flag are already synced for Soma and Jonathan through `PAMA` (`sub_824626F0`). **[code]**
- **Mismatched consoles.** A console without the feature would draw Charlotte's actions 45/46 with the stock animations 30/29, which have no attack box. Whether enemy damage could then disagree between consoles was not traced.
- **So:** enable the feature only when every player in the session has it, using a version or feature bit in the lobby. Everyone also needs the same `p_tpf.opd`, because frame and animation indices must match.

### 4.5 Effort

| Work | Estimate |
|---|---|
| Upstream code: steps 1–2, option, co-op gate | 1–2 days, including tests |
| Opd appender in `hodlib`, with round-trip tests | about 1 day |
| Build and check the new frames, animations and boxes | about 0.5 day |
| In-game checks: rapid captures and memory reads of ctrl+572 (state), +584 (action), +636, +600, body+336/+340; two-player test | 0.5–1 day |
| **Total** | **3–5 days**, not the 1–2 weeks CHARLOTTE_KICK.md estimated for a new move |

## 5. Requirement text for an upstream copy

> **Feature request: optional jump kick for Charlotte (re-enable the shared kick state)**
>
> HoD's player DLLs share the jump kick. It is state 22, entered by TryJumpKick when the player is airborne after the double jump and holds Down while pressing Jump. Each character's ctrl method vt+0x258 gates it. Soma and Jonathan return 1. Charlotte's `dllCharlotte` (image base 0x831B0000; ctrl vtable 0x831B2EA0) has identical kick code: TryJumpKick `sub_831CB1C0`, state 22 enter/update `sub_831C74F8`/`sub_831C7708`, attack info `sub_831C4F80`, and the same 260/450/−300 px/s physics. But her vt+0x258 slot (word 0x831B30F8) points at the shared `return 0` `sub_831C5560`.
>
> Please add an option `charlotte_jump_kick`, off by default. When it is on, after `dllCharlotte` loads and before any player object is created:
> 1. Replace the word at 0x831B30F8 with 0x831C5118, her existing `li r3,1; blr`, after checking that it currently holds 0x831C5560. Do not modify `sub_831C5560` itself: 43 vtable slots use it.
> 2. Write the animation indices from the kick data (default 53 and 54) to 0x831B24F8 (action 45, straight) and 0x831B2500 (action 46, diagonal). Check first that they hold 30 and 29. Alternatively, override the table copy `sub_831C1290` (ctrl vt+0x264) and fix those two entries after copying.
> 3. Load the supplied `data/opd/player/tpf/p_tpf.opd`, which appends frames 238–240 (copies of 139–141 with box 0 = hurt and box 1 = leg attack box) and anims 53 and 54. Enable the feature only if the loaded file has at least 55 animations; otherwise leave stock behaviour.
> 4. Optional: point vt+0x47C (word 0x831B331C) at a function that returns a Charlotte voice id.
>
> Unlock rule, unchanged from Soma: always available, once per double jump. The bounce on hit restores the double jump.
>
> Online: no new messages are needed, since state 22, actions 45/46 and the bounce flag are already synced. Enable the feature only when every player in the session has it, signalled by a feature bit in the lobby. Otherwise run stock behaviour.
>
> Acceptance:
> - With the option on, Charlotte enters state 22 after a double jump with Down+Jump.
> - Rapid memory reads show ctrl+572 = 22 and action 45 or 46, with body velocity (±260 or 0, 450).
> - An enemy hit gives vy = −300, state 11 and a restored double jump.
> - Rapid frame captures show frames 238–240.
> - With the option off, or with the stock opd, she behaves exactly as today.

## 6. Costumes and DLC (checked 2026-11-08)

![The kick frames in Charlotte's 8 costumes](charlotte_kick_costumes.png)

(That picture and the sheet above are made from the game's sprites and are not in the public repository.)

- **Her 8 costumes are palette swaps.** Her palette bank `C_TPF.COL` (256 palettes of 16 colors) holds them as
  palettes 0–7: blue (the default), black, red, yellow, green, light blue, pink and white.
  - Palette 10 is gray, and palettes 12–15 and every block from 16 on are green or red-to-blue tints (status effects,
    presumably). Palettes 8, 9 and 11 are empty.
  - Every part of every frame in `p_tpf.opd` names palette 0: the game picks the costume's palette when it draws her.
- **The kick works in all 8.** Frames 238–240 are copies of 139–141 with the same parts, so they take whatever costume
  she wears. The sheet above draws them in all eight. This was checked by rendering; only the default costume was
  played in the game.
- **`p_tpfb.opd`** (with `c_tpfb.col` and `f_tpfb.csr`) is her effects sprite: 21 frames named "effect" and "moji",
  no animations. The kick does not use it.
- **No official DLC touches her.** None of the 13 official packages carries a file of hers. The six character packs
  bring only their own characters' folders (fuma, julius, maria, ric, simon, yoko).
- **What the mod does when other content changes her look:**
  - **New colors** (a changed `C_TPF.COL`, or palettes in its free slots): nothing to do. The kick frames take her
    palette like every other frame.
  - **A changed `p_tpf.opd`** (new art): the mod builds only from the game's own file (its `expect_sha256`), so the
    loader shows it as incompatible and writes nothing. The "Her slide frames" option still works, because it changes
    no file. Supporting such a costume takes a new version of the mod with a recipe for that file; a mod can carry up
    to 8 file recipes, each with its own hashes.
  - **A package that brings its own `data/opd/player/tpf/p_tpf.opd`:** the loader refuses the mod and names the package
    (`hodmod.shadowing_packages`). The game might read that copy, and the kick would then point at animations it does
    not have.
- **Not traced:**
  - how the game picks her costume (which byte, set where);
  - whether the game reads a package's copy of a base-game file at all (the opd path is built from
    `data/opd/player/%s.opd`, see DLC_99_AND_HODPATCH.md section 8.3).

## Appendix: method and limits

- **REA.**
  - REA's native tools cannot analyse this PowerPC code on this Windows host. `open_binary` accepted a GameCube-DOL wrapper of the decrypted image, relocated to 0x80090000 with std/ld rewritten. But every analysis tool reported `provider_missing` ("GameCube DOL analysis is not part of Windows Ghidra P0; it is verified on POSIX hosts only").
  - `raw-binary` has no PowerPC option, and the rizin and objdump lanes are not installed. This matches [WATER_ARMC02_LEDGES.md](WATER_ARMC02_LEDGES.md).
- **Code.** The decompilation above is by hand, from these sources:
  - TU2 instructions: the per-instruction comments in `external/Harmony-of-Despair/generated/dll{soma,charlotte,jonathan}` and `generated/default`.
  - Base images: decrypted into the scratchpad with the project's existing `work/re/notes_enemy_flags/xexdump/xexdump.exe` and read with capstone.
  - Address mapping: base and TU2 addresses were paired by aligning the two instruction streams (96% of instructions matched).
  - Function comparisons: done after normalising addresses.
- **Data.** Floats and tables were read from the base images. The TU2 code refers to the same data addresses, but the `.dllp` delta was not applied, so TU2 data values are assumed unchanged. Sprites were read with `hodlib.sprites`, and item data with `hodlib.items`/`txrc`.
- **Not traced:**
  - who sets ctrl+724;
  - final enemy HP loss from `info.damage`;
  - damage authority in co-op;
  - whether animations loop or hold after their last key;
  - Charlotte's voice ids.
- **Scratch.** Scripts are in `(research scratch folder, not in the repository)\kick2`:
  - `align.py` and `t2b.py`: base↔TU2 mapping;
  - `fn.py`, `acts.py` and `reqs.py`: functions, action ids and state requests;
  - `ovt.py` and `ovt2.py`: vtables;
  - `mkdol.py`: the REA wrapper;
  - `frames3.py` and `sheet_final.py`: renders and the sheet.
