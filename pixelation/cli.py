"""Command line: python -m pixelation input.mp4 output.mp4"""
import argparse
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

from . import config, scene, timeline, video


def parse(argv=None):
    p = argparse.ArgumentParser(prog="pixelation", description="Turn pixel-art video into a painting that builds itself ahead of the camera.")
    p.add_argument("input")
    p.add_argument("output", help="an .mp4, or a .png when used with --still")
    p.add_argument("-c", "--config", help="TOML settings file")
    p.add_argument("--audio", help="music or sound to use instead of the video's own")
    p.add_argument("--mute", action="store_true", help="leave out all sound")
    p.add_argument("--start", type=float, default=0.0, help="start this many seconds in")
    p.add_argument("--seconds", type=float, help="only do this much of the video")
    p.add_argument("--still", type=float, metavar="TIME", help="save one frame, at this many seconds, as a PNG")
    return p.parse_args(argv)


def run(args):
    cfg = config.load(args.config)
    video.require_ffmpeg()
    if not Path(args.input).is_file():
        raise RuntimeError(f"{args.input} does not exist")
    if Path(args.input).resolve() == Path(args.output).resolve():
        raise RuntimeError("the output would overwrite the input; choose another name")
    from .engine import Painter     # after the cheap checks: this needs a graphics driver
    info, crop = video.probe(args.input), cfg["input"]["crop"]
    if crop and (crop[0] + crop[2] > info["width"] or crop[1] + crop[3] > info["height"]):
        raise ValueError(f"input.crop {crop} does not fit inside the {info['width']}x{info['height']} video")
    aspect = crop[2] / crop[3] if crop else info["width"] / info["height"]
    fps = float(info["fps"])
    # On Windows a memory-mapped file cannot be deleted until it is closed, so clean-up errors are ignored.
    with tempfile.TemporaryDirectory(prefix="pixelation-", ignore_cleanup_errors=True) as tmp:
        raw = Path(tmp) / "frames.rgb"
        print("reading the video", flush=True)
        frames = video.decode(args.input, cfg["input"]["grid"], crop, raw, args.start, args.seconds)
        n = len(frames)
        print(f"following the camera through {n} frames", flush=True)
        cam, shot = scene.track(raw, frames.shape, cfg["input"]["max_scroll"])
        plan = timeline.build(cfg, n, fps, cam, shot)
        painter = Painter(cfg, aspect)
        stages = {}

        def frame(i):
            src = int(plan["source"][i])
            rgb, solid = np.array(frames[src]), np.zeros(frames.shape[1:3], bool)
            if cfg["paint"]["solid_characters"]:
                s = shot[src]
                if s not in stages:
                    stages.clear()      # shots play in order, so only one map is needed at a time
                    where = np.nonzero(shot == s)[0]
                    print(f"stitching the scenery of shot {s + 1}", flush=True)
                    stages[s] = (where[0], *scene.stitch(frames[where[0]:where[-1] + 1], cam[where]))
                first, stage, at = stages[s]
                x, y = at[src - first]
                solid = scene.foreground(rgb, stage[y:y + rgb.shape[0], x:x + rgb.shape[1]])
            moment = {k: v[i] for k, v in plan.items()}
            return painter.render(rgb, solid, cam[src], moment)

        size = painter.size
        if args.still is not None:
            from PIL import Image
            data = frame(min(n - 1, max(0, round(args.still * fps))))
            Image.frombytes("RGB", size, data).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(args.output)
        else:
            audio = None if args.mute else args.audio or (args.input if info["audio"] else None)
            out = cfg["output"]
            writer = video.Writer(args.output, size, info["fps"], out["crf"], out["preset"], audio,
                                  0.0 if args.audio else args.start, n / fps)
            began = time.time()
            for i in range(n):
                writer.write(frame(i))
                if i % 100 == 99:
                    print(f"painted {i + 1} of {n} frames ({(i + 1) / (time.time() - began):.1f} a second)", flush=True)
            writer.close()
        del frames
    print("saved", args.output)


def main(argv=None):
    args = parse(argv)
    try:
        run(args)
    except (RuntimeError, ValueError, MemoryError) as e:
        sys.exit(f"error: {e}")
