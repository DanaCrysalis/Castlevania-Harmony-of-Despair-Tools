# CotM DSS effect sounds Dana's port does not play (found 2026-11-24)

Method: every Thumb BL to CotM's sound function 0x08005E80 (the Apollo blast's own call at 080781A4 passes
161<<1 = 322), the r0 each passes, laid against the DSS state-function table at ROM 0x0866F1C0 and the `ldr` loads of
effect animations (cotm_nathan.Library effects N). Apollo's pairs are effects 50+a (as CastOtherApollo's 50+a).
Scripts: scratchpad snd_ids.py / snd_near.py; WAVs: work/cotm_sounds/export_dss.py -> work/cotm_sounds/dss/.

| sound | where (state fn) | effect next to it | reading |
|---|---|---|---|
| 322 | 08078110 | e50 + ApolloBlast script literal | Apollo+Salamander bomb blast (ported) |
| 324 | 08078534 | e51 | Apollo+Serpent |
| 324 x3 | 0807B5F4/B784/B918 | e59 | Apollo+Black Dog |
| 329 | 0807936C | e55 | Apollo+Manticore |
| 331 | 08079DF0 | e56 | Apollo+Griffin |
| 332 x2 | 0807A24C/A364 | e57 | Apollo+Thunderbird |
| 326 | 0807A708 | after e57, before e59 | Apollo+Unicorn (probably) |
| 207, 208, 224 | 08072ED4 (switch over e0-e9, e30-e38) | e4 / e6 / e33 | Mars-side pairs (Cockatrice/Griffin/Golem, probably) |
| 109 | 08076E5C | e43 | Diana+Golem |
| 330 | 080849A4 | none | unknown |

No sound call found next to effect 39 (the module's Mars+Black Dog shot) or e9. Apollo+Mandragora (e52),
Golem (e53), Cockatrice (e54) have no call nearby either.
