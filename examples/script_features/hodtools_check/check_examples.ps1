# Runs every example here through the Mod Loader's own checks, from a checkout of the tools (needs Python 3).
#   powershell -File examples/script_features/hodtools_check/check_examples.ps1
# For each folder with a hodmod.json: pack it with examples/wasm/pack_hodmod.py (the manifest, item_slots, behaviour
# block and the engine's Lua 5.4 syntax check), then `hodtools check` (reads it as the Mod Loader does, and for a
# mod with overlays checks it on the game the Mod Loader is set to, listing every overlay hash that differs).
# `hodtools build-hashes <file> --out <new>` does the same and writes the real result hashes into a copy.
# In a release package use HoD Editor Files\tools\hodtools.exe instead of `python tools\hodtools.py`.
$root = Resolve-Path (Join-Path $PSScriptRoot "..\..\..")
$tmp = Join-Path $env:TEMP "script_features_check"
New-Item -ItemType Directory -Force $tmp | Out-Null
Get-ChildItem (Join-Path $PSScriptRoot "..") -Directory | ForEach-Object {
  $m = Join-Path $_.FullName "hodmod.json"
  if (-not (Test-Path $m)) { return }
  $out = Join-Path $tmp ($_.Name + ".hodmod")
  Write-Host "== $($_.Name)"
  python (Join-Path $root "examples\wasm\pack_hodmod.py") $_.FullName -o $out
  if ($LASTEXITCODE -eq 0) { python (Join-Path $root "tools\hodtools.py") check $out }
}
