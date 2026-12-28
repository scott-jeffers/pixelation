"""Make a short original pixel-art clip to try the tool on: a lantern bearer walks right, then climbs a tower.

    python examples/make_test_clip.py test-clip.mp4
"""
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pixelation.knot import VARIED, knot  # noqa: E402

W, H, FPS = 256, 224, 30
WALK, CLIMB = 480, 360      # how far the camera travels, in game pixels
HERO = ["...yyyy...", "..yyyyyy..", "..ysksky..", "..yssssy..", "...ssss...", "..pppppp..", ".pppppppp.", ".p.pppp.pl",
        "...pppp.ll", "...pppp...", "...p..p...", "..bb..bb.."]
INK = {"y": (222, 120, 60), "s": (246, 206, 160), "k": (30, 24, 40), "p": (120, 60, 140), "l": (255, 232, 120), "b": (70, 44, 30)}


def world():
    rng = np.random.default_rng(3)
    ww, wh = WALK + W, CLIMB + H
    yy, xx = np.mgrid[0:wh, 0:ww]
    img = np.zeros((wh, ww, 3), np.uint8)
    img[:] = (60, 72, 132)
    img[(yy // 6 + xx // 6) % 2 + yy / 120 > 4.2] = (92, 96, 160)
    for _ in range(90):                                  # stars
        y, x = rng.integers(0, wh - 110), rng.integers(0, ww)
        img[y:y + 2, x:x + 2] = (236, 226, 170)
    hill = wh - 86 + 14 * np.sin(np.arange(ww) / 37) + 7 * np.sin(np.arange(ww) / 13)
    img[yy > hill] = (44, 92, 88)
    img[(yy > hill) & ((xx + yy) % 9 < 2)] = (58, 116, 100)
    tile = knot(breaks=VARIED)
    stone = np.array([(96, 100, 120), (50, 52, 70), (170, 176, 190), (222, 226, 234), (132, 138, 154)], np.uint8)[tile]
    earth = np.array([(120, 70, 40), (62, 34, 22), (206, 140, 66), (244, 198, 116), (168, 104, 50)], np.uint8)[tile]
    ground = yy >= wh - 40
    img[ground] = earth[yy[ground] % 64, xx[ground] % 64]
    img[wh - 44:wh - 40] = (120, 190, 90)
    tower = (xx >= WALK + 60) & (yy < wh - 44)
    img[tower] = stone[yy[tower] % 64, xx[tower] % 64]
    for x in range(40, WALK, 97):                        # standing stones
        img[wh - 72:wh - 44, x:x + 14] = (150, 152, 164)
        img[wh - 72:wh - 44, x + 11:x + 14] = (104, 106, 122)
    ladder = slice(WALK + 120, WALK + 136)
    img[:wh - 44, ladder] = (28, 26, 36)
    rungs = (np.arange(wh - 44) % 8) < 3
    img[:wh - 44, ladder][rungs] = (214, 180, 110)
    return img


def frames():
    img, base = world(), CLIMB
    route = [(0, base, 100 + 0, "stand")] * 15
    route += [(x, base, x + 100, "walk") for x in range(0, WALK + 1, 3)]
    route += [(WALK, base, WALK + 100 + i, "walk") for i in range(0, 24, 2)]
    route += [(WALK, y, WALK + 123, "climb") for y in range(base, -1, -4)]
    route += [(WALK, 0, WALK + 123, "climb")] * 30
    for i, (cx, cy, hx, what) in enumerate(route):
        view = img[cy:cy + H, cx:cx + W].copy()
        x = hx - cx
        y = H - 44 - 12 - (abs(i % 8 - 4) // 2 if what == "walk" else 0) if what != "climb" else H - 100 + min(0, cy - base + 44) // 9
        for j, row in enumerate(HERO):
            for k, ch in enumerate(row):
                if ch != ".":
                    view[y + j, x + k] = INK[ch]
        yield view


def write(path):
    out = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-vf", f"scale={W * 4}:{H * 4}:flags=neighbor", "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", str(path)],
                           stdin=subprocess.PIPE)
    n = 0
    for f in frames():
        out.stdin.write(f.tobytes())
        n += 1
    out.stdin.close()
    if out.wait():
        raise SystemExit("ffmpeg could not write the clip")
    return n


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "test-clip.mp4"
    print(target, write(target), "frames")
