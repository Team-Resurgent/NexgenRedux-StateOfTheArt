<h1 align="center">State of the Art</h1>

<p align="center"><b>An HD remake of Spaceballs' Amiga demo (1992), running natively on Nexgen Redux</b></p>

<p align="center">
  <a href="https://discord.gg/VcdSfajQGK"><img src="https://img.shields.io/badge/chat-on%20discord-7289da.svg?logo=discord" alt="Discord"></a>
</p>

<p align="center">
  <a href="https://ko-fi.com/J3J7L5UMN"><img src="https://ko-fi.com/img/githubbutton_sm.svg" alt="ko-fi"></a>
  <a href="https://www.patreon.com/teamresurgent"><img src="https://img.shields.io/badge/Patreon-F96854?style=for-the-badge&logo=patreon&logoColor=white" alt="Patreon"></a>
</p>

<p align="center">
  <a href="https://www.youtube.com/watch?v=u5-NiTgny0I"><img src="docs/screenshots/main.png" alt="Watch the video: the blue dancer over the ring pattern" width="80%"></a>
</p>

<p align="center"><a href="https://www.youtube.com/watch?v=u5-NiTgny0I"><b>Watch the video on YouTube</b></a></p>

A work in progress, with every part now ported: the intro, title cards, production screen, striped dancer, picture strips, echo dancer, colour-grid dancer, half-brite dancer, second strips, blue dancer and two more half-brite dancers and layered shapes, a fourth half-brite dancer the long last dance and the ending of **State of the Art** by **Spaceballs** (Amiga, 1992), redrawn from the disk's own shape
data by a [Nexgen Redux](https://github.com/Team-Resurgent/NexgenRedux) screen. The demo, its artwork and its music
belong to its authors.

**Download:** the [latest build](https://github.com/Team-Resurgent/NexgenRedux-StateOfTheArt/releases/latest) has versions for Windows, Linux, macOS, Android, the web, Xbox One and Series, and the original Xbox, with how to run each. On Windows, unzip and run `nexgen.exe`.

The script is `media/sota/main/main.as`. To run it from a clone, put a `nexgen.exe` built from [Nexgen Redux](https://github.com/Team-Resurgent/NexgenRedux) in this folder.

`tools/extract.py` remakes the files in `media/sota/main/asset` from the original demo's disk image, which is not in this repository: put your own copy at `disk/Stateart.adf`. It needs ffmpeg.

**Flashing images:** like the original, the ending strobes quickly for about 20 seconds.

The HD look has smoothed edges, a soft glow or shadow round the dancers, curved outlines and blended movement in three of the dances, smooth colour gradients, a shimmer where the yellow rings overlap, a slow camera drift, flashes between parts and dancers that sway in front of their background.

On the original Xbox it shows a plainer look, with the `_sd` pictures that `tools/xbox.py` makes at half size: the console has 64 MB.
