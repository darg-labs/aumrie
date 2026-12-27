# Changelog

All notable changes to aumrie are recorded here. The format follows
[Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/), and versions
follow [PEP 440](https://peps.python.org/pep-0440/). Every number quoted here
is listed in [`CLAIMS.md`](CLAIMS.md) with its receipt.

## [Unreleased]

### Added

`aumrie mqtt --remove` and the repeatable `--remove-item NAME` clear retained Home Assistant discovery configs with empty payloads, so a renamed or retired node stops leaving stale entities behind. Whole node removal also clears the retained status and inventory topics.
- A Home Assistant MQTT check in CI, run weekly, on demand, and on relevant
  pull requests against pinned Home Assistant and Mosquitto images. It asserts
  that the door event arrives and that entities become unavailable when the
  publisher stops (#49).

## [0.1.0.dev2] - 2026-12-24

A third development snapshot, adding MQTT and Home Assistant output. It is
still a pre-release: nothing has been evaluated against ground truth yet (see
"Known limitations" under 0.1.0.dev0).

### Added

- A documentation site at <https://darg-labs.github.io/aumrie/>: the README,
  guides, claims, roadmap and changelog, plus a Python API reference generated
  from the docstrings (MkDocs Material, `--strict`, deployed by `docs.yml`).
- `CITATION.cff` for the latest pre-release.
- A "More from Darg Labs" section at the end of the README.
- `aumrie mqtt` and `aumrie.mqtt` (extra `[mqtt]`, paho-mqtt 2.x): publish the
  live inventory (retained) and each take/put event to an MQTT broker, with
  Home Assistant MQTT discovery (a door `event` entity, total / distinct /
  expiring-soon sensors and one sensor per item), a last will for
  availability, and `--follow` to tail the event log. Tested against Eclipse
  Mosquitto in CI; checked once against a fresh Home Assistant 2026.12.3
  ([receipt](receipts/2026-12-24-mqtt-home-assistant/README.md)). Docs:
  [`docs/mqtt-home-assistant.md`](docs/mqtt-home-assistant.md); example:
  [`examples/mqtt-home-assistant/`](examples/mqtt-home-assistant).

## [0.1.0.dev1] - 2026-12-24

A second development snapshot. It is still a pre-release: nothing has been
evaluated against ground truth yet (see "Known limitations" under 0.1.0.dev0).

### Added

- `aumrie prompt`: prints the exact system and user prompt sent for a snapshot
  mode (`--mode auto|storage|dish`, `--currency`, `--no-grounding`, `--note`),
  or with `--json` the prompts together with the response schema, so a read
  can be reproduced or audited without running a model
  (#25; [#46](https://github.com/darg-labs/aumrie/pull/46), thanks @olaf6630).

### Changed

- Python 3.13 is tested in CI and listed in the package classifiers
  (#31; [#45](https://github.com/darg-labs/aumrie/pull/45), thanks @olaf6630).
  CI uses newer GitHub Actions (#20).

## [0.1.0.dev0] - 2026-12-22

The first tagged development snapshot of the rebuilt 2024 prototype. It is a
pre-release: nothing has been evaluated against ground truth yet (see
"Known limitations" below).

### Added

- **Snapshot mode**: one shelf photo in, a typed, schema-checked inventory out
  (shelf, item, quantity, shelf life, cost, an optional 0-1000 box per item),
  read by a local vision-language model through any OpenAI-compatible server
  (`aumrie snapshot`). Auto, storage and dish modes. `--fake` runs it end to
  end with a canned reply, with no model or network. `aumrie overlay` draws a
  snapshot's boxes on its photo.
- **Two-step auto mode** (default): a scene check under a small schema
  (`seen`, `kind`, `location`), then the storage or dish read with its own
  schema. The single-request read is kept (`--single-pass`,
  `SnapshotReader(two_step=False)`, `AUMRIE_AUTO_TWO_STEP=0`) and is the
  fallback when the scene reply cannot be parsed.
- **Constrained decoding with a recorded repair step**: the JSON schema for
  `response_format` is generated from the pydantic models; replies that still
  fail are repaired (code fences, `<think>` blocks, truncated JSON, the 2024
  YAML format, "7 days", "$3.50", 0-1 boxes) and every repair is recorded.
- **Take/put event log** (JSONL) and its application to an inventory, with
  warnings on mismatches (`aumrie inventory`).
- **Interaction path**: the 2024 take/put slicing state machine on COCO-17
  keypoints (`legacy=True` reproduces it exactly), skeleton tracking, a shared
  clip format, and pose, VLM and combined judgement rows so that the three
  can be compared on identical clips (`aumrie slice`, `slice-poses`, `judge`).
- **Evaluation-set manifest** format and validator (`aumrie manifest-check`)
  and the written protocol for a sealed door-interaction set:
  [`docs/eval-protocol.md`](docs/eval-protocol.md). No clips have been
  recorded yet.
- **Detection and annotation** as opt-in extras: open-vocabulary detection
  (OWLv2, Grounding DINO), SAM segmentation, the legacy LangSAM route, SSD
  (torchvision) and YOLO / YOLO-World (AGPL extra), sharpest-crop selection
  and YOLO label helpers.
- **Stable Diffusion in-painting augmenter** (GPU-only; `--allow-cpu` to
  override).
- **Flask web app**: photo upload, a feed over server-sent events, dish mode,
  a live inventory page and a JSON API, processed synchronously, in a thread
  or with Celery; local or S3-compatible storage.
- **The first receipt**: Qwen3.5-4B (Q4_K_M) in llama.cpp on a laptop CPU read
  three openly licensed sample photos. All 6 requests decoded under the
  schema, 61 of 62 item rows carried a box, and one snapshot took 171 to 545 s
  ([`receipts/2026-12-21-snapshot-qwen3.5-4b-cpu/`](receipts/2026-12-21-snapshot-qwen3.5-4b-cpu/README.md)).
  This is a smoke test, not an evaluation.
- **Receipt for the #7 fix**: auto mode re-run on the three sample photos with
  the same Qwen3.5-4B files, 4 CPU threads. Two-step auto now reads the fridge
  of cans as storage/fridge and the pantry as storage/pantry; the single-request
  route with the new schema was also right on all three, and the scene check
  costs 72 to 95 s per photo
  ([`receipts/2026-12-22-auto-two-step-qwen3.5-4b-cpu/`](receipts/2026-12-22-auto-two-step-qwen3.5-4b-cpu/README.md)).
  Three photos, the ones that showed the bug: not an evaluation.
- **A verified install recipe for the `[interaction]` pose extra** on a clean
  Ubuntu 22.04 / Python 3.10 CPU machine: [`docs/pose-path.md`](docs/pose-path.md)
  and [`receipts/2026-12-22-interaction-install-cpu/`](receipts/2026-12-22-interaction-install-cpu/README.md),
  with the full `pip freeze` and one slicing run (4.6 s per frame on CPU)
  ([#14](https://github.com/darg-labs/aumrie/issues/14)).
  The one-line extra install does not work. The extra now declares what the
  install needs: `torchvision`, `numpy<2` and `yapf<0.40.2`. The verified torch
  1.11.0 has known CVEs (see `SECURITY.md`).
- **A small labelled photo set and a benchmark of three small VLMs on CPU**
  ([#5](https://github.com/darg-labs/aumrie/issues/5)).
  - The set: [`data/snapset/`](data/snapset/README.md), 43 Commons photos
    (CC0, public domain, CC BY, CC BY-SA), each with its attribution.
  - The scorer: [`benchmarks/score_snapset.py`](benchmarks/score_snapset.py),
    item recall and precision with bootstrap intervals and a shuffled-label
    control.
  - The receipt:
    [`receipts/2026-12-22-snapset-small-vlms-cpu/`](receipts/2026-12-22-snapset-small-vlms-cpu/README.md).
    Item recall was 0.25 / 0.35 / 0.29 for Qwen3.5-0.8B / Gemma 4 E2B /
    Qwen3.5-2B, against about 0.05 by chance. Both Qwen models often looped to
    the token cap.
  - The labels were made by an AI with a single annotator and are unchecked.
    This is not the sealed set.
- CI: ruff and pytest on Python 3.10, 3.11 and 3.12 with the core and light
  extras, and a check that the heavy extras stay out of the core install.
- README banner and social preview card, `CLAIMS.md`, `ROADMAP.md`,
  contributing, security and code-of-conduct files.

### Fixed

- **Pantry read as a fridge**: `location` was optional in the decoding schema
  and was silently defaulted. It is now required in every decoding schema and
  asked for by the prompts; a reply that still omits it gets a recorded
  repair instead of a silent default
  ([#7](https://github.com/darg-labs/aumrie/issues/7)).
- **Packaged food read as a dish** in auto mode: fixed by the scene-first
  two-step read above, with schema descriptions for `kind`
  ([#7](https://github.com/darg-labs/aumrie/issues/7)). Regression tests replay
  the receipt's real replies through a fake model.

### Known limitations

- No human-checked ground truth, and no take/put, clip item-identification or
  inventory-correctness numbers. The only item-level numbers are for snapshot
  reads on `data/snapset/`, whose labels an AI made (single annotator); that set
  is small, public and not the sealed set.
- Take/put thresholds are the 2024 values tuned by eye on one door camera; the
  pose path's labels map NTU-120 classes to take/put as a placeholder.
- The VLM clip path has only run on test fixtures with a fake client.
- No deblurring code ([#18](https://github.com/darg-labs/aumrie/issues/18)).
- The heavy extras are import-safe but not exercised in CI. Their installs are
  not verified on a clean machine, except `[interaction]`.
- CPU latency is minutes per snapshot with a 4B model, and a median of 85 to
  159 s with 0.8B to 2B models on 4 threads; both Qwen models often loop to the
  token cap ([#5](https://github.com/darg-labs/aumrie/issues/5),
  [#41](https://github.com/darg-labs/aumrie/issues/41)).
- The pose path runs at about 4.6 s per frame on CPU and needs a multi-step
  install with torch 1.11 ([`docs/pose-path.md`](docs/pose-path.md)).
- The web app has no authentication; keep it on localhost.

[Unreleased]: https://github.com/darg-labs/aumrie/compare/v0.1.0.dev2...HEAD
[0.1.0.dev2]: https://github.com/darg-labs/aumrie/compare/v0.1.0.dev1...v0.1.0.dev2
[0.1.0.dev1]: https://github.com/darg-labs/aumrie/compare/v0.1.0.dev0...v0.1.0.dev1
[0.1.0.dev0]: https://github.com/darg-labs/aumrie/releases/tag/v0.1.0.dev0
