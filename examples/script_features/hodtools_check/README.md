# Checking a mod and making its hashes

`check_examples.ps1` packs every example in `examples/script_features/` and runs `hodtools check` on it. Use it as a
pattern for your own mod:

```powershell
python tools/hodtools.py check my-mod.hodmod
python tools/hodtools.py build-hashes my-mod.hodmod --out my-mod-hashed.hodmod
```

`check` reads the mod as the Mod Loader does, checks every Lua script with the engine's own Lua 5.4 ("every script
loads", or the line and the error), and lists each overlay whose `expect_sha256` / `sha256` differs from what comes out
on your game. `build-hashes` writes the real hashes into a copy. Details: `docs/HODMOD_REFERENCE_FOR_AI.md` 11.0. The
status line for a script-only example says "incompatible: made for  only": that names the game build's family and is
not a script error.
