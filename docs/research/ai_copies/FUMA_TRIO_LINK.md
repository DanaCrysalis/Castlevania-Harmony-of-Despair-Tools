# The Fuma trio's partner link in clones (2026-12-03)

Oxocutioner (`DLL_FuKyokotsu`), Chimyriad (`DLL_FuRyukibi`) and Decapiclops (`DLL_FuDokugan`). Read in each module's
recompiled code (`external/Harmony-of-Despair/generated/dll_fu*/`). [seen] unless marked.

## Why stock ones and variants stand still outside the Fuma stage

- Each one's setup (state +17600 = 0) runs sub-states at +17604. Sub-states 0 and 1 measure the room. Sub-states 2
  to 6 link the two partner bosses:
  - **2**: `findNamedAt(name A, fixed point A, +17404, &h)` through +17524. If found: `s293(h)` (vt+1172, the link
    request +17532), then sub-state 3. If not found: it returns and asks again the next frame, without end.
  - **3**: `s294()` (vt+1176, the linked object +17536, which the exe fills before the next think). Not 0: slot A =
    it, sub-state 4. 0: retry, and after 10 tries slot A = 0, sub-state 4.
  - **4** and **5**: the same for partner B and slot B. Kyokotsu also sets +17709 = 1 when it gets B. **6**: state 1.
- The points are the Fuma stage's own. Game test 2026-12-03 (`ai_limit_check_2026-12-03.md` in the group notes):
  outside it all three stay in state 0, sub-state 2, forever.

| Kind (HODAI_FUMA) | Image | Partner A (sub-state 2) | Partner B (4) | Slots A / B | Retry count |
|---|---|---|---|---|---|
| 0 Oxocutioner | 0x89200000 | DLL_FuDokugan (string 0x89202080) | DLL_FuRyukibi (0x89202090) | +17720 / +17724 | +17752 |
| 1 Chimyriad | 0x89280000 | DLL_FuKyokotsu (0x89281EBC) | DLL_FuDokugan (0x89281ECC) | +17772 / +17776 | +17804 |
| 2 Decapiclops | 0x89180000 | DLL_FuKyokotsu (0x89181E44) | DLL_FuRyukibi (0x89181E54) | +17800 / +17804 | +17832 |

Setup functions: Kyokotsu 0x89211F78, Ryukibi 0x89291CF8, Dokugan 0x89191D20.

## What the clone engine does (hodai_engine.cpp `fuma_link`, built in as HODAI_FUMA)

- It runs only in clones of these three, and only when their own think runs: "Its base's own AI" and "plus mine".
  With "only my AI" the setup never runs.
- After its own think, while it is still in state 0 and sub-state 2 or 4, the engine looks for that partner itself,
  4 times a second. It looks through the exe's handle table for live stand-ins whose DLL object is of the wanted kind:
  - The kind is read from the object's image. The object's name pointer (+56), rounded down to 64 KB, is the stock
    image or a clone slot (0x86000000 + n x 0x100000). That image must hold the kind's two partner names at the
    offsets above.
  - So stock ones, variants and clones under any name all count. A clone's image is the stock image moved, and only
    its own name is renamed.
  - Dying objects and itself are skipped. It prefers one in its own room (+545), then the nearest.
- **Found:** it does what its own code does on a find: `s293(h)` (the library setter, checked like the other slots),
  then the next sub-state. Its own code takes the linked object in the next think.
- **None after 3 s:** it does what its own code does after its 10 failed tries: slot = 0, then the sub-state after.
  The enemy then fights without that partner.
- Everything else is the enemy's own code: souls, pillars, heads and absorb, the sweep, the flip, the measured
  heights and spots, and its shots.

## Fixed Clones and the boss form (2026-12-03)

- **The list:** the Level Editor's Custom enemies dialog has a **Fixed Clone** list with each of the three in two
  forms. "Make and add" makes the clone in the enemy library once, builds its module on this PC, and adds it to the
  level, as the Mini-boss list does.
  - **Boss form:** `clone.boss` true. The module's boss getter answers 1, and HODAI_MADE_BOSS sends the boss events.
  - **Mini-boss form:** `clone.boss` false. A normal enemy, with no boss slot.
  - Bestiary text: "Use this one outside the Fuma stage: ...".
- **The trio's boss rule:**
  - The tools treat the stock trio as normal enemies (not in customenemies.BOSSES). As bosses, only the first boss the stage creates holds the
    boss slot, and that one's defeat bytes (+63, +65) clear the stage.
  - Several bosses go through the Level Editor's per-placement flags "Target tag" and "Must be beaten" (`boss_tag`,
    `boss_need`) and the proxy's boss rules (`docs/research/MULTI_BOSS.md`, Enhanced Level Editor Features): the stage
    clear waits until every "Must be beaten" placement is beaten, in any order, whoever holds the boss slot.
  - A boss-form Fixed Clone gets both flags each time it is placed, so with several of the trio as bosses the stage
    clears when the last of them is beaten. Each one still sends its own defeat bytes when it dies. The mini-boss form
    gets neither flag.
  - (The clone engine's own hold, `fuma_hold` in 9969f85, was dropped for this: it needed a dead slot holder to keep
    getting thinks, which was never checked.)
- **Warnings:**
  - The level check's warning for stock ones and variants names the Fixed Clone to use.
  - The Enemy Maker shows a warning on a variant of one of the three, and an info note on a clone.

## Not checked yet (owed in game)

- That the exe resolves a link to a clone's object as it does for the stock ones. The link goes through the handle,
  as for stock ones.
- Heads and absorb with clone partners, and fighting alone.
- The boss form with the boss rules (the last "Must be beaten" trio clone clears the stage, FT5), and the mini-boss
  form taking no boss slot.
