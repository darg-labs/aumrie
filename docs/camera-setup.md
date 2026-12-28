# Camera setup and interaction zone guide

The interaction slicer (`aumrie slice` / `aumrie slice-poses`) watches a person's
COCO-17 elbow and wrist keypoints crossing a normalised door zone. Because the
default `LegacyZone` thresholds were tuned by eye on a single rotated door
camera, mounting the camera carefully and specifying `--zone` for your own door
makes a large difference.

## Consent and privacy

Read [`SECURITY.md`](../SECURITY.md) before recording anything. **Never record
people who have not agreed.** Keep raw footage of people out of git, issues, and
pull requests — share only diagrams, synthetic keypoint files, or a photo of an
empty door if you need to illustrate a setup.

## Camera placement

- **Mount side-on to the door opening**, not directly overhead. A side-on angle
  keeps the person's wrists and elbows separated from the shelves and visible
  throughout the reach-in motion.
- **Keep the entire door frame in view** with a small margin around the handle
  and shelf edges so wrists stay inside `[0, 1]` normalised coordinates as they
  enter and leave.
- **Avoid strong backlighting** (such as pointing toward a window or bright
  kitchen fixture). Even, diffuse lighting helps both pose estimation and the
  later VLM clip/snapshot reads.
- **Use a fixed mount and orientation.** For a sideways or upside-down camera,
  pass `--rotate 90`, `--rotate 180` or `--rotate 270` to `aumrie slice`.
  This turns frames clockwise before resizing. Choose `--zone` and supply
  `--poses` in the resulting upright frame. The `rotate` field in `clip.json`
  records the angle in degrees, with zero as the default.

## Resolution and frame rate

- `aumrie slice` rescales frames with `rescale_size(size, short_side)` so the
  shorter dimension matches `--short-side` (default **`480`** pixels), keeping
  the aspect ratio. Recording at 480p–720p is sufficient and avoids wasted decode
  work on edge hardware.
- Keep the frame rate steady so frame-count thresholds (`enter_frames`,
  `exit_frames`, `tail_frames`) correspond to predictable durations. For
  example, at 30 fps `enter_frames=5` is ~0.17 s and `exit_frames=20` is ~0.67 s.

## Choosing `--zone`

By default, `SliceConfig` uses `LegacyZone`, which triggers when either wrist
satisfies `y > 0.4`, `x < 0.5`, or `y < 0.1` — a rule specific to the 2024
rotated camera. For any new door, pass an explicit normalised rectangle with
`--zone x0,y0,x1,y1` (`RectZone`):

- `(0, 0)` is the **top-left** corner of the frame and `(1, 1)` is the
  **bottom-right**.
- `x0,y0` is the top-left corner of the door opening; `x1,y1` is the
  bottom-right corner.
- A frame counts as in-zone when a visible wrist (keypoint score `>`
  `wrist_visible`) lies inside `[x0, x1] × [y0, y1]`.

`aumrie slice` needs the `[video]` extra to read `door.mp4`. For pose
estimation, follow the [pose backend setup](https://github.com/darg-labs/aumrie/blob/d3ddc241108454a5e3ac1ecbda7c0838a053a284/docs/pose-path.md)
for `[interaction]`, or pass `--poses poses.json` to use saved keypoints
for that video. `aumrie slice-poses` reads only the keypoints and needs
neither extra.

Example slicing a video or saved keypoints with a custom door rectangle:

```sh
aumrie slice door.mp4 --out clips --short-side 480 \
  --zone 0.25,0.15,0.75,0.85 --enter-frames 5 --exit-frames 20

aumrie slice-poses poses.json --width 640 --height 480 \
  --zone 0.25,0.15,0.75,0.85 --enter-frames 5 --exit-frames 20
```

## `SliceConfig` fields explained

All defaults come from `aumrie/interaction/slicing.py`:

| Field | Default | Meaning |
| --- | --- | --- |
| `wrist_visible` | `0.5` | Minimum COCO-17 keypoint score for a wrist to count as visible when checking the zone. |
| `hidden` | `0.3` | Score threshold below which both a wrist *and* its elbow count as hidden toward exiting an interaction. |
| `enter_frames` | `5` | Consecutive in-zone frames required above this count before an interaction segment starts. |
| `exit_frames` | `20` | Accumulated hidden-arm / no-person frames required above this count before closing an interaction segment. |
| `tail_frames` | `10` | Extra frames kept at the end of a segment so the hand leaving the door is included in the clip. |
| `zone` | `LegacyZone()` | Interaction zone (`LegacyZone` by default, or `RectZone(x0, y0, x1, y1)` via `--zone`). |
| `legacy` | `False` | When `True`, reproduces the 2024 prototype quirks exactly (entry counter never resets; exit check skipped when no person is detected). |

## Quick tuning loop

1. Record a short consented clip of opening the door, reaching in, and closing
   it (or use saved keypoints with `aumrie slice-poses`).
2. Start with `--zone` tightly covering the door opening and the defaults
   (`--enter-frames 5 --exit-frames 20`).
3. If passing walkers trigger false clips, narrow `--zone` away from the walkway
   or raise `--enter-frames`.
4. If one reach splits into two clips, raise `--exit-frames` so brief wrist
   occlusions do not end the segment early.
