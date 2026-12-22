# Claims

Every number or capability this repository states about model behaviour is
listed here, with the receipt that backs it. If it is not in this table, we do
not claim it. There are **no accuracy claims yet**: nothing has been evaluated
against ground truth (see "Where this is going" in the README).

| Claim | Evidence | Command | Commit | Hardware | Model (SHA-256) |
|---|---|---|---|---|---|
| Qwen3.5-4B (Q4_K_M) in llama.cpp, given the JSON schema generated from `aumrie.inventory.schema`, decoded all 6 requests (3 photos x auto and storage modes) under the schema constraint, with no fallback to unconstrained decoding; 5 replies parsed as they were and 1 needed the truncation repair below | [`receipts/2026-12-21-snapshot-qwen3.5-4b-cpu/`](receipts/2026-12-21-snapshot-qwen3.5-4b-cpu/README.md), `*.snapshot.json` field `structured` | `aumrie snapshot <images> [--mode storage] --out <dir>` | `8a107ea` | i9-12950HX laptop CPU, 12 threads, no GPU, shared machine | `Qwen3.5-4B-Q4_K_M.gguf` `217002fa8008ef4fc6d548353a3aebef055a96e6ff8e0e2c0953ef8254a89c14`, `mmproj-Qwen3.5-4B-Q8_0.gguf` `5a5ba634d46f9888599963bfc52194eadf099e1efdbee46d71957d911cf62654` |
| With grounding on, every returned item row carried a 0-1000 box except one row cut off by the token cap (61 of 62 rows) | same receipt, `*.snapshot.json` | same | `8a107ea` | same | same |
| One reply hit the 2048-token cap mid-object and was recovered by the repair step (`closed truncated JSON`) | same receipt, `pantry-shelf.storage.snapshot.json` field `repairs` | same, `--mode storage` | `8a107ea` | same | same |
| A snapshot of one 1024 px sample photo took 171 to 545 s wall time on this CPU (18 s for a cached-prompt repeat) | same receipt, results table | same | `8a107ea` | same, under load average 25 to 28 | same |
| After the #7 fix, auto mode (two-step: scene check, then read) gave the right kind and location on all 3 sample photos: fridge-cans storage/fridge (was dish), pantry-shelf storage/pantry (was fridge), fridge-open-door storage/fridge; every reply wrote `location` itself | [`receipts/2026-12-22-auto-two-step-qwen3.5-4b-cpu/`](receipts/2026-12-22-auto-two-step-qwen3.5-4b-cpu/README.md), `*.snapshot.json` fields `scene`, `snapshot` | `aumrie snapshot <images> --out <dir>` | `0289ada` | i9-12950HX laptop CPU, 4 threads, no GPU, shared machine (load 13-20) | `Qwen3.5-4B-Q4_K_M.gguf` `217002fa8008ef4fc6d548353a3aebef055a96e6ff8e0e2c0953ef8254a89c14`, `mmproj-Qwen3.5-4B-Q8_0.gguf` `5a5ba634d46f9888599963bfc52194eadf099e1efdbee46d71957d911cf62654` |
| The single-request auto route with the new prompt and schema also gave the right kind and location on the same 3 photos, so on these photos the scene check was not needed for correctness | same receipt, `single-pass/*.snapshot.json` | `aumrie snapshot <images> --single-pass --out <dir>` | `0289ada` | same | same |
| The scene check took 72 to 95 s per photo on 4 threads (38 to 44 completion tokens); a full two-step auto snapshot took 227 to 471 s, a single-pass one 94 to 395 s | same receipt, results tables and `steps` | as above | `0289ada` | same | same |

Observed failures (missed door shelf in auto mode, repeated rows, a pantry
called a fridge, cans read as a dish, a repetition loop) are listed in the
receipt READMEs. They are observations on three photos, not error rates. The 2026-12-22
rows are on the same three photos that showed the #7 bug, so they show the bug is gone
on those photos, not that auto mode is reliable in general.
