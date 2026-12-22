# The pose path: installing the legacy `[interaction]` extra on CPU

The pose trigger (`aumrie slice`, `aumrie judge --pose`) runs person detection
(Faster R-CNN), top-down pose estimation (HRNet-W32) and PoseC3D from
[pyskl](https://github.com/kennymckormick/pyskl) on the 2022-era OpenMMLab 1.x
stack: mmcv-full 1.5.0, mmdet 2.23.0, mmpose 0.24.0. This page is the install
recipe verified on a clean machine ([#14](https://github.com/darg-labs/aumrie/issues/14)).
Receipt: [`receipts/2026-12-22-interaction-install-cpu/`](../receipts/2026-12-22-interaction-install-cpu/README.md).

## What does not work

`uv pip install -e ".[interaction,video]"` on its own, as the extras table
suggests, **fails** on a clean machine:

1. `mmcv-full==1.5.0` is an sdist whose `setup.py` imports `pkg_resources` and
   `torch` at build time. In an isolated build environment neither exists
   (current setuptools no longer ships `pkg_resources`), so the build stops
   with `ModuleNotFoundError: No module named 'pkg_resources'`.
2. With build isolation off, it then needs `Python.h` (`python3.10-dev`).
3. `chumpy==0.70` (pulled in by mmpose) imports `pip` in its `setup.py`, so it
   also needs build isolation off and `pip` in the venv.
4. Once built, `mmcv` imports `torchvision`, which nothing declares.
5. `yapf` 0.40.2 and later removed an argument mmcv 1.5's `Config` uses
   (`FormatCode(..., verify=True)`), so loading any config fails.
6. mmcv-full and pyskl pull in the GUI `opencv-python` wheel, which needs
   `libGL.so.1` even on a headless machine.

## Verified recipe (Ubuntu 22.04, Python 3.10, CPU)

The same script is committed as
[`install-interaction.sh`](../receipts/2026-12-22-interaction-install-cpu/install-interaction.sh).
Run it from the repository root:

```sh
sudo apt-get install -y python3.10 python3.10-venv python3.10-dev build-essential git \
  libgl1 libglib2.0-0
uv venv -p python3.10
cat > constraints.txt <<'EOF'
torch==1.11.0+cpu
torchvision==0.12.0+cpu
numpy<2
yapf==0.40.1
setuptools<70
EOF
CPU=https://download.pytorch.org/whl/cpu
uv pip install -c constraints.txt "setuptools<70" wheel "numpy<2" pip
uv pip install -c constraints.txt --index-url $CPU torch==1.11.0+cpu torchvision==0.12.0+cpu
MMCV_WITH_OPS=1 MAX_JOBS=4 uv pip install --no-build-isolation -c constraints.txt mmcv-full==1.5.0
uv pip install --no-build-isolation -c constraints.txt chumpy==0.70
uv pip install -c constraints.txt --extra-index-url $CPU --index-strategy unsafe-best-match \
  -e ".[interaction,video]"
```

The mmcv-full build compiles its C++ ops one file at a time (no ninja); it took
5.5 minutes on one core of the receipt machine.

Versions that worked (full `pip freeze` in the receipt):

| Package | Version |
|---|---|
| Python | 3.10.12 (Ubuntu 22.04 system Python) |
| torch / torchvision | 1.11.0+cpu / 0.12.0+cpu |
| mmcv-full | 1.5.0, built from source with ops, gcc 11.4 |
| mmdet / mmpose | 2.23.0 / 0.24.0 |
| pyskl | commit `f2bf3a6b08e2e8dec744692d64efdb187fd6719a` |
| numpy | 1.26.4 |
| yapf | 0.40.1 |
| opencv | 4.11.0.86 (`opencv-python`, `-headless` and `-contrib` all end up installed; they share the `cv2` module) |

Other torch versions are untested. mmcv-full 1.5.0 predates torch 1.12, and
torch 2.x is not expected to work with it.

**Security:** torch 1.11.0 has published vulnerabilities, including unsafe
deserialisation in `torch.load`. Load only the pinned OpenMMLab checkpoints (SHA-256
in the receipt), and never load an untrusted checkpoint. See
[`SECURITY.md`](../SECURITY.md).

## Running it

`aumrie slice` needs a pyskl checkout at the pinned commit for its configs and
label map. The checkpoints are OpenMMLab's public downloads, fetched on first
use into the torch hub cache.

```sh
git clone https://github.com/kennymckormick/pyskl && git -C pyskl checkout f2bf3a6b08e2e8dec744692d64efdb187fd6719a
.venv/bin/aumrie slice my-door-video.mp4 --out clips/ --pyskl-root pyskl --zone 0.1,0.2,0.6,0.9
```

The default door zone is the 2024 camera's (see the README); pass `--zone` for
your own camera.

## Speed

In the receipt, `aumrie slice` took **4.6 s per frame** on about three cores of a
laptop CPU (896 frames in 4121 s), mostly in Faster R-CNN, whose config resizes
every frame to 1333x800. PoseC3D on a finished clip took about 19 s. That is
fine for offline slicing of recorded video and far too slow for an always-on
trigger; a lighter CPU pose backend is
[#15](https://github.com/darg-labs/aumrie/issues/15).
