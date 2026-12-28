# Wily's Castle: how the first video was made

These are the original scripts behind *Mega Man 2 Wily's Castle, Painted One Pixel at a Time*. They are kept as a
worked example, not a polished tool: frame numbers, screen positions and tile rules are written into the code for one
recording. To paint your own video, use the `pixelation` tool in the main folder.

What this version does that the general tool does not:

- **Carves Celtic knotwork into the stage.** `carve.py` sorts the stitched map into brick, stone, fence, ground and
  cloud tiles, then draws woven patterns into each kind.
- **Uses hand-set timing** for the opening, the climb, the dragon fight and the ending (`timeline.py`).

**No game footage, sprites or music are included**, because they belong to other people. You would need to supply:

| File | What it is |
|---|---|
| `nes.rgb` | your recording, as raw 256x224 RGB frames |
| `original.png` | the castle title sprite, scaled up 4x |
| `celtic-castle-8bit.png` | the same sprite with your own ornament drawn on |
| `m.wav` | the music, mono, 11025 Hz |

The scripts run in this order: `track.py`, `mosaic.py`, `music.py`, `carve.py`, `comp.py`, then
`engine.py FIRST LAST out.mp4` with the environment variables `RAW=1` and `DOT=1` set.
