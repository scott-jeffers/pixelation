"""Settings: defaults, overridden by an optional TOML file."""
import copy
import tomllib

DEFAULTS = {
    "input": {
        "grid": [256, 224],     # the art's native resolution, in game pixels
        "crop": [],             # [x, y, width, height] of the picture inside the video; empty = whole frame
        "max_scroll": 14,       # fastest camera move to look for, in game pixels per frame
    },
    "paint": {
        "dot": 1,               # dots per game pixel along each side: 1 = chunky, 2 = fine
        "relief": 1.0,          # how far the paint stands off the canvas
        "color_mix": 1.0,       # 0 = exact source colors, 1 = colors broken up like pointillism
        "canvas": [226, 217, 196],
        "solid_characters": True,   # keep moving characters whole where the scene is still unpainted
    },
    "edge": {
        "direction": "auto",    # auto (follow the camera), right, left, up, down, or none (always complete)
        "push": 0.0,            # positive moves the unpainted edge outward, negative inward
        "slide": True,          # slide the picture away from the edge to show more bare canvas
        "keys": [],             # optional [{time = 12.0, direction = "up", push = 0.1}, ...]
    },
    "opening": {
        "style": "center",      # center (build outward), edge (paint across), or none
        "seconds": 8.0,
        "center": [0.5, 0.5],   # where a center opening starts, as a fraction of the picture
        "hold": 0.0,            # freeze the source on the frame at this time until the video reaches it
    },
    "ending": {"seconds": 3.5},  # fill in the last bare canvas over this long; 0 = leave it unpainted
    "output": {"size": [1920, 1080], "crf": 20, "preset": "medium", "samples": 4},
}
DIRECTIONS = {"right": 0.0, "up": 90.0, "left": 180.0, "down": 270.0}


def load(path=None):
    cfg = copy.deepcopy(DEFAULTS)
    if path:
        with open(path, "rb") as f:
            user = tomllib.load(f)
        for section, values in user.items():
            if section not in cfg:
                raise ValueError(f"unknown section [{section}]; expected one of {', '.join(cfg)}")
            for key, value in values.items():
                if key not in cfg[section]:
                    raise ValueError(f"unknown setting {section}.{key}; expected one of {', '.join(cfg[section])}")
                cfg[section][key] = value
    validate(cfg)
    return cfg


def validate(cfg):
    if cfg["paint"]["dot"] not in (1, 2, 3, 4):
        raise ValueError("paint.dot must be 1, 2, 3 or 4")
    if cfg["edge"]["direction"] not in ("auto", "none", *DIRECTIONS):
        raise ValueError("edge.direction must be auto, none, right, left, up or down")
    if cfg["opening"]["style"] not in ("center", "edge", "none"):
        raise ValueError("opening.style must be center, edge or none")
    if any(v % 2 for v in cfg["output"]["size"]):
        raise ValueError("output.size must be even numbers")
    for k in cfg["edge"]["keys"]:
        if "time" not in k or k.get("direction", "right") not in DIRECTIONS:
            raise ValueError("each edge key needs a time, and its direction must be right, left, up or down")
