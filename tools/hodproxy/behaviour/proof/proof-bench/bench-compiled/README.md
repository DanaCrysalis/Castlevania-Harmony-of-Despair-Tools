# bench-compiled: the slot for the compiled tier's variant

Empty on purpose: the compiled tier (WASM_LOADTIME_COMPILE.md, section 7 step 1) is not built, and the engine has no
`compile` manifest key yet. When it exists, this folder is the third variant of the benchmark, **the same module**:

1. Copy `..\bench-wasm\main.wasm` and `..\bench-wasm\settings.json` here (the same bytes and the same work: the checksums
   in the log must equal bench-lua's and bench-wasm's).
2. `behaviour.txt` = bench-wasm's lines plus the manifest key that asks for the compiled tier (`"compile": "auto"` in the
   `.hodmod` block; in the proof folder's `behaviour.txt` the line the loader's parser takes for it), and the id
   `bench-compiled` (the folder name). **bench-wasm then needs `compile never`** so it stays on wasm3 for the comparison.
3. `game\stage_bench.py` stages every variant that has a `behaviour.txt`; `offline\compare.py` is built for two variants
   (add `bench-compiled` to `VARIANTS` and the table columns when it runs).
4. The debug overlay says which tier a module runs on ("compiled" or "wasm3: why"): record it, and check the log has no
   "falling back to wasm3" line before trusting a compiled number.

Pass mark from the plan (B5): at least 5x faster than wasm3 on the compute windows (math, array), no frame-time
regression with the tier on and mods idle, no boot or stability change. The `calls` window is host-bound and should be
about 1x; `div` shows what the compiled tier's gas does to division.
