import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from pixelation import config, knot, scene, timeline  # noqa: E402
import make_test_clip as clip  # noqa: E402


@pytest.fixture(scope="module")
def footage(tmp_path_factory):
    path = tmp_path_factory.mktemp("clip") / "frames.rgb"
    frames = np.stack(list(clip.frames()))
    frames.tofile(path)
    return path, frames


@pytest.fixture(scope="module")
def tracked(footage):
    path, frames = footage
    return scene.track(path, frames.shape, workers=1)


def test_camera_is_followed_exactly(tracked):
    cam, shot = tracked
    assert cam[-1].tolist() == [clip.WALK, -clip.CLIMB]
    assert shot.max() == 0


def test_a_hard_cut_starts_a_new_shot(tmp_path):
    rng = np.random.default_rng(0)
    a, b = (np.kron(rng.integers(0, 255, (28, 32, 3)), np.ones((8, 8, 1))).astype(np.uint8) for _ in range(2))
    frames = np.stack([a] * 5 + [b] * 5)
    frames.tofile(tmp_path / "cut.rgb")
    _, shot = scene.track(tmp_path / "cut.rgb", frames.shape, workers=1)
    assert shot.tolist() == [0] * 5 + [1] * 5


def test_map_leaves_out_the_character_and_mask_finds_it(footage, tracked):
    frames, cam = footage[1], tracked[0]
    stage, at = scene.stitch(frames, cam)
    x, y = at[100]
    view = stage[y:y + clip.H, x:x + clip.W]
    truth = clip.world()[y:y + clip.H, x:x + clip.W]
    assert (view == truth).all(2).mean() > 0.995
    mask = scene.foreground(frames[100], view)
    hero = (frames[100] != truth).any(2)
    assert mask[hero].mean() > 0.8
    assert mask[~hero].mean() < 0.01


def test_edge_follows_the_camera(tracked):
    cam, shot = tracked
    angle = timeline.follow_camera(cam, shot, 30)
    assert abs(angle[60]) < 1 and abs(angle[-20] - 90) < 1


def test_picture_opens_and_ends_complete(tracked):
    cam, shot = tracked
    cfg = config.load()
    plan = timeline.build(cfg, len(cam), 30, cam, shot)
    assert plan["radial"][0] == 1 and plan["radius"][0] == 0
    assert plan["push"][-1] >= timeline.COMPLETE - 1e-6


def test_knot_tiles_and_rejects_bad_sizes():
    tile = knot.knot(32, 8)
    assert tile.shape == (32, 32) and set(np.unique(tile)) == {0, 1, 2, 3, 4}
    with pytest.raises(ValueError):
        knot.knot(24, 8)


@pytest.mark.parametrize("text", ["[paint]\ndots = 2", "[pant]\ndot = 2", "[edge]\ndirection = 'sideways'", "[paint]\ndot = 9"])
def test_bad_settings_are_explained(tmp_path, text):
    path = tmp_path / "bad.toml"
    path.write_text(text)
    with pytest.raises(ValueError):
        config.load(path)
