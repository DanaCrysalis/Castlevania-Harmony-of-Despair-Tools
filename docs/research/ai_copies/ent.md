# The Treant (`ent`), its own AI (2026-11-29)

Read in TU2's image (`tools/ppc.py`). Used by `tools/hodlib/ai_originals/basegame_ent.json`. Its think 0x8230AA28
(state +0x133DC, step +0x13404, states 0-9) was decoded before (the file's sources). It stays **rough**: no sprite of
its own; its 3D model's motions move it (root motion) and carry its attacks' hit boxes, which the AI language can't
play. Its code never turns it (ENEMY_AI.md 4.5).

## Sounds

Footsteps 0x7E and its attack sounds 0x12D / 0x82 (the earlier notes), all at model-motion times; 0xAB (171) through
`sub_82250AD8` in its think at 0x8230C174 (its hit / death branch [inferred]). Left out of the script for the same
reason.

## Proxy needs

None.

## New shots

None.
