"""From-scratch enemies (docs/research/FROM_SCRATCH_ENEMY_DESIGN.md, Phase 1).

Everything an enemy needs, written by our own tools with no file or code copied from the game or its DLC:

  opdfile    the sprite definition (.opd): frames, pivots, hitboxes, parts, animations with per-key draw offsets
  csrcol     sprite pages (.csr, 128x128 at 4 bpp) and palette banks (.col, 256 rows of 16 colours)
  artpack    user PNG frames -> parts on 128x128 pages, colour-reduced to 15-colour rows
  stems      the p_/f_/c_ file stems must be unique game-wide (the game finds sprite data by stem)
  ppcasm     a small PowerPC assembler for the Xbox 360 ABI (labels, branches, functions with .pdata info)
  guestlib   our enemy library in guest code: the 309-slot vtable, accessors generated from enemy_contract.json,
             the hand-written routines (factory, constructor, destructor, AddPart, ShouldSync, ...) and the hooks
  xexwrite   a PE + XEX2 writer (export 1, .pdata for every function); xexcheck checks one against the loaders' rules
  ppcsim     a PowerPC interpreter for the instructions we emit, and harness.py drives a module like the exe does
  records    EnemyParam record defaults, names and bestiary text, the portrait
  ownkind    the "own" custom-enemy kind: building one, staging it in a package, finalizing it on install
  m1         milestone M1: a static dummy made end to end
  walker     M2: movement as guest code: the collision box and gravity the DLC way, walking through the library's
             velocity / flip / animation setters, wall and ledge probes through the exe's own map services, a patrol
  m2world    M2: the module driven like the exe in rooms run with the game's own collision rules (aiscenarios)
  m2         milestone M2: a walking enemy ("Fungo") made end to end, and its test level
  aicomp     M3: the Enemy Maker's AI (enemyai's bytecode) compiled to PowerPC, no interpreter; the own-enemy AI check
  ailib      M3: the AI's engine side as guest code: sensors, actions, RandInt, fmod, the jump, the movement each frame
  aidiff     M3: the compiled AI against the reference VM (enemyai.Vm), frame by frame; a script generator
  m3world    M3: m2world with a player (the exe's target push)
  m3         milestone M3: an AI-run enemy ("Snort") made end to end, and its test level
"""
