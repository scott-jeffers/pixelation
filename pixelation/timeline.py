"""What the paint does on every frame: where the unpainted edge is and how the picture opens and closes."""
import numpy as np
from scipy.ndimage import gaussian_filter1d

from .config import DIRECTIONS

COMPLETE = 0.56     # an edge pushed out this far leaves no bare canvas inside the picture


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def follow_camera(cam, shot, fps):
    """Edge angle in degrees: the way the camera is heading, turning smoothly between directions."""
    step = np.diff(cam, axis=0, prepend=cam[:1]).astype(float)
    step[np.diff(shot, prepend=shot[:1]) != 0] = 0
    window = max(3, int(fps * 0.8))
    speed = np.stack([np.convolve(step[:, i], np.ones(window) / window, "same") for i in (0, 1)], 1)
    angle, now = np.full(len(cam), np.nan), None
    for f, (dx, dy) in enumerate(speed):
        if max(abs(dx), abs(dy)) > 0.25:
            now = (0.0 if dx > 0 else 180.0) if abs(dx) >= abs(dy) else (270.0 if dy > 0 else 90.0)
        if now is not None:
            angle[f] = now
    if now is None:
        return np.zeros(len(cam))
    angle[np.isnan(angle)] = angle[~np.isnan(angle)][0]
    return gaussian_filter1d(np.rad2deg(np.unwrap(np.deg2rad(angle))), fps * 0.5, mode="nearest")


def build(cfg, n, fps, cam, shot):
    t = np.arange(n) / fps
    edge, opening = cfg["edge"], cfg["opening"]
    push = np.full(n, float(edge["push"]))
    if edge["direction"] == "auto":
        angle = follow_camera(cam, shot, fps)
    else:
        angle = np.full(n, DIRECTIONS.get(edge["direction"], 0.0))
    if edge["keys"]:
        keys = sorted(edge["keys"], key=lambda k: k["time"])
        at = [k["time"] for k in keys]
        if any("direction" in k for k in keys):
            turns = np.unwrap(np.deg2rad([DIRECTIONS[k.get("direction", "right")] for k in keys]))
            angle = np.rad2deg(np.interp(t, at, turns))
        push = np.interp(t, at, [k.get("push", edge["push"]) for k in keys])
    if edge["direction"] == "none":
        push[:] = COMPLETE
    open_amount = np.ones(n)        # 0 = picture centered and complete, 1 = edge fully in play
    radial, radius = np.zeros(n), np.zeros(n)
    length = opening["seconds"]
    if opening["style"] == "center" and length > 0:
        radial = (t < length + 0.3).astype(float)
        radius = np.clip(t / length, 0, 1) ** 1.15
        open_amount = ease((t - length - 0.3) / 3)
        push = COMPLETE + (push - COMPLETE) * open_amount
    elif opening["style"] == "edge" and length > 0:
        push = push - 1.0 * (1 - ease(t / length))
    if cfg["ending"]["seconds"] > 0:
        close = ease((t - (t[-1] - cfg["ending"]["seconds"])) / (cfg["ending"]["seconds"] * 0.9))
        push = push + (np.maximum(COMPLETE, push) - push) * close
        open_amount = open_amount * (1 - close)
    if edge["direction"] == "none" or not edge["slide"]:
        open_amount = np.zeros(n)
    hold = int(round(opening["hold"] * fps))
    return {"t": t, "angle": np.deg2rad(angle), "push": push, "radial": radial, "radius": radius,
            "slide": open_amount, "source": np.maximum(np.arange(n), min(hold, n - 1))}
