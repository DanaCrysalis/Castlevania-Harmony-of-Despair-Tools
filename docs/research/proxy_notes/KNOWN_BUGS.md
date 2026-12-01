# Known bugs (for the release)

Started 2026-11-25 by the HoD proxy session, at the user's request: "Just keep track of the bug for now, we need to release. Known Bugs."

## Nathan (CVHDmods port; module tools/nathanmodule, proxy feature nathan-dss)

- **The Tackle stops dashing after one refusal for lack of MP.** Reported by the user in a hand test, 2026-11-25.
  - **To reproduce:** with too little MP, do the Martial Art (down, down-forward, forward + attack). The Tackle is refused. From then on, even with enough MP, the same input takes the MP but doesn't dash.
  - **Code:** nathan_tackle_guest.h BeginTackle / UpdateTackle / EndTackle, with the state-37 hooks in nathan_module.cpp (sub_836D16C8 / 17A8 / 18B8). The logic is the same as Dana's original (the port only adds the kTacklePaid record), so it is probably in his version too.
  - **Cause:** not found yet. A refusal writes the Tackle word as 2 and returns without setting the motion (+0x248), the move flags or the state timer (+0x238). The next update ends the state through the game's own exit.
  - **Next step:** work/release_tests/tacklewatch.py logs the state, the Tackle word, the timer and MP while someone reproduces it in game. It wasn't run while Nathan was in a stage.
- **Small gameplay limits** accepted in the 2026-11-24 reviews of the terrain fix:
  - Arcs (Diana + Mandragora/Cockatrice lobs, the Pluto bone and axe) cast facing up a slope die at spawn.
  - A Diana + Golem ground wave cast into a step up to 3 cells high pops onto it.
  - Saturn + attribute familiar shots aimed 30° or more upward, with Nathan's back near a wall, are lost.
  - A Diana fireball can appear past a wall 1-2 cells thick when Nathan touches it.
  - Level shots pass into floor slopes, as in Dana's original.

## Fixed during the release tests (for reference)

- A Nathan-only game crashed in the collision code: dfe1695 + 2df60b4.
- Apollo + Salamander's bomb fell through the floor: 9cb2e3c and its review fixes.
- The Skeleton Bomber was drawn 8 px into the floor: 731e6aa, plan session.
- Uranus summons were drawn cut off: 68eb579, plan session.

## Mod Loader: Start waiting for a build (plan session, d0b2349; accepted minors from its reviews)
- (Fixed 2026-11-29) Closing HoD Tools while Start waited for a build dropped it silently: now loader_data/start_wait.json
  is left while it waits, and the next open says the Start was dropped (not resumed): modloader.py wait_left_over.
- A change made in the Level Editor (its own window) does not call off a Start waiting in the Mod Loader.
- A first CotM enemies build that takes over 90 minutes ends the wait with a note: press Start again.
- There is no Cancel button for a waiting Start: any change in the Mod Loader calls it off.

## HoD proxy (0.5.0 release build; watch item, not a seen bug)
- **The collision lock can deadlock with Shield Rod** (release review round 3, 2026-11-25; analysed 2026-11-30,
  static, not seen in game). Full analysis and the fix brief: `COLLISION_LOCK_ANALYSIS.md`.
  - Since 0.5.0 the lock is on for every start that registers a mod's module (collision-guard), including CotM-only and Steam-started Nathan games.
  - **Concrete cycle (shield-rod on):**
    - Thread A: Shield Rod's `frame` holds its `g_lock` while it submits colliders, and so waits for the collision lock.
    - Thread B: holds the collision lock in 823C5098 and runs a hit callback. The callback reaches 82246DF0 enemy HP (`recover`), 8244BF10 incoming damage or 82451AA8 DEF, and each blocks on `g_lock`.
    - Single player is enough (the Alucard Shield leech hitting an enemy updated on another worker). The result is a hang, not a crash.
  - Fix brief sent to the proxy session: bounded waits on `g_lock` in those hooks, and a 20 ms bounded wait on the collision lock as the safety net.
  - **Not excluded:** the chandelier (82388720 holds its gimmick lock +0xB0 while querying) and about 400 unresolved virtual calls and module callbacks under the lock.
  - Behaviour, Nathan, glyphs and Familiars take only leaf, try or bounded locks under the collision lock.
  - **To watch:** a game hang in a Shield Rod game; after the fix, the log lines "state lock busy" / "collision lock was held 20 ms".
- (Fixed 2026-11-29) CotM enemies: the Skeleton Bomber module kept Dana's kFeet = 8, so its bomb left from (and throw ranges counted from) 8 px lower than intended (the game keeps it on the floor). kFeet dropped in sbomb_module.cpp; not seen in game yet.
