# Art from Dawn of Sorrow and Portrait of Ruin (`ds-sprite`)

`rom-sprite`'s `ds-sprite` source reads sprites from the player's own Dawn of Sorrow (`ACVE`), Portrait of Ruin
(`ACBE`) or Order of Ecclesia (`YR9E`) USA ROM. The mod carries no game art: the player's Mod Loader reads their ROM
at Start. Spec: `docs/research/ROM_ART_RECIPES.md` section 12; reference: `docs/HODMOD_REFERENCE_FOR_AI.md` 7.4.

The frame numbers, page files and sha256 values come from the ROM, so these examples are commands you run on your
own ROM, not finished mods. `tools/ds_sprite_info.py` reads the ROM on your PC and prints or writes everything the
recipe needs. Nothing from the ROM leaves your PC; the PNGs it draws are for you to look at.

**Status (2026-12-04):** the reader and the helper were checked on Order of Ecclesia's ROM only. No Dawn of Sorrow or
Portrait of Ruin ROM was available. Their table addresses are DSVEdit's and have not been tried. If a step below stops
with an error, the error names the address or file it could not read.

## Dawn of Sorrow: the Hippogryph high jump

1. Find Soma's sprite and the files it needs:

   ```
   python tools/ds_sprite_info.py "Castlevania - Dawn of Sorrow (USA).nds" --player soma
   ```

   This prints the frame and animation counts, the `ds-sprite` source, and the resources files with their sha256.
   If Soma's sprite pointer is a buffer that the game fills while it runs, the helper stops and shows the player
   entry's file-name field. In that case, pass the sprite's address with `--sprite` (DSVEdit's sprite editor shows
   it), along with `--gfx-list` and `--palette`.

2. Find the high jump. The game has a "Hippogryph jumping" state. Draw animations until you find it:

   ```
   python tools/ds_sprite_info.py "<your ROM>" --player soma --anim 20 --png anim20.png
   ```

3. Write the recipe:

   ```
   python tools/ds_sprite_info.py "<your ROM>" --player soma --anim <N> --name hjump --recipe hjump.json
   ```

   `hjump.json` holds two things to paste into a hodmod (see
   [`../script_features/pc98_rusty_art/hodmod.json`](../script_features/pc98_rusty_art/hodmod.json) for the
   surrounding mod):
   - a `resources` block with an `nds-rom` source that accepts `ACVE` and takes each file by path and sha256;
   - a package `make` entry: a `rom-sprite` that packs the animation's frames into `p_hjump.opd`, using
     `opd/skill/rbc/p_rbc08.opd` as the container.

   The mod's `needs` must include `resources`, `packages` and `dos-convert`. You can use `--frames 10,11,12` in place
   of `--anim` to pick single frames.

## Portrait of Ruin: Jonathan

```
python tools/ds_sprite_info.py "Castlevania - Portrait of Ruin (USA).nds" --list-players
python tools/ds_sprite_info.py "<your ROM>" --player jonathan --anim 0 --png jonathan0.png
python tools/ds_sprite_info.py "<your ROM>" --player jonathan --anim 0 --name jona --recipe jona.json
```

As on Order of Ecclesia, a Portrait of Ruin player's sprite is an `so/` file. When the table's sprite pointer is a
buffer, the helper finds the file through the player entry's asset index. Use `por-convert` in `needs`.

## The source by hand

```json
"sources": {"soma": {"format": "ds-sprite",
                     "sprite": {"ptr": "0x0222E478"},
                     "pages": ["sc/<page 0>.dat", "sc/<page 1>.dat"],
                     "palettes": {"ptr": "0x0222E47C"},
                     "code": ["arm9", 0, 1, 2, 3, 4, 5]}}
```

- `ptr` reads the address held at that RAM address; this example uses the sprite and palette fields of DSVEdit's
  Soma entry.
- `ram` names the address itself.
- `sprite` can also name an `so/` file.
- `code` lists only what the addresses are in. The helper works this out for you.
- Every `ftc/` file and the header range `{offset 0, size 512}` go into the resources block, as the helper lists them.
- Sounds: `rom-sound` with `"rom": "ACVE"` (or `ACBE`) takes `sdat-strm` and `sdat-wave` from the game's `.sdat`,
  as for Order of Ecclesia. Take the `.sdat` by the path in your ROM's file list.
