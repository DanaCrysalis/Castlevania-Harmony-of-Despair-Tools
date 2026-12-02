# Yoko's dive kick: the jump kick every character has, switched on (2026-12-03)

Built-in Mod Loader mod `tools/modloader/mods/yoko-dive-kick.hodmod` (`make_hodmods.py` `yoko_dive_kick`), made the way
`charlotte-jump-kick` is ([CHARLOTTE_DIVE_KICK.md](CHARLOTTE_DIVE_KICK.md)). Asked by the user after the `can_kick`
modifier (behaviour spec "Equipment moves 2"). Built and checked offline; **not tried in the game yet.**

## Facts (Yoko's module, official package 14, image base 0x833F0000)

- Her `dllYoko.dll` is the file the recompiled code was made from (every ctrl vtable word is a recompiled function), so
  the words below were read from the player's own file. (The base-game modules in `data/player_dll`, Charlotte's and
  Soma's, differ from the recompiled code: their vtable words are not its functions. The Charlotte mod's words come
  from the running game.)
- TryJumpKick `8340D008` (four air states call it), the same as every character's: ctrl vtable entry 150 (vt+0x258,
  image rva `0x2F08`) answers whether she may kick. Stock: her shared `li r3,0; blr` `8340CC28`. Her `li r3,1; blr`:
  `8340B0F8`.
- Her actions 45 (straight-down kick) and 46 (diagonal), motion table rva `0x21B0` + 8 x id: rva `0x2318` holds 22 (her
  standing animation), `0x2320` holds 21 (a crouching attack). Neither has a kick hitbox.
- Her sprite `dlc:14/data/opd/player/yoko/p_yoko.opd`: 160 frames, 40 animations. No straight-down leg pose. Frames
  100-102 (animation 25, a spell cast) are a lunge with one leg thrust down and forward and the body back, drawn from
  x -6..21, y -41..-4 about the pivot, the foot near (18, -5).

## The mod

- Three writes when `dllYoko.dll` loads (Wrexxial): vt+0x258 `8340CC28` -> `8340B0F8`; action 45 -> the recipe's first
  new animation, 46 -> its second.
- The sprite through an `opd-append` recipe on her own copy (served by the HoD proxy's redirects; nothing is carried):
  frames 160-162 copy 100-102 with box 0 the body `[-8, -42, 18, 22]` (hurt) and box 1 the leg `[-2, -16, 24, 20]`
  (attack, reaching a little below her, as Charlotte's does). Animation 40 holds 160 (straight kick, 12 ticks);
  animation 41 alternates 161/162 timed like Soma's dive (his animation 40). Both copy her fall animation 8's settings.
- Format change for it (`hodlib/hodmod.py`): an `opd-append` overlay may target an official DLC's sprite
  (`dlc:NN/data/opd/...`); a carried file on a `dlc:` target is still refused.
- With the `can_kick` modifier: the switched word holds a stock `li r3,1; blr`, so her native answer is 1, and
  `can_kick scale = 0` still stops her per player.
- Tests: `tools/hodlib/test_yoko_kick_mod.py` (the format rules; the built mod on the dev game: compatible, the sprite's
  sha256, frames, boxes, animations, the three stock words, the switch's target).

## Owed (game, the user's OK)

YK1 the Mod Loader turns it on and the game boots with Yoko; YK2 after a double jump, Down + Jump: the diagonal dive
(and straight down with no direction) shows the lunge; YK3 it hits an enemy and bounces, giving the double jump back;
YK4 the landing after a kick; YK5 the hurt box (she is hit during the dive as expected); YK6 a remote player sees the
same frames.
