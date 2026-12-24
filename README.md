<p align="center"><img src="docs/assets/banner.svg" alt="aumrie: kitchen and pantry perception with local open vision-language models, at an early, smoke-tested stage. A fridge door opens, a pose skeleton reaches in and takes the milk, and each item on the shelves gets a grounded box and label." width="100%"></p>

**aumrie is a test bed for current open vision-language models in a real physical space: a fridge or pantry door.**

[![CI](https://github.com/darg-labs/aumrie/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/darg-labs/aumrie/actions/workflows/ci.yml)
[![docs](https://github.com/darg-labs/aumrie/actions/workflows/docs.yml/badge.svg)](https://darg-labs.github.io/aumrie/)
[![Licence: Apache-2.0](https://img.shields.io/badge/licence-Apache--2.0-blue.svg?style=flat-square)](LICENSE)
[![Latest release](https://img.shields.io/github/v/release/darg-labs/aumrie?include_prereleases&sort=semver&style=flat-square)](https://github.com/darg-labs/aumrie/releases)
[![OpenSSF Scorecard](https://api.securityscorecards.dev/projects/github.com/darg-labs/aumrie/badge)](https://scorecard.dev/viewer/?uri=github.com/darg-labs/aumrie)
[![Python 3.10–3.13](https://img.shields.io/badge/python-3.10%E2%80%933.13-3776ab.svg?style=flat-square)](.github/workflows/ci.yml)

[Docs](https://darg-labs.github.io/aumrie/) ·
[Quickstart](#quickstart-snapshot-mode) ·
[Results](#what-has-actually-been-run) ·
[What doesn't work yet](#what-doesnt-work-yet) ·
[Roadmap](ROADMAP.md) ·
[Contributing](#contributing) ·
[Discussions](https://github.com/orgs/darg-labs/discussions)

**Integrations:** llama.cpp (`llama-server`) or any OpenAI-compatible VLM endpoint, with JSON-schema constrained output · [MQTT and Home Assistant](docs/mqtt-home-assistant.md) (take/put events and the live inventory, with MQTT discovery). **Contribute:** [perception engineer track](https://github.com/orgs/darg-labs/discussions/12) · [good first issues](https://github.com/darg-labs/aumrie/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22) · [all tracks](https://github.com/orgs/darg-labs/discussions/9)

*Aumrie* (Scots): a cupboard or pantry.

A camera watches the door. A cheap, always-on pose trigger spots each take or
put interaction. A local VLM identifies the item. A live inventory with
shelf-life estimates is kept from grounded, schema-checked output, on CPUs and
edge hardware where possible. A snapshot mode does the same from a single
photo: shelf photo in, structured inventory out, with a bounding box per item.

**At a glance**

- **What it is:** kitchen and pantry perception with local open VLMs: a pose
  trigger, a take/put slicer, a VLM item reader and a live inventory, plus a
  single-photo snapshot mode.
- **Who it is for:** people working on perception of human-object
  interaction, on CPUs and edge boxes, and on the grounded, labelled
  interaction data that robot manipulation learning needs.
- **What is measured:** CPU receipts for snapshot mode. Smoke tests on three
  sample photos, and item recall for three small VLMs on 43 photos whose labels
  an AI made (single annotator, unchecked). The pose path's install and speed
  on CPU are also measured. None of this is an evaluation against human-checked
  ground truth.
- **Honest limits:** a 2024 prototype being rebuilt. No accuracy numbers for
  take/put detection, clip item identification or inventory correctness. See
  [What doesn't work yet](#what-doesnt-work-yet).

> **Status: a 2024 prototype being rebuilt. Nothing has been evaluated against
> human-checked ground truth.** There are no accuracy numbers for take/put
> detection, clip item identification or inventory correctness. What has been
> measured is in [`CLAIMS.md`](CLAIMS.md), each with a receipt:
> - Qwen3.5-4B (Q4_K_M) on a laptop CPU decoded all 6 snapshot requests under
>   the JSON schema and took 171 to 545 s per photo
>   ([receipt](receipts/2026-12-21-snapshot-qwen3.5-4b-cpu/)).
> - After [#7](https://github.com/darg-labs/aumrie/issues/7), auto mode got
>   storage vs dish and the location right on those three photos
>   ([receipt](receipts/2026-12-22-auto-two-step-qwen3.5-4b-cpu/README.md)).
> - On 43 openly licensed photos, three small VLMs found 25 to 35% of the
>   labelled items. Those labels were made by an AI with a single annotator and
>   are unchecked ([receipt](receipts/2026-12-22-snapset-small-vlms-cpu/README.md)).

aumrie is a [Darg Labs](https://github.com/darg-labs) project. Darg Labs is an
open-research lab for physical and industrial AI, based in Scotland, UK.

## Quickstart (snapshot mode)

No GPU, no model and no network needed:

```sh
uv venv && uv pip install -e ".[app]"
.venv/bin/aumrie snapshot data/samples/fridge-open-door.jpg --fake --out /tmp/snap
.venv/bin/aumrie inventory --snapshot /tmp/snap/fridge-open-door.snapshot.json --events tests/fixtures/events.jsonl
```

`--fake` uses a canned reply (`aumrie/_fake.py`) so you can see the validated
schema and the event log end to end. To use a real local model, start
`llama-server` with Qwen3.5-4B as in [`docs/local-vlm.md`](docs/local-vlm.md) and drop `--fake`:

```sh
export AUMRIE_VLM_BASE_URL=http://127.0.0.1:8095/v1
export AUMRIE_VLM_EXTRA_BODY='{"chat_template_kwargs": {"enable_thinking": false}}'
.venv/bin/aumrie snapshot data/samples/fridge-open-door.jpg --out /tmp/snap
```

The web app (upload a photo, watch the feed update over server-sent events, dish mode):

```sh
AUMRIE_VLM_BASE_URL=http://127.0.0.1:8095/v1 .venv/bin/flask --app app run
```

## What has actually been run

One receipt, on CPU: Qwen3.5-4B (Q4_K_M) in llama.cpp, 12 threads on a shared
i9-12950HX laptop CPU, reading the three openly licensed sample photos in
`data/samples/`. See [`receipts/2026-12-21-snapshot-qwen3.5-4b-cpu/`](receipts/2026-12-21-snapshot-qwen3.5-4b-cpu/).
It shows the mechanics work: all six requests (three photos, auto and storage
modes) were decoded under the JSON schema, five parsed as they were, one hit the
token cap and was closed by the repair step, and 61 of 62 item rows carried a
box. It also shows how far there is to go: auto mode missed the fridge door,
called the pantry a fridge and read a fridge of cans as a dish, and one read
looped on "cereal" until it ran out of tokens. This is a smoke test, not an
evaluation; every quoted number is listed in [`CLAIMS.md`](CLAIMS.md).

Per-image results, wall times, token counts and the full list of what the model
got wrong are in the receipt's own README.

A second receipt, after the fix for the kind and location errors
([#7](https://github.com/darg-labs/aumrie/issues/7)), re-ran auto mode on the same
three photos with 4 threads: the fridge of cans is now read as storage in a
fridge, and the pantry as a pantry. The root cause was in the schema, not the
model: `location` had a default, so under constrained decoding the model never
wrote it and every inventory became a "fridge"; and the single-request auto
schema made the model commit to storage or dish before anything else. Auto mode
now runs a short scene check first (the single-request route is kept as
`--single-pass`). On these three photos the single-request route with the new
schema was also right, and the scene check costs 72 to 95 s per photo on this
CPU. Receipt: [`receipts/2026-12-22-auto-two-step-qwen3.5-4b-cpu/`](receipts/2026-12-22-auto-two-step-qwen3.5-4b-cpu/README.md).

A third receipt benchmarks three small open VLMs (Qwen3.5-0.8B, Gemma 4 E2B,
Qwen3.5-2B) on 4 CPU threads against item lists for 43 openly licensed photos
([`data/snapset/`](data/snapset/README.md), [#5](https://github.com/darg-labs/aumrie/issues/5)).
The best item recall was 0.35 (Gemma 4 E2B) and the best precision 0.53
(Qwen3.5-2B), against a shuffled-label chance level of about 0.05. Auto mode
routed 128 of 129 reads to the right kind. Both Qwen models often looped to the
token cap. The median time was 85 to 159 s per photo. **Those labels were made by
an AI assistant looking at the images, with a single annotator, and no human has
checked them. The set is small and public, and it is not the sealed
door-interaction set.**
Receipt: [`receipts/2026-12-22-snapset-small-vlms-cpu/`](receipts/2026-12-22-snapset-small-vlms-cpu/README.md).

## Why this is physical AI

- **Perception of human-object interaction in a real space.** The question isn't
  "what is in this image" but "what did that hand just take out, or put back".
  That needs body pose, timing and item identity together.
- **Local and on CPU.** The default VLM runs through llama.cpp on a CPU. The pose
  trigger is meant to run continuously on an edge box, and the VLM is only woken
  for a short clip.
- **Data that robots need.** Every interaction becomes a short clip with a
  take/put label, the item's name and a box on the evidence frame. Robot kitchen
  and retail manipulation learning (imitation learning, RL from demonstrations)
  needs exactly this kind of grounded, labelled human-object interaction data.

## Pipeline

```mermaid
flowchart LR
    CAM[Door camera] --> POSE["Pose trigger<br/>person detection + COCO keypoints<br/>(pyskl / OpenMMLab, CPU)"]
    POSE --> SLICE["Interaction slicer<br/>wrist enters / arm leaves<br/>aumrie.interaction.slicing"]
    SLICE --> CLIP[("Clip<br/>keyframes + pose.json")]
    CLIP --> PC3D["Pose path<br/>PoseC3D label"]
    CLIP --> VLMC["VLM path<br/>which item, take or put?<br/>JSON schema + bbox"]
    PC3D --> JUDGE["Judgements<br/>pose | vlm | combined"]
    VLMC --> JUDGE
    JUDGE --> EVENTS[(take/put event log)]
    PHOTO[Shelf photo] --> SNAP["Snapshot reader<br/>local VLM, constrained JSON,<br/>validate + repair, bbox per item"]
    SNAP --> INV[Inventory baseline]
    INV --> LIVE["Live inventory<br/>quantity, shelf life, cost"]
    EVENTS --> LIVE
```

The pose path and the VLM path read the same clip directory and write the same
`InteractionJudgement` rows. This lets pose-only, VLM-only and combined
take/put detection be compared on identical clips. Detection and annotation
have a modern open-vocabulary route (the VLM proposes names, OWLv2 or Grounding
DINO localises them, SAM segments them). The original 2024 route
(LangSAM + YOLO/SSD) is kept as a legacy option.

## What doesn't work yet

- **No evaluation against human-checked ground truth.** There are no take/put
  accuracy, clip item-identification or inventory-correctness numbers. The only
  item-level numbers are for snapshot reads on `data/snapset/`. Those labels were
  made by an AI with a single annotator, and the set is small and public.
  Nothing in this repo should be read as "it works" beyond the unit tests and
  the CPU receipts.
- **Take/put has never been measured.** The slicer thresholds are the 2024
  values tuned by eye on one rotated door camera. The default "in zone" rule is
  camera-specific (use `--zone` for your own door). The pose path's take/put
  label maps NTU-120 classes ("pickup", "drop", ...) to take/put as a
  placeholder. Those models were never trained on fridge doors.
- **The VLM clip path has not been run on real door footage**, only on test
  fixtures with a fake client.
- **Deblur is missing.** The 2024 pipeline listed a deblur step, but no
  deblurring code exists (one notebook cell is a commented-out stub that calls an
  external model). aumrie only *selects* the sharpest crop (Laplacian variance)
  ([#18](https://github.com/darg-labs/aumrie/issues/18)).
- **The detector's training data is not included.** The 2024 YOLO weights and
  the video dataset they were trained on are not in this repository, so the
  YOLO/SSD route needs your own data (the annotators produce it).
- **Stable Diffusion augmentation is GPU-only.** It refuses to run without CUDA
  unless you pass `--allow-cpu`.
- **The heavy extras are not exercised in CI.** The OpenMMLab pose backend,
  open-vocabulary detectors, SAM, LangSAM, SSD/YOLO and the augmenter are
  ported and import-safe, but CI installs only the core and light extras.
  `[interaction]` pins a 2022-era OpenMMLab stack (mmcv-full 1.5.0) that needs
  a matching torch and a source build. It does not install in one command; the
  recipe verified on a clean Ubuntu 22.04 / Python 3.10 CPU machine is
  [`docs/pose-path.md`](docs/pose-path.md). On that CPU the pose path ran at
  4.6 s per frame, far from real time
  ([receipt](receipts/2026-12-22-interaction-install-cpu/README.md)).
- **Snapshot quality is unmeasured and visibly imperfect.** See the receipt:
  missed door items, duplicates, a pantry labelled as a fridge, and cans read as
  a "dish" in auto mode. The last two are fixed on those photos (see the
  2026-12-22 receipt); duplicates and repetition loops remain. Shelf-life and
  cost figures are the model's guesses.
- **CPU latency is high.** One snapshot took roughly 3 to 9 minutes (171 to 545 s) on
  a shared laptop CPU with a 4B model; the slowest was a pantry read that looped
  until the 2048-token cap. That is tolerable for an occasional snapshot, not for
  live use. Smaller models are faster but still slow. On 4 threads, Qwen3.5-0.8B,
  Gemma 4 E2B and Qwen3.5-2B took a median 85 to 159 s per photo, against 227
  to 471 s for the 4B model on the 3 sample photos
  ([#5](https://github.com/darg-labs/aumrie/issues/5)).
- **Auto mode's choice of storage vs dish and of location is only checked on
  three photos.** After [#7](https://github.com/darg-labs/aumrie/issues/7) it
  got all three right, but those are the photos that showed the bug. Finding
  the door shelves is still unreliable
  ([#8](https://github.com/darg-labs/aumrie/issues/8)).
- **Constrained decoding does not stop repetition.** The JSON stays valid, but
  a model can still loop on one item until the token cap.
- **The web app has no authentication.** Keep it on localhost (see `SECURITY.md`).

## Where this is going

The Darg Labs quality bar is a **small sealed evaluation set**: door-interaction
clips recorded with consent, each labelled take / put / none, with the item, and
measured **on CPU**. The plan:

1. Write the data protocol (consent, licence, what is filmed) and record a first
   dev split and a sealed test split of door clips ([#1](https://github.com/darg-labs/aumrie/issues/1), [#2](https://github.com/darg-labs/aumrie/issues/2)).
   The protocol is written: [`docs/eval-protocol.md`](docs/eval-protocol.md)
   (what is recorded, consent and privacy, labels, sealed/dev split rules, the
   metrics and controls, and how to donate clips safely). No data has been
   collected yet.
2. Compare pose-only, VLM-only and combined take/put judgements on the same
   clips, with confidence intervals and latency per clip on CPU ([#3](https://github.com/darg-labs/aumrie/issues/3), [#4](https://github.com/darg-labs/aumrie/issues/4)).
3. Benchmark open-vocabulary detectors and small VLMs for item identification on
   CPU and an edge board ([#5](https://github.com/darg-labs/aumrie/issues/5), [#6](https://github.com/darg-labs/aumrie/issues/6), [#17](https://github.com/darg-labs/aumrie/issues/17)).
4. Only then put numbers in this README, each with a receipt and a CLAIMS row.

See [`ROADMAP.md`](ROADMAP.md) for the tickets.

## Repository map

<details>
<summary>Every module and folder, and what it does</summary>

| Path | What it is |
|---|---|
| `aumrie/inventory/schema.py` | Typed inventory: shelf, item, quantity, shelf life (days), cost (amount + ISO currency), optional 0-1000 `bbox`. The JSON schema for constrained decoding is generated from these models. |
| `aumrie/inventory/snapshot.py` | Snapshot reader (photo to `Snapshot`), prompts for auto / storage / dish modes |
| `aumrie/inventory/repair.py` | Validate-and-repair fallback: fences, `<think>`, truncated JSON, the 2024 free-form YAML, "7 days", "$3.50", 0-1 boxes |
| `aumrie/inventory/events.py` | Take/put event log (JSONL) and its application to an inventory, with warnings for mismatches |
| `aumrie/vlm/client.py` | Provider-agnostic OpenAI-compatible client (`AUMRIE_VLM_BASE_URL`, `_API_KEY`, `_MODEL`), `response_format` json_schema with fallback, plus `FakeVLMClient` |
| `aumrie/interaction/slicing.py` | Take/put slicing state machine on COCO-17 keypoints (2024 logic; `legacy=True` reproduces it exactly) |
| `aumrie/interaction/tracking.py`, `frames.py`, `pose.py` | Skeleton tracking, frame I/O and the lazy pyskl/mmdet/mmpose backend (OpenMMLab-derived) |
| `aumrie/interaction/clips.py`, `judgement.py`, `vlm_clip.py`, `pipeline.py` | Shared clip format, judgement rows (pose / vlm / combined), the VLM clip reader, orchestration |
| `aumrie/interaction/manifest.py` | Evaluation-set manifest format and validator (`aumrie manifest-check`), per [`docs/eval-protocol.md`](docs/eval-protocol.md) |
| `aumrie/detect/` | Open-vocabulary detection (OWLv2, Grounding DINO), SSD (torchvision), YOLO / YOLO-World (Ultralytics, AGPL extra), sharpest-crop selection, YOLO label helpers |
| `aumrie/annotate/` | Auto-labelling: `openvocab` (VLM, then detector, then SAM) and `langsam` (legacy 2024 LangSAM + IoU propagation) |
| `aumrie/augment/inpaint.py` | Stable Diffusion in-painting augmenter (GPU-only) |
| `aumrie/mqtt.py` | MQTT output: live inventory and take/put events, Home Assistant discovery ([docs](docs/mqtt-home-assistant.md)) |
| `aumrie/cli.py` | `aumrie snapshot / schema / prompt / repair / inventory / mqtt / slice / slice-poses / judge / annotate / detect / augment` |
| `app/` | Flask app: upload, sync/thread/Celery processing, SSE feed, dish mode, live inventory page and JSON API; local or S3-compatible storage |
| `notebooks/` | The three 2024 notebooks, outputs stripped and credentials removed. Kept for provenance only. |
| `data/samples/` | Three CC0 / CC BY photos and [`SOURCES.md`](data/samples/SOURCES.md) |
| `data/snapset/` | 43 openly licensed photos with item labels made by an AI (single annotator, unchecked), for snapshot benchmarks; attribution in its [`README.md`](data/snapset/README.md) |
| `benchmarks/score_snapset.py` | Scores snapshot reads against `data/snapset/` (item recall and precision, bootstrap intervals, shuffled-label control) |
| `examples/mqtt-home-assistant/` | End-to-end MQTT + Home Assistant run with Docker, and example automations |
| `receipts/` | Raw model outputs plus validated results for every number we quote |
| `tests/` | Schema, repair, events, slicing on synthetic pose tracks, VLM client (mocked HTTP), clip path, app routes, CLI |

</details>

## Extras and licences

aumrie itself is Apache-2.0. The core install pulls in only permissively
licensed pure-Python or wheel packages. Everything heavy is an opt-in extra:

| Extra | Pulls in | Licence notes |
|---|---|---|
| core | pydantic, httpx, PyYAML, numpy, scipy, Pillow | MIT / BSD / HPND |
| `app` | Flask | BSD-3-Clause |
| `queue` | Celery, redis-py (async mode, as in 2024) | BSD-3-Clause, MIT |
| `s3` | boto3 (any S3-compatible store) | Apache-2.0 |
| `video` | opencv-python-headless | Apache-2.0 |
| `mqtt` | paho-mqtt 2.x (`aumrie mqtt`, Home Assistant discovery) | EPL-2.0 / EDL-1.0 (BSD-3-Clause) dual licence |
| `interaction` | pyskl (pinned commit), mmcv-full 1.5.0, mmdet 2.23.0, mmpose 0.24.0, torch | Apache-2.0 (OpenMMLab), BSD-3 (torch). Legacy stack, and mmcv-full builds from source. Checkpoints are OpenMMLab's public downloads. |
| `annotate` | torch, transformers; OWLv2, Grounding DINO tiny and SAM ViT-B weights (pinned revisions) | Apache-2.0 code and weights |
| `annotate-legacy` | lang-sam (pinned commit) | Apache-2.0 |
| `augment` | diffusers, transformers, accelerate; Stable Diffusion in-painting weights | Code Apache-2.0. **Weights CreativeML OpenRAIL-M**, which has use-based restrictions. **GPU-only.** |
| `detect-ssd` | torchvision SSDlite320-MobileNetV3 | BSD-3-Clause. The non-AGPL detector. |
| `detect-yolo` | Ultralytics (YOLOv8 / YOLO-World) | **AGPL-3.0.** If you install this extra and distribute the result or serve it over a network, AGPL obligations apply to that combined work. The core package never imports it. |

VLMs are not dependencies; you run them in your own server. Models named in
the docs, with pinned revisions, SHA-256 and licences, are listed in
[`docs/local-vlm.md`](docs/local-vlm.md). The default is Qwen3.5-4B (Apache-2.0).

## Contributing

Contributions are welcome. Start with [`CONTRIBUTING.md`](CONTRIBUTING.md) (it
covers setup in three commands, the quality bar, and how to claim an issue).
Then pick from:

- [`ROADMAP.md`](ROADMAP.md): Now / Next / Later
- [Good first issues](https://github.com/darg-labs/aumrie/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22)
- [The Darg Labs roadmap board](https://github.com/orgs/darg-labs/projects/1)
- [The contributor track threads](https://github.com/orgs/darg-labs/discussions/9)
- [Darg Labs Discussions](https://github.com/orgs/darg-labs/discussions), for questions and ideas

## Acknowledgements

aumrie is a rebuild of a 2024 prototype. That prototype was built on a fork of
[pyskl](https://github.com/kennymckormick/pyskl) by OpenMMLab (Apache-2.0), whose
skeleton demo, tracking and recogniser code the interaction module derives
from. The derived files keep the OpenMMLab copyright notice. The SAM helpers in
the archived annotation notebook were adapted from the Hugging Face
Transformers-Tutorials PerSAM notebook (MIT), and the augmenter notebook from
the diffusers in-painting example (Apache-2.0). See [`NOTICE`](NOTICE).

## Licence

Apache-2.0. See [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE). Copyright the Darg Labs contributors.

The receipts under [`receipts/`](receipts) are Apache-2.0 too, except the overlay
images, which are the sample photos with boxes drawn on them and keep each photo's
licence (CC0 1.0 or CC BY 2.0, with attribution, in
[`data/samples/SOURCES.md`](data/samples/SOURCES.md)). No model weights are
distributed here; models are downloaded under their own licences.

## More from Darg Labs

- [graith](https://github.com/darg-labs/graith) ([docs](https://darg-labs.github.io/graith/)): packages for robot skills: a policy, its safety envelope and its evaluation receipts in one bundle.
- [ettle](https://github.com/darg-labs/ettle) ([docs](https://darg-labs.github.io/ettle/)): the project and system-integration hub for robotics programmes (CLI + MCP).
- [worldir](https://github.com/darg-labs/worldir) ([docs](https://darg-labs.github.io/worldir/)): compiles CAD (STEP) into a typed engineering IR that robots and AI agents can reason about.
- [haud](https://github.com/darg-labs/haud) ([docs](https://darg-labs.github.io/haud/)): a safety shield for robot policies: answer-set rules checked before every action.
- Questions, ideas and show-and-tell: [Darg Labs discussions](https://github.com/orgs/darg-labs/discussions)

---

<sub>A Darg Labs project · Scotland, UK · <a href="https://github.com/darg-labs">github.com/darg-labs</a></sub>
