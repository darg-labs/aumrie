# Receipt: installing `[interaction]` on a clean CPU machine (2026-12-22)

Checks that the legacy OpenMMLab pose stack installs and runs end to end on CPU
([#14](https://github.com/darg-labs/aumrie/issues/14)). The recipe that came out of
this run is [`docs/pose-path.md`](../../docs/pose-path.md). **This shows the
install and the pipeline mechanics work. It measures nothing about take/put
accuracy**: the video is not a fridge door, and the pose models were never
trained on fridge doors.

## Machine

| | |
|---|---|
| OS | Ubuntu 22.04.5 LTS, a fresh `docker.io/library/ubuntu:22.04` container (podman, `--cpus=4`) on a Linux 7.0 host |
| Python | 3.10.12 (Ubuntu's system `python3.10`), in a fresh venv made by uv 0.12.5 |
| Compiler | gcc 11.4.0 (Ubuntu 22.04 `build-essential`) |
| CPU | Intel Core i9-12950HX laptop CPU, container capped at 4 CPUs, no GPU; shared machine, host load average 13 to 20 |
| aumrie | the tree at commit `50c972b` plus the `[interaction]` pins first committed in `a8bb2f2`; re-run after `torch` and `yapf` were loosened to `torch>=1.5`, `yapf<0.40.2` (see section 2) |

## 1. Docs-literal install: fails

```sh
uv venv -p python3.10 && uv pip install -e ".[interaction,video]"
```

fails within 4 s: `mmcv-full==1.5.0` is an sdist whose `setup.py` imports
`pkg_resources`, which the isolated build environment's current setuptools no
longer has. Working round that one step at a time (all inside the same clean
container) turned up, in order: torch must be present at build time (no build
isolation); `Python.h` is missing (`python3.10-dev`); `chumpy` imports `pip` in
its `setup.py`; mmcv imports `torchvision`, which nobody declares; yapf 0.43
breaks `mmcv.Config` (`FormatCode() got an unexpected keyword argument
'verify'`); the GUI `opencv-python` wheel needs `libGL.so.1`.

## 2. Verified recipe: works

[`install-interaction.sh`](install-interaction.sh) was then run unchanged, from
start to finish, in a **second** fresh Ubuntu 22.04 container:

```sh
SUDO= bash install-interaction.sh     # run as root in the container, so no sudo
```

It exited 0 in 417 s wall time, including the apt packages and about 5.5 min
compiling mmcv-full's C++ ops (one file at a time; there is no ninja). Its final
check printed `mmcv 1.5.0 ops OK`: the compiled ops load, and `mmcv.Config`
works with yapf 0.40.1. The full `uv pip freeze` from that container is
[`pip-freeze.txt`](pip-freeze.txt). The key versions:

| Package | Version |
|---|---|
| torch / torchvision | 1.11.0+cpu / 0.12.0+cpu |
| mmcv-full / mmdet / mmpose | 1.5.0 (built with ops) / 2.23.0 / 0.24.0 |
| pyskl | `f2bf3a6b08e2e8dec744692d64efdb187fd6719a` |
| numpy / yapf / setuptools | 1.26.4 / 0.40.1 / 69.5.1 |
| chumpy / xtcocotools / decord | 0.70 / 1.14.3 / 0.6.0 |
| opencv-python, -headless, -contrib | 4.11.0.86 each (they share `cv2`) |

**Re-run after loosening the extra's pins.** The first version of this change
pinned `torch==1.11.0`, `torchvision==0.12.0` and `yapf==0.40.1` in
`pyproject.toml`. That was more than the install needs, so the extra now asks
only for `torch>=1.5`, `torchvision`, `numpy<2` and `yapf<0.40.2`; the script's
constraints file still pins the verified versions. The script was run again,
unchanged, in a third fresh Ubuntu 22.04 container against the loosened
`pyproject.toml`. It exited 0 in 352 s, printed `mmcv 1.5.0 ops OK`, and its
`uv pip freeze` was byte-identical to [`pip-freeze.txt`](pip-freeze.txt).
torch 1.11.0 has published CVEs; see [`SECURITY.md`](../../SECURITY.md).

## 3. One slicing run: works, slowly

Video: "Egg whites beating" by Fanny Schertzer,
[Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Egg_whites_beating.ogv),
[CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). 37.3 s, 640x360,
24 fps, 896 frames; sha256
`44201fa8c7eb4cd1fac5acf29b286477e97dbf9b32b106a06a7f142d98bf0a21`. It shows hands
whisking in a bowl, not a fridge door. The video, frames, keypoints and clips are
**not** committed; only the outputs below are.

Checkpoints (OpenMMLab public downloads, the defaults in
`aumrie/interaction/pose.py`), sha256:

| File | SHA-256 |
|---|---|
| `faster_rcnn_r50_fpn_1x_coco-person_20201216_175929-d022e227.pth` | `d022e22795c17ecd53915ea8231bac43dd7b62ae2b322f1d59bf5b66af217bf9` |
| `hrnet_w32_coco_256x192-c78dce93_20200708.pth` | `c78dce9314145e6fb162b091111a55df2c34bffbcd69399e9d766694bd3acdfb` |
| `posec3d/slowonly_r50_ntu120_xsub/joint.pth` | `26e5b5c88112cfd12287f92c6d21de9388de4b7d70636b0019fcfd7651e7d1fc` |

```sh
git clone https://github.com/kennymckormick/pyskl /pyskl && git -C /pyskl checkout f2bf3a6b08e2e8dec744692d64efdb187fd6719a
OMP_NUM_THREADS=4 aumrie slice egg-whites-beating.ogv --out slice-out --pyskl-root /pyskl
OMP_NUM_THREADS=4 aumrie judge slice-out/egg-whites-beating --pose --pyskl-root /pyskl --out judge.jsonl
```

(This run used the container from step 1 after the same steps by hand; the
installed versions match `pip-freeze.txt`.)

| Step | Result |
|---|---|
| `aumrie slice` (Faster R-CNN person detection + HRNet-W32 keypoints on every frame, then the slicer) | **4121 s wall for 896 frames, 4.6 s per frame**, about 3 cores busy. A person was found in 876 of 896 frames; mean keypoint score 0.22 (mostly hands in view). 2 segments: frames 5 to 767 (closed by exit) and 781 to 791 (end of video): [`slice/segments.json`](slice/segments.json), [`slice/clip-000.json`](slice/clip-000.json), [`slice/clip-001.json`](slice/clip-001.json) |
| `aumrie judge --pose` (PoseC3D, NTU-120 classes) | 38 s for both clips (about 19 s each, including model load). Labels "reading" and "hugging other person", both mapped to `unclear`: [`slice/judgements.jsonl`](slice/judgements.jsonl) |

The segments are not meaningful: the slicer used the default door zone of the
2024 camera, and the video is not a door. They only show that the pipeline
runs.

## What this tells us

- The pinned 2022 stack can still be installed on CPU, but only by the
  multi-step recipe; the one-line extra install does not work.
- **The pose path is far from real time on CPU.** 4.6 s per frame is about 110
  times slower than 24 fps. Most of it is Faster R-CNN, whose config resizes
  every frame to 1333x800. An always-on trigger needs a much lighter detector
  and pose model ([#15](https://github.com/darg-labs/aumrie/issues/15),
  [#17](https://github.com/darg-labs/aumrie/issues/17)).
