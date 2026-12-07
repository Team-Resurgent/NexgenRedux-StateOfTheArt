# State of the Art, native port

A work in progress, with every part now ported: the intro, title cards, production screen, striped dancer, picture strips, echo dancer, colour-grid dancer, half-brite dancer, second strips, blue dancer and two more half-brite dancers and layered shapes, a fourth half-brite dancer the long last dance and the ending of **State of the Art** by **Spaceballs** (Amiga, 1992), redrawn from the disk's own shape
data by a [Nexgen Redux](https://github.com/Team-Resurgent/NexgenRedux) screen. The demo, its artwork and its music
belong to its authors. Ask them before publishing this repository.

Run `nexgen.exe` (Windows). The script is `media/sota/main/main.as`.

`tools/extract.py` remakes the files in `media/sota/main/asset` from `disk/Stateart.adf`; it needs ffmpeg.

**Flashing images:** like the original, the ending strobes quickly for about 20 seconds.

Press M while it plays to switch between the modern look (smoothed edges, a soft glow or shadow round the dancers, curved outlines and blended movement in three of the dances, smooth colour gradients, a shimmer where the yellow rings overlap) and the plain one.
