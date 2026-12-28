import json

import numpy as np
import pytest
from conftest import H, W, idle, reach

from aumrie.cli import main
from aumrie.interaction.clips import load_clip, poses_to_json
from aumrie.interaction.frames import extract_frames, write_video


def test_invalid_rotation_rejected_before_decoding(tmp_path):
    with pytest.raises(ValueError, match="rotate"):
        extract_frames(tmp_path / "missing.mp4", rotate=45)


def test_marked_corner_rotates_clockwise(tmp_path):
    pytest.importorskip("cv2")
    frame = np.zeros((48, 64, 3), dtype=np.uint8)
    frame[:16, :16, 0] = 255
    video = write_video([frame], tmp_path / "corner.mp4")
    default, _ = extract_frames(video, short_side=24)
    for angle, corner in [(0, (3, 3)), (90, (3, -4)), (180, (-4, -4)), (270, (-4, 3))]:
        frames, _ = extract_frames(video, short_side=24, rotate=angle)
        image = frames[0]
        assert image.shape[:2] == ((32, 24) if angle in (90, 270) else (24, 32))
        assert image[corner][0] > 200
        if angle == 0:
            np.testing.assert_array_equal(image, default[0])


def test_slice_records_rotation_and_upright_size(tmp_path):
    pytest.importorskip("cv2")
    poses = idle(10) + reach(30) + idle(15)
    path = tmp_path / "poses.json"
    path.write_text(json.dumps(poses_to_json(poses)))
    frame = np.zeros((64, 48, 3), dtype=np.uint8)
    video = write_video([frame] * len(poses), tmp_path / "door.mp4")
    out = tmp_path / "clips"
    args = ["slice", str(video), "--poses", str(path), "--out", str(out), "--rotate", "90"]
    assert main(args) == 0
    clip = load_clip(out / "door" / "door-000")
    assert (clip.rotate, clip.width, clip.height) == (90, W, H)
