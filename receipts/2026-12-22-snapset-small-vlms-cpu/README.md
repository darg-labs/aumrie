# Receipt: three small open VLMs read 43 labelled photos on CPU (2026-12-22)

Benchmarks three small open vision-language models in snapshot auto mode, on 4
CPU threads, against item lists for 43 openly licensed photos
([#5](https://github.com/darg-labs/aumrie/issues/5)).

**Read these limits before any number below:**

- **The labels were made by an AI assistant (Claude) looking at each image,
  with a single annotator. No human has checked them.** Item recall and
  precision are measured against those labels, so they are rough.
- **The set is small**: 38 storage photos with 174 labelled items, and 5 dish
  photos. The 95% intervals are wide.
- **It is not the sealed door-interaction set** from
  [`docs/eval-protocol.md`](../../docs/eval-protocol.md). The set is public, so
  later prompt or model choices can overfit it. It says nothing about take/put
  detection.
- One run per model and image. Times come from a shared machine.

The set, its licences and its labelling conventions are in
[`data/snapset/`](../../data/snapset/README.md).

## Setup

| | |
|---|---|
| Runtime | llama.cpp `llama-server` release b13171 (`88405c1af`), CPU build, `-t 4 -tb 4 -ngl 0 --no-mmproj-offload -c 8192` |
| Hardware | Intel Core i9-12950HX laptop CPU, 4 threads, no GPU; shared machine (host load average roughly 13 to 20) |
| aumrie | commit `a8bb2f2` (snapshot code as in `3fbfc4a`); auto mode, two-step (scene check, then the storage or dish read); `AUMRIE_VLM_MAX_TOKENS=2048`, image long side 1024, temperature 0, grounding on, thinking off |
| Run windows | Qwen3.5-0.8B 10:31:57Z to 11:26:13Z, Gemma 4 E2B 11:26:22Z to 12:28:51Z, Qwen3.5-2B 12:28:56Z to 14:29:37Z |

Models (GGUF weights from `unsloth`, at the revisions below; F16 projectors from
the same repositories). All three are Apache-2.0 per their model cards.

| Model | Repository @ revision | Weights (SHA-256) | Projector (SHA-256) |
|---|---|---|---|
| Qwen3.5-0.8B Q4_K_M | `unsloth/Qwen3.5-0.8B-GGUF` @ `6ab461498e2023f6e3c1baea90a8f0fe38ab64d0` | `Qwen3.5-0.8B-Q4_K_M.gguf` `bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517` | `mmproj-F16.gguf` `56e4c6cfe73b0c82e3e82bc518d7591997e61d81f723fc41a586f4fa69ea2453` |
| Qwen3.5-2B Q4_K_M | `unsloth/Qwen3.5-2B-GGUF` @ `f6d5376be1edb4d416d56da11e5397a961aca8ae` | `Qwen3.5-2B-Q4_K_M.gguf` `aaf42c8b7c3cab2bf3d69c355048d4a0ee9973d48f16c731c0520ee914699223` | `mmproj-F16.gguf` `7035e9cb8d7c6a9681d07eef9a364783e86ea4cd73faab2eabb4f43a101830c7` |
| Gemma 4 E2B-it Q4_K_M | `unsloth/gemma-4-E2B-it-GGUF` @ `0314792d7f1f7e229411f620751375812bb9faf2` | `gemma-4-E2B-it-Q4_K_M.gguf` `740185b21d22ceb83a11c3aa62ad5842ef32c70f6096d756bbee85a1e4ec34b8` | `mmproj-F16.gguf` `140be8d7849741f88c50757d529b84373ee8e27052cc2236855b537f4a8215fa` |

These are not the `ggml-org` files pinned in [`docs/local-vlm.md`](../../docs/local-vlm.md).
They were the ones already on the machine. Qwen3-VL-2B, SmolVLM2-500M and
Qwen3.5-4B were not run on this set.

```sh
llama-server -m <weights.gguf> --mmproj <mmproj-F16.gguf> --host 127.0.0.1 --port 8096 \
  -c 8192 -t 4 -tb 4 -ngl 0 --no-mmproj-offload --alias <model>
export AUMRIE_VLM_BASE_URL=http://127.0.0.1:8096/v1
export AUMRIE_VLM_EXTRA_BODY='{"chat_template_kwargs":{"enable_thinking":false}}'
for img in data/snapset/images/*.jpg; do aumrie snapshot "$img" --out $R/<model>; done
python benchmarks/score_snapset.py $R/<model> --json $R/<model>.scores.json
```

## Results

Item metrics are over the 38 storage photos, micro-averaged, with 95% bootstrap
intervals over images. "Shuffled" scores each read against another photo's
labels (200 seeded derangements); it is the chance level that generic names
like "milk" or "bottle" reach.

| | Qwen3.5-0.8B | Gemma 4 E2B | Qwen3.5-2B |
|---|---|---|---|
| Item recall | 0.25 (0.15 to 0.37) | **0.35** (0.27 to 0.44) | 0.29 (0.19 to 0.41) |
| Item recall, shuffled control | 0.06 | 0.05 | 0.04 |
| Item precision (distinct names) | 0.36 (0.21 to 0.52) | 0.38 (0.28 to 0.49) | **0.53** (0.41 to 0.63) |
| Item precision, shuffled control | 0.08 | 0.05 | 0.06 |
| Kind right (storage vs dish), of 43 | 42 | 43 | 43 |
| Location right, of 38 | 27 | 29 | 32 |
| Cold vs room temperature right, of 38 | 33 | 36 | 38 |
| Reads that hit the 2048-token cap, of 43 | **31** | 0 | 21 |
| Reads with no repair beyond `inferred kind`, of 43 | 12 | 43 | 22 |
| Item rows in total (rows with a box) | 1281 (0) | 246 (229) | 686 (134) |
| Median rows per storage photo | 38 | 7 | 20 |
| Wall time per photo, min / median / max (s) | 25 / 85 / 109 | 37 / 89 / 153 | 88 / 159 / 577 |
| Scene check, median (s) | 14 | 15 | 40 |

Per-photo rows are in `<model>.scores.json`. The raw replies and validated records
(with each step's raw text, time and tokens) are in `<model>/<id>.raw.txt` and
`<model>/<id>.snapshot.json`.

## What this shows

- **All three are well above the shuffled control, and none is good.** The
  best item recall is about a third of the labelled items, against labels that
  are themselves conservative.
- **Storage vs dish routing worked**: 128 of 129 reads, all 15 dish reads
  included. The one miss was Qwen3.5-0.8B calling `fridge-02` (a carp in a
  fridge) a dish. This is the #7 auto-mode route on photos it was not tuned on.
- **Location errors are mostly fridge vs freezer and pantry vs cupboard.** The
  labels' line between pantry (open shelving) and cupboard (cabinet) is itself
  fuzzy. On cold vs room temperature, Qwen3.5-2B got 38 of 38.
- **Qwen3.5-0.8B mostly loops.** 31 of 43 reads ran to the 2048-token cap,
  repeating rows (median 38 rows per photo), and it never gave a box. Its median
  time is low only because every read stops at the cap.
- **Qwen3.5-2B loops too** (21 of 43 reads hit the cap), and only 134 of its 686
  rows carry a box. Its precision is the best of the three.
- **Gemma 4 E2B gave short, clean replies**: no cap hits, and no repairs other
  than the bookkeeping one. It also gave the best recall and boxes on 229 of
  246 rows. Gemma is not trained on the Qwen-style 0-1000 grid, so **its boxes
  are unverified**; nobody has checked them against the photos.
- None of these is fast. A median of 85 to 159 s per photo on 4 threads is
  fine for an occasional snapshot, not for anything live.
- Repetition loops under constrained decoding are the main failure for both Qwen
  models ([#41](https://github.com/darg-labs/aumrie/issues/41)).
