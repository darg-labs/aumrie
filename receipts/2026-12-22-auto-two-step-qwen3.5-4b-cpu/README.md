# Receipt: auto mode after the #7 fix, Qwen3.5-4B on CPU (2026-12-22)

A re-run of the auto-mode part of the
[2026-12-21 receipt](../2026-12-21-snapshot-qwen3.5-4b-cpu/README.md) after the fix
for [#7](https://github.com/darg-labs/aumrie/issues/7) (storage photos read as
dishes, pantries read as fridges). Same model files, same llama.cpp build, same
three photos. **It is not an evaluation.** Three photos, one run each, and they
are the same photos that showed the bug, so this shows the bug is gone on them,
not that auto mode is now reliable.

## What changed in the code

- `location` is now required in the decoding schema (it had a default, so the
  model could skip it, and in the 2026-12-21 run it skipped it in all six
  replies: every inventory became the default `fridge`). The storage and auto
  prompts now ask for it, and a reply that still omits it gets a recorded repair.
- Auto mode is two requests by default: a scene check (`seen`, `kind`,
  `location`) under its own small schema, then the storage or dish read. The
  single-request read is kept as `--single-pass`, and was re-run here too, with
  the new prompt and schema.

## Setup

| | |
|---|---|
| Model | Qwen3.5-4B (Apache-2.0), `ggml-org/Qwen3.5-4B-GGUF` @ `8d43d974efc48399cb58957ad49c8b26bf5a109c` |
| Weights | `Qwen3.5-4B-Q4_K_M.gguf` sha256 `217002fa8008ef4fc6d548353a3aebef055a96e6ff8e0e2c0953ef8254a89c14` |
| Projector | `mmproj-Qwen3.5-4B-Q8_0.gguf` sha256 `5a5ba634d46f9888599963bfc52194eadf099e1efdbee46d71957d911cf62654` |
| Runtime | llama.cpp `llama-server` release b13171 (`88405c1af`), CPU build |
| Hardware | Intel Core i9-12950HX laptop CPU, **4 threads** (`-t 4 -tb 4`, the 2026-12-21 run used 12), no GPU offload |
| Load | Shared machine; load average roughly 13 to 20 during the run (it included a mmcv build and a pose run), so times are pessimistic and noisy |
| Run window | 2026-12-22T09:11:26Z to 2026-12-22T09:43:20Z |
| aumrie | commit `0289ada` (the snapshot code is as in `3fbfc4a`, the #7 fix) |
| Images | the three files in [`data/samples/`](../../data/samples/SOURCES.md) |

```sh
llama-server -m Qwen3.5-4B-Q4_K_M.gguf --mmproj mmproj-Qwen3.5-4B-Q8_0.gguf \
  --host 127.0.0.1 --port 8095 -c 8192 -t 4 -tb 4 -ngl 0 --no-mmproj-offload \
  --alias qwen3.5-4b-q4_k_m

export AUMRIE_VLM_BASE_URL=http://127.0.0.1:8095/v1
export AUMRIE_VLM_EXTRA_BODY='{"chat_template_kwargs":{"enable_thinking":false}}'
R=receipts/2026-12-22-auto-two-step-qwen3.5-4b-cpu
IMGS="data/samples/fridge-open-door.jpg data/samples/pantry-shelf.jpg data/samples/fridge-cans.jpg"
aumrie snapshot $IMGS --out $R                              # auto, two-step (default)
aumrie snapshot $IMGS --single-pass --out $R/single-pass    # auto, one request
aumrie overlay data/samples/<image>.jpg $R/<stem>.snapshot.json --out $R/<stem>.overlay.jpg
```

Client defaults as before: `AUMRIE_VLM_MAX_TOKENS=2048`, image long side 1024,
temperature 0, GBP, grounding on. Every request used `response_format`
json_schema and llama.cpp accepted it.

## Results: kind and location

| Image | Truth (by eye) | 2026-12-21 auto | Two-step auto (scene check -> read) | Single-pass auto, new prompt and schema |
|---|---|---|---|---|
| `fridge-open-door.jpg` | storage / fridge | storage / fridge (default, never written) | storage / fridge | storage / fridge |
| `pantry-shelf.jpg` | storage / pantry | storage / **fridge** (default, never written) | storage / **pantry** | storage / **pantry** |
| `fridge-cans.jpg` | storage / fridge | **dish** "Canned Soda" | **storage** / fridge | **storage** / fridge |

In every new reply the model wrote `location` itself; no `location missing`
repair was needed. The scene check's own sentences:

- fridge-open-door: "An open refrigerator with shelves and door storage containing packaged food, drinks, and eggs."
- pantry-shelf: "A corner pantry shelf with packaged goods like Nutella, bread, and canned items."
- fridge-cans: "Three aluminum beverage cans are resting on a wire shelf."

**On these three photos the schema and prompt change alone was enough**: the
single-pass route got the same kinds and locations. The scene check is not
shown to be necessary by this receipt; it is kept as the default because it
gives the model a dedicated, cheap decision with the description written first,
and it records that decision. Whether it helps on other photos is unmeasured.

## Results: time, tokens, items

| Image | Route | Scene check (s, prompt/completion tokens) | Read (s, prompt/completion tokens) | Total (s) | Repairs | Rows (with bbox) | Files |
|---|---|---|---|---|---|---|---|
| `fridge-open-door.jpg` | two-step | 85, 991 / 44 | 333, 1088 / 1671 | 418 | 1 | 15 (15) | [raw read](fridge-open-door.raw.txt), [record](fridge-open-door.snapshot.json), [overlay](fridge-open-door.overlay.jpg) |
| `pantry-shelf.jpg` | two-step | 95, 991 / 44 | 376, 1088 / 1847 | 471 | 1 | 17 (17) | [raw read](pantry-shelf.raw.txt), [record](pantry-shelf.snapshot.json), [overlay](pantry-shelf.overlay.jpg) |
| `fridge-cans.jpg` | two-step | 72, 863 / 38 | 155, 960 / 371 | 227 | 1 | 3 (3) | [raw read](fridge-cans.raw.txt), [record](fridge-cans.snapshot.json), [overlay](fridge-cans.overlay.jpg) |
| `fridge-open-door.jpg` | single-pass | | 307, 1125 / 1262 | 307 | 0 | 12 (12) | [raw](single-pass/fridge-open-door.raw.txt), [record](single-pass/fridge-open-door.snapshot.json) |
| `pantry-shelf.jpg` | single-pass | | 395, 1125 / 2048 | 395 | 2 | 22 (21) | [raw](single-pass/pantry-shelf.raw.txt), [record](single-pass/pantry-shelf.snapshot.json) |
| `fridge-cans.jpg` | single-pass | | 94, 997 / 162 | 94 | 0 | 1 (1) | [raw](single-pass/fridge-cans.raw.txt), [record](single-pass/fridge-cans.snapshot.json) |

The scene check's raw text, time and usage are in each record's `steps` field.
The one repair on every two-step read is `inferred kind=storage` (the storage
schema has no required `kind`; bookkeeping, as in the earlier receipt).

The scene check costs 72 to 95 s on this CPU, almost all of it prompt
processing of the image (about 12 to 13 tokens/s with 4 threads); its answer is
about 40 tokens. The image is encoded again for the read, because the prompt
text comes before the image, so llama.cpp's prompt cache cannot reuse it.
That is a cost of the two-step route worth fixing separately.

## What is still wrong

Judged by eye; there is no ground truth.

- **Repeated rows remain** ([#8](https://github.com/darg-labs/aumrie/issues/8)):
  two-step fridge read: `yogurt`, `cheese` and `juice` three times each;
  pantry: `bread` five times, `cereal` four.
- **A repetition loop in the single-pass pantry read**: `bread` twenty times
  until the 2048-token cap, closed by the truncation repair.
- The two-step fridge read found the door shelf (eggs, milk, juice); the
  single-pass read did not. One run each, so this is an observation, not a
  difference.
- Shelf life and costs are the model's guesses and were not checked.

## Image licences

The `*.overlay.jpg` files are the sample photos with boxes drawn on them, so each
keeps its photo's licence ([`data/samples/SOURCES.md`](../../data/samples/SOURCES.md)).
The `fridge-open-door` and `pantry-shelf` overlays are from photos by Bretwa under
CC0 1.0. The `fridge-cans` overlays are adapted from "Cans of soda in a refrigerator"
by FutUndBeidl, licensed under [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/),
resized and with boxes added. Everything else here is Apache-2.0, like the code.
