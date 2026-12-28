"""Understanding the footage: camera movement, the stitched stage map, and what moves in front of it."""
from concurrent.futures import ProcessPoolExecutor
import os

import numpy as np
from scipy.ndimage import uniform_filter


def _track_range(args):
    raw_path, shape, first, last, reach = args
    frames = np.memmap(raw_path, np.uint8, "r", shape=shape)
    h, w = shape[1:3]
    moves = [(dx, 0) for dx in range(-reach, reach + 1)] + [(0, dy) for dy in range(-reach, reach + 1) if dy]
    gray = lambda f: frames[f].astype(np.int16).sum(2) // 3
    out, prev = [], gray(max(first - 1, 0))
    for f in range(first, last):
        cur = gray(f)
        edges = np.zeros((h, w), bool)      # only textured pixels say anything about movement
        edges[1:-1, 1:-1] = (abs(cur[1:-1, 2:] - cur[1:-1, :-2]) + abs(cur[2:, 1:-1] - cur[:-2, 1:-1])) > 28
        score = {}
        for dx, dy in moves:
            y0, y1, x0, x1 = max(0, -dy) + 2, min(h, h - dy) - 2, max(0, -dx) + 2, min(w, w - dx) - 2
            m = edges[y0:y1, x0:x1]
            d = abs(cur[y0:y1, x0:x1] - prev[y0 + dy:y1 + dy, x0 + dx:x1 + dx])[m]
            score[dx, dy] = np.minimum(d, 60).mean() if d.size > 60 else 0.0
        best, still = min(score, key=score.get), score[0, 0]
        if score[best] > still * 0.8:
            best = (0, 0)
        cut = score[best] > 22 and (abs(cur - prev) > 30).mean() > 0.35
        out.append((0, 0, 1) if cut else (*best, 0))
        prev = cur
    return out


def track(raw_path, shape, reach=14, workers=None):
    """Camera position (x, y) and shot number for every frame, in game pixels."""
    n = shape[0]
    size = max(40, n // 64 + 1)
    jobs = [(str(raw_path), shape, a, min(a + size, n), reach) for a in range(0, n, size)]
    workers = min(workers or max(1, (os.cpu_count() or 2) - 2), len(jobs))
    if workers <= 1:
        parts = [_track_range(j) for j in jobs]
    else:
        with ProcessPoolExecutor(workers) as pool:
            parts = list(pool.map(_track_range, jobs))
    steps = np.array([s for p in parts for s in p])
    steps[0] = 0
    return np.cumsum(steps[:, :2], axis=0), np.cumsum(steps[:, 2])


def stitch(frames, cam, keep=15, max_samples=900):
    """Rebuild the still scenery of one shot by taking the median of what each spot showed over time."""
    n, h, w = frames.shape[:3]
    cam = cam - cam.min(0)
    W, H = cam.max(0) + (w, h)
    if int(W) * int(H) * keep * 3 > 3_000_000_000:
        raise MemoryError("the stage map for this shot is too large; render it in shorter pieces with --start and --seconds")
    samples = np.zeros((H, W, keep, 3), np.uint8)
    count = np.zeros((H, W), np.int32)
    rng = np.random.default_rng(1)
    for f in np.unique(np.linspace(0, n - 1, min(n, max_samples)).astype(int)):
        x, y = cam[f]
        c = count[y:y + h, x:x + w]
        slot = np.where(c < keep, c, (rng.random(c.shape) * (c + 1)).astype(int))
        yy, xx = np.nonzero(slot < keep)
        samples[yy + y, xx + x, slot[yy, xx]] = frames[f][yy, xx]
        c += 1
    stage = np.zeros((H, W, 3), np.uint8)
    filled = np.minimum(count, keep)
    for k in range(1, keep + 1):
        spot = filled == k
        if spot.any():
            stage[spot] = np.median(samples[spot][:, :k], axis=1)
    return stage, cam


def foreground(frame, stage_view, tolerance=44):
    """Pixels that do not match the scenery behind them: heroes, enemies, menus."""
    diff = np.abs(frame.astype(np.int16) - stage_view).max(2) > tolerance
    near = uniform_filter(diff.astype(float), 3) * 9
    mask = (diff & (near >= 2.9)) | (near >= 6.5)
    return mask if mask.mean() < 0.6 else np.zeros_like(mask)   # a fade or flash, not a character
