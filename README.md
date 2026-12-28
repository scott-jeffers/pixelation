# pixelation

Turn pixel-art video into a moving pointillist painting. Every game pixel becomes a small 3-D block of paint, and the
world paints itself onto bare canvas just ahead of the camera.

![A small character walks toward a knotwork tower that is still being painted](docs/example.png)

*Made from the original test clip in this repository.*

## What it does

1. **Shrinks the video to its native pixels**, so one game pixel is one dot of paint.
2. **Follows the camera** and stitches the scenery into one large map.
3. **Finds the moving characters** by comparing each frame with that map, and keeps them whole.
4. **Paints every dot on the graphics card** as a lit block with its own height, color and shadow. Dots belong to the
   scenery, so they land once and stay put as the view scrolls past.

The unpainted edge follows the action: it sits at the right while the camera moves right, and swings to the top when
it climbs.

## Set up

You need Python 3.11 or newer, [ffmpeg](https://ffmpeg.org/download.html) on your PATH, and a graphics driver with
OpenGL 3.3.

```
git clone https://github.com/scott-jeffers/pixelation.git
cd pixelation
python -m pip install .
```

## Try it

```
python examples/make_test_clip.py test-clip.mp4
python -m pixelation test-clip.mp4 painted.mp4
```

## Use your own video

```
python -m pixelation my-game.mp4 painted.mp4 --config my-settings.toml --audio my-song.wav
```

Copy `settings.example.toml` to `my-settings.toml` and change what you like. Two settings matter most:

- **`grid`**: the art's native resolution. A Nintendo (NES) picture is 256 x 240, often recorded with 224 lines showing.
- **`crop`**: where the picture sits inside the video, if there are black bars around it.

Check one frame before rendering everything:

```
python -m pixelation my-game.mp4 check.png --config my-settings.toml --still 12.5
```

| Option | What it does |
|---|---|
| `--still TIME` | saves one frame as a PNG |
| `--start`, `--seconds` | works on part of the video |
| `--audio FILE` | uses this sound instead of the video's own |
| `--mute` | leaves out all sound |

## Celtic knotwork

`pixelation.knot` makes seamless woven tiles you can use in your own pixel art:

```
python -m pixelation.knot knot.png
```

## Good to know

- It works best on side-scrolling pixel art with one background layer. Backgrounds that scroll at several speeds, or a
  camera that moves diagonally, will confuse the camera tracking.
- Score and health bars that stay fixed on screen can be mistaken for scenery and partly dissolve at the edge.
- Paint grain makes large files. Raise `crf` in the settings for smaller ones.
- It has only been run on Windows 11 with an AMD Radeon 890M so far. Reports from other systems are welcome.

## Worked example

[`examples/wily_castle`](examples/wily_castle) holds the original scripts behind the *Mega Man 2 Wily's Castle* video.
No game footage, sprites or music are included.

## Tests

```
python -m pip install ".[dev]"
python -m pytest
```

## License and credits

The code is under the [MIT License](LICENSE). Created by Scott Jeffers, with code written by Claude.

The approach was inspired by the pointillist paintings at [The Last Preserve](https://rustweb.co.uk/gallery/).

The license covers this code only. It gives you no rights to any game, footage or music you run through it. Please get
permission where you need it, and credit the people whose work you use.
