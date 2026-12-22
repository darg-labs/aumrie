#!/usr/bin/env bash
# Install aumrie[interaction,video] (the legacy OpenMMLab pose stack) on a clean
# Ubuntu 22.04 machine with Python 3.10, CPU only. Verified 2026-12-22; see
# receipts/2026-12-22-interaction-install-cpu/. Run from the repository root.
set -euo pipefail

# 1. System packages: a compiler and Python headers (mmcv-full builds from
#    source), and libGL/glib, which the GUI opencv-python wheel pulled in by
#    mmcv-full and pyskl needs even for headless use.
SUDO=${SUDO-sudo}  # set SUDO= when already root, e.g. in a container
$SUDO apt-get update
$SUDO apt-get install -y python3.10 python3.10-venv python3.10-dev build-essential git \
  libgl1 libglib2.0-0

# 2. A fresh venv. uv is used here as in the README; plain pip works the same way.
uv venv -p python3.10
cat > /tmp/aumrie-interaction-constraints.txt <<'C'
torch==1.11.0+cpu
torchvision==0.12.0+cpu
numpy<2
yapf==0.40.1
setuptools<70
C
C=/tmp/aumrie-interaction-constraints.txt
CPU=https://download.pytorch.org/whl/cpu

# 3. Build tools and CPU torch first: mmcv-full's setup.py imports torch and
#    pkg_resources at build time, so it cannot build in an isolated env.
uv pip install -c "$C" "setuptools<70" wheel "numpy<2" pip
uv pip install -c "$C" --index-url "$CPU" torch==1.11.0+cpu torchvision==0.12.0+cpu

# 4. The two packages whose setup.py needs the venv itself (no build isolation):
#    mmcv-full (compiles its C++ ops, about 5 min on 1 core) and chumpy (imports pip).
MMCV_WITH_OPS=1 MAX_JOBS=4 uv pip install --no-build-isolation -c "$C" mmcv-full==1.5.0
uv pip install --no-build-isolation -c "$C" chumpy==0.70

# 5. Everything else, normally.
uv pip install -c "$C" --extra-index-url "$CPU" --index-strategy unsafe-best-match \
  -e ".[interaction,video]"

# 6. Check: compiled ops load and mmcv's Config works with this yapf.
.venv/bin/python -c "import mmcv, mmdet, mmpose, pyskl; from mmcv.ops import nms, RoIAlign; \
import tempfile; p = tempfile.mktemp(suffix='.py'); open(p, 'w').write('a = 1\n'); \
mmcv.Config.fromfile(p).pretty_text; print('mmcv', mmcv.__version__, 'ops OK')"
