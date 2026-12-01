# Known bugs for the 0.5.0-SUPERALPHA release notes (CVHDmods part; plan session, 2026-11-25)

From the shared KNOWN_BUGS.md (HoD proxy session) and the plan session's reviews. Player-facing text:

```markdown
### Known bugs
- **Nathan's Tackle** (down, down-forward, forward + attack) stops dashing after it was once refused for lack of MP:
  from then on it still takes the MP but doesn't dash. Probably in Dana's original too.
- Nathan's attacks near slopes and walls: an arc (Diana with Mandragora or Cockatrice, the Pluto bone and axe) cast
  facing up a slope ends at once; Diana with Golem's ground wave cast into a step up to 3 blocks high climbs onto it;
  Saturn's familiar shots aimed steeply up with Nathan's back near a wall are lost; a Diana fireball can appear past a
  1-2 block wall Nathan touches; level shots go into floor slopes (as in Dana's original).
- Mod Loader: closing HoD Tools while Start waits for a build, or a build taking over 90 minutes, drops the wait (press
  Start again). A change made in the level editor doesn't call off a waiting Start, and there is no Cancel button for
  it (any change in the Mod Loader calls it off).
```

Not seen in game yet (not bugs, but not confirmed; the user's hand test of 2026-11-25 covers some):
- Nathan: cards from enemies and Hard boss chests (user: not needed), the Black Dog aura, the new DSS sounds by ear.
- CotM enemies: the Poison Worm's small worms, Cerberus's laser, casting souls 116-118 and the Lightning Orb, the
  Compendium entries.
- Saves with a mod turned off (user: doesn't matter).
- The summon and Skeleton Bomber art fixes (68eb579, 731e6aa) are made but not seen in game: the next launch.
