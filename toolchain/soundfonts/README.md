# SoundFonts for MIDI music import

Nothing is bundled. In the editor open **Level settings → SoundFonts…** and press **Download** next to one:
the server fetches it from its official source, checks a pinned SHA-256 and saves it here with its licence.

| Name | Size | Author | Licence | Source |
| --- | --- | --- | --- | --- |
| GeneralUser GS | 31 MB | S. Christian Collins | GeneralUser GS License v2.0 (free use, modification, repackaging) | github.com/mrbumpy409/GeneralUser-GS |
| FluidR3 GM | 142 MB | Frank Wen, Toby Smithe | MIT | Debian `fluid-soundfont-gm` |
| TimGM6mb | 6 MB | Tim Brechbill | GPL-2 | Debian `timgm6mb-soundfont` |

Any other `.sf2` you drop in this folder is listed too. `demo_castle.mid` is an original test tune
(`tools/make_soundfont_demo.py`) used by the preview player. MIDI is rendered with VLC's FluidSynth plugin.
