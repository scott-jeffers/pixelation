"""Seamless Celtic knotwork tiles, for carving into pixel art.

A strand crosses every cell of a square lattice; where strands meet they pass over and under in turn.
Breaks turn selected crossings aside, which changes plain basket weave into varied knots.
"""
import argparse

import numpy as np

GROUND, OUTLINE, STRAND, LIGHT, SHADE = range(5)
VARIED = {(1, 2): "v", (5, 2): "v", (3, 0): "h", (3, 4): "h", (7, 4): "v", (1, 6): "h", (5, 6): "h", (7, 0): "v"}


def knot(size=64, cell=8, thickness=2.1, breaks=None):
    """A size x size tile of the labels above. size / cell must be an even whole number."""
    if size % cell or (size // cell) % 2:
        raise ValueError("size / cell must be an even whole number, or the weave will not tile")
    breaks, n, S = breaks or {}, size // cell, 3
    yy, xx = (np.mgrid[0:size * S, 0:size * S] + 0.5) / S
    lab = np.zeros((size * S, size * S), int)

    def end(i, j, ci, cj):
        x, y, b = i * cell, j * cell, breaks.get((i % n, j % n))
        if b == "v":
            x += (1 if ci >= i else -1) * cell * 0.36
        if b == "h":
            y += (1 if cj >= j else -1) * cell * 0.36
        return x, y

    def paint(line, half, label=None):
        for ox in (-size, 0, size):
            for oy in (-size, 0, size):
                best, side = np.full(xx.shape, 1e9), np.zeros(xx.shape)
                for (x0, y0), (x1, y1) in zip(line[:-1], line[1:]):
                    x0, x1, y0, y1 = x0 + ox, x1 + ox, y0 + oy, y1 + oy
                    if max(x0, x1) < -2 * half or min(x0, x1) > size + 2 * half or max(y0, y1) < -2 * half or min(y0, y1) > size + 2 * half:
                        continue
                    u = np.clip(((xx - x0) * (x1 - x0) + (yy - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1)
                    ex, ey = xx - x0 - u * (x1 - x0), yy - y0 - u * (y1 - y0)
                    d = np.hypot(ex, ey)
                    m = d < best
                    best[m], side[m] = d[m], ey[m]
                m = best <= half
                lab[m] = label if label is not None else np.where(side[m] < -half * .35, LIGHT, np.where(side[m] > half * .45, SHADE, STRAND))

    lines = []
    for cj in range(n):
        for ci in range(n):
            a, b = ((ci, cj), (ci + 1, cj + 1)) if (ci + cj) % 2 else ((ci, cj + 1), (ci + 1, cj))
            lines.append([end(*a, ci, cj), ((ci + .5) * cell, (cj + .5) * cell), end(*b, ci, cj)])
    for line in lines:
        paint(line, thickness + 1, OUTLINE)
    for line in lines:
        paint(line, thickness)
    for j in range(n):
        for i in range(n):
            if (i + j) % 2 and (i, j) not in breaks:
                s, r = 1 if j % 2 else -1, cell * .5
                x, y = i * cell, j * cell
                paint([(x - r * .75, y - s * r * .75), (x + r * .75, y + s * r * .75)], thickness + 1, OUTLINE)
                paint([(x - r, y - s * r), (x + r, y + s * r)], thickness)
    k = lab.reshape(size, S, size, S).transpose(0, 2, 1, 3).reshape(size, size, -1)
    return np.array([[np.bincount(k[y, x], minlength=5).argmax() for x in range(size)] for y in range(size)], np.uint8)


def main():
    from PIL import Image
    p = argparse.ArgumentParser(description="Save a seamless Celtic knot tile as a PNG.")
    p.add_argument("output")
    p.add_argument("--plain", action="store_true", help="simple basket weave, with no varied breaks")
    p.add_argument("--repeat", type=int, default=2)
    a = p.parse_args()
    colors = np.array([(150, 78, 14), (70, 30, 4), (236, 164, 52), (255, 214, 120), (204, 122, 26)], np.uint8)
    tile = colors[knot(breaks=None if a.plain else VARIED)]
    im = Image.fromarray(np.tile(tile, (a.repeat, a.repeat, 1)))
    im.resize((im.width * 4, im.height * 4), 0).save(a.output)


if __name__ == "__main__":
    main()
