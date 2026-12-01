# HoD proxy session: final reviews (2026-11-24)

These reviews cover the proxy session's commits since reviews paused: 8266727, a6a27f2, 2dbef11, f1eda4a, 97aac84 and 9af5ad6, plus the docs commits b17e17d and 7adba3e. Each round used two reviewers, one at high effort and one at max. The reviews ended after two clean rounds in a row (rounds 4 and 5, no majors).

| Round | Majors | Fix commit |
| --- | --- | --- |
| 1 | Pluto + Serpent missed throws whose MP is spent after the native update | db41842 |
| 2 | playerhost.py PROXY_MARK (in the plan session's files; fixed in its own batch) | f2a4c83 (minors only) |
| 3 | Pluto + Manticore halved the Tackle's MP cost; Pluto + Serpent fired extras for it | 0dd4d13 |
| 4 | none | 022ee03 (a BeginTackle test, Alive check) |
| 5 | none | 92567f3 (test script usage) |

Also in this period: 21c4f5f, the §13 note on how to point the Mod Loader at a dev proxy.

## Accepted minors, left as they are

- **MP drops counted as throws.** Any MP drop between 0.5 and 1000 MP in either window counts as a throw (minus the Tackle's recorded payment). That includes enemy MP drains and MP-max clamps. Only one throw is detected per update.
- **Marked buttons.** The mark keeps the raw held buttons. Whether the game picks the sub-weapon slot inside the native update (while it sees the directions masked) or after it needs an in-game check.
- **Hard-coded character number.** The module uses character 12 and 11 itself, while the proxy reads the character from `nathan-dss.txt`. This is Dana's code.
- **Boot scan.** `exe_registers` scans the exe's data sections up to 8 times at boot. Dev builds only; the cost is negligible.

## Checked in game (2026-11-24, 05:33-05:36 KST, game_nathanmod, chapter 1; scripts in work/nathan_mod_test: checks.py, newents.py, enemyshots.py)

- **HolyBarrier is right.** Enemy shots (vt 821EA5F0, here the bones thrown by the three enemies at y 1950) are type-16 entities, and their position is at +0x2C/+0x30. Each started at its enemy and arced to Nathan, while +0x58/+0x5C stayed 0. Nathan's own axe is type 8, with its position also at +0x2C/+0x30 (+0x44 is a velocity). So the barrier's filter (flag 16, not 2/4) and its offset are both correct; +0x58 is only the enemies' own layout. Ambient effect particles are type 16 too, so the barrier also cancels those near Nathan, which is harmless (Dana's).
- **The marked buttons are right.** With slot 8 a knife and slot 9 (up) an axe, the MP costs were: B 2.4 MP (knife), Up+B 8.4 (axe), Y+Up+B 8.2 (axe). With Y held, while the module masks the directions from the native update, the game still threw from the up slot. So the raw held buttons the mark records match the slot the game used.
- **Status screen.** Settled from Dana's source comment (the status screen builds its own summary), so E12 plus X2/X3 apply the DSS factors once. Not yet seen on screen.

## Netplay minors (round 5 max, all MINOR; most are Dana's design)

All of these are in what a copy of another machine's Nathan shows or does. For the owner nothing changes.

1. A copy plays the Direct-cast sound twice.
2. The On event sends the pair level truncated to a whole number: 4.5 arrives as 4. A copy's damage numbers and its Uranus + Unicorn ally-heal record use the lower level.
3. Mars + wind charge and the skeleton frame never show on copies: a copy has no input.
4. A swing in the same update as RB arrives before On, so the copy misses that first paid swing.
5. A Tackle the owner was refused might show as the start of a dash on copies: a copy's `SpendMp` always succeeds. Needs an in-game check.
6. A copy picks the Item Crash family from its own B slot. The Cast event's c field could carry it.
7. Possible repeated Unicorn ally heal: a copy whose summon ended early sees the owner re-send Uranus On and starts a new summon.
8. Back-to-back casts can be dropped on a copy with one frame of network jitter.
9. Periodic shots (Diana + Thunderbird, Saturn) always succeed on a copy, even when the owner is out of MP.
10. `ResetNet` at a copy's init can drop the owner's first event, and a lost Uranus On is never re-sent.
11. Releasing Y with attack held reads as a new press on a copy (a Saturn + Salamander bat shot).
12. The net tags are hard-coded in the module ("NA", "TH") while the proxy reads `net_tag_a`/`net_tag_b` from settings, so any value other than the default breaks online DSS. `NetEnqueue` and `SummonContact` in the module are never called (the proxy does both).
