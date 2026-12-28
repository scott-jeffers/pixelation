"""Reading and writing video through ffmpeg."""
import json
import shutil
import subprocess
from fractions import Fraction

import numpy as np


def require_ffmpeg():
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise RuntimeError(f"{tool} was not found. Install ffmpeg and make sure it is on your PATH.")


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)],
                         capture_output=True, text=True)
    if out.returncode:
        raise RuntimeError(f"could not read {path}: {out.stderr.strip()}")
    streams = json.loads(out.stdout)["streams"]
    video = next((s for s in streams if s["codec_type"] == "video"), None)
    if video is None:
        raise RuntimeError(f"{path} has no video stream")
    return {"width": video["width"], "height": video["height"], "fps": Fraction(video["r_frame_rate"]),
            "audio": any(s["codec_type"] == "audio" for s in streams)}


def decode(path, grid, crop, raw_path, start=0.0, seconds=None):
    """Shrink the video to its native pixel grid. Returns frames as (n, height, width, 3) uint8."""
    w, h = grid
    chain = [] if not crop else ["crop={2}:{3}:{0}:{1}".format(*crop)]
    chain.append(f"scale={w}:{h}:flags=area")
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", str(start), "-i", str(path)]
    if seconds:
        cmd += ["-t", str(seconds)]
    cmd += ["-an", "-vf", ",".join(chain), "-pix_fmt", "rgb24", "-f", "rawvideo", str(raw_path)]
    subprocess.run(cmd, check=True)
    frames = np.memmap(raw_path, np.uint8, "r")
    if frames.size < w * h * 3:
        raise RuntimeError("no frames were decoded; check --start and --seconds")
    return frames.reshape(-1, h, w, 3)


class Writer:
    """Pipes bottom-up RGB frames to an H.264 file, optionally with sound."""

    def __init__(self, path, size, fps, crf, preset, audio=None, audio_start=0.0, seconds=None):
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "{}x{}".format(*size),
               "-r", str(fps), "-i", "-"]
        if audio:
            cmd += ["-ss", str(audio_start), "-i", str(audio), "-map", "0:v", "-map", "1:a", "-af", "apad",
                    "-t", str(seconds), "-c:a", "aac", "-b:a", "256k"]
        cmd += ["-vf", "vflip,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264",
                "-preset", preset, "-crf", str(crf), "-colorspace", "bt709", "-color_primaries", "bt709",
                "-color_trc", "bt709", "-movflags", "+faststart", str(path)]
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    def write(self, data):
        self.proc.stdin.write(data)

    def close(self):
        self.proc.stdin.close()
        if self.proc.wait():
            raise RuntimeError("ffmpeg failed while writing the video")
