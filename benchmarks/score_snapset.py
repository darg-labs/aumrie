"""Score snapshot reads of data/snapset/ against its item labels.

    python benchmarks/score_snapset.py <run-dir> [--labels data/snapset/labels.json] [--json out]

<run-dir> holds the ``<id>.snapshot.json`` files that ``aumrie snapshot --out``
wrote (auto mode). An image with no snapshot file (the read failed validation)
counts as a read with no items and the wrong kind.

Item matching is deliberately simple and lenient: after
``aumrie.inventory.events.match_key`` (lower case, naive singular), a predicted
name matches a labelled item if it equals the label or one of its aliases, or if
either contains the other as whole words ("orange juice bottle" matches
"orange juice"). Names listed as ``uncertain`` in the labels are neither
required nor penalised. Counts are not scored.

Metrics, over storage images (micro-averaged, 95% bootstrap intervals over images):
  item recall    = labelled items found / labelled items
  item precision = predicted distinct names that match a label / predicted
                   distinct names (names matching only an `uncertain` entry
                   are left out)
A shuffled-label control scores each storage read against another image's labels
(200 seeded derangements) to give the chance level of the two item metrics.
Plus, over all images: kind accuracy and location accuracy (location over
storage images only), reads that needed no repair, rows with a box, wall time.
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
from collections import Counter
from pathlib import Path

from aumrie.inventory.events import match_key


def _words(s: str) -> list[str]:
    return match_key(s).split()


def _contains(a: list[str], b: list[str]) -> bool:
    n = len(b)
    return n > 0 and any(a[i : i + n] == b for i in range(len(a) - n + 1))


def names_match(pred: str, label_names: list[str]) -> bool:
    p = _words(pred)
    for name in label_names:
        q = _words(name)
        if p == q or _contains(p, q) or _contains(q, p):
            return True
    return False


def score_image(label: dict, rec: dict | None, cap: int = 2048) -> dict:
    snap = (rec or {}).get("snapshot") or {}
    inv = snap.get("inventory") or {}
    preds = []
    seen: set[str] = set()
    for shelf in inv.get("shelves", []):
        for it in shelf.get("items", []):
            k = match_key(it["name"])
            if k not in seen:
                seen.add(k)
                preds.append(it["name"])
    rows = [it for shelf in inv.get("shelves", []) for it in shelf.get("items", [])]
    items = label.get("items", [])
    found = sum(
        1
        for it in items
        if any(names_match(p, [it["name"], *it.get("aliases", [])]) for p in preds)
    )
    all_names = [n for it in items for n in (it["name"], *it.get("aliases", []))]
    uncertain = label.get("uncertain", [])
    scored = [p for p in preds if names_match(p, all_names) or not names_match(p, uncertain)]
    correct = sum(1 for p in scored if names_match(p, all_names))
    repairs = (rec or {}).get("repairs", [])
    # "inferred kind=..." only records that the storage/dish schema has no required
    # `kind`; it is bookkeeping, not a fix to the model's output.
    substantive = [r for r in repairs if not r.startswith("inferred kind=")]
    steps = (rec or {}).get("steps") or [{"usage": (rec or {}).get("usage")}]
    capped = any(((st.get("usage") or {}).get("completion_tokens") or 0) >= cap for st in steps)
    return {
        "id": label["id"],
        "kind_true": label["kind"],
        "kind_pred": snap.get("kind"),
        "location_true": label["location"],
        "location_pred": inv.get("location") if snap.get("kind") == "storage" else None,
        "labelled": len(items),
        "found": found,
        "predicted": len(scored),
        "correct": correct,
        "rows": len(rows),
        "rows_with_box": sum(1 for r in rows if r.get("bbox")),
        "valid": rec is not None,
        "repairs": len(repairs),
        "substantive_repairs": len(substantive),
        "hit_token_cap": capped,
        "elapsed_s": (rec or {}).get("elapsed_s"),
        "completion_tokens": ((rec or {}).get("usage") or {}).get("completion_tokens"),
        "routed_to": (rec or {}).get("routed_to"),
    }


def _ratio(rows, num, den):
    d = sum(r[den] for r in rows)
    return sum(r[num] for r in rows) / d if d else float("nan")


def _boot(rows, num, den, n=2000, seed=0):
    rng = random.Random(seed)
    vals = []
    for _ in range(n):
        sample = [rows[rng.randrange(len(rows))] for _ in rows]
        v = _ratio(sample, num, den)
        if v == v:
            vals.append(v)
    vals.sort()
    return vals[int(0.025 * len(vals))], vals[int(0.975 * len(vals)) - 1]


def summarise(per: list[dict]) -> dict:
    storage = [r for r in per if r["kind_true"] == "storage"]
    times = [r["elapsed_s"] for r in per if r["elapsed_s"] is not None]
    out = {
        "images": len(per),
        "storage_images": len(storage),
        "dish_images": len(per) - len(storage),
        "valid_reads": sum(r["valid"] for r in per),
        "reads_without_repair": sum(1 for r in per if r["valid"] and r["repairs"] == 0),
        "reads_without_substantive_repair": sum(
            1 for r in per if r["valid"] and r["substantive_repairs"] == 0
        ),
        "reads_hitting_token_cap": sum(1 for r in per if r["hit_token_cap"]),
        "location_confusions": dict(
            sorted(
                Counter(
                    f"{r['location_true']}->{r['location_pred']}"
                    for r in storage
                    if r["location_pred"] != r["location_true"]
                ).items()
            )
        ),
        "kind_correct": sum(1 for r in per if r["kind_pred"] == r["kind_true"]),
        "location_correct": sum(1 for r in storage if r["location_pred"] == r["location_true"]),
        "item_recall": _ratio(storage, "found", "labelled"),
        "item_recall_ci95": _boot(storage, "found", "labelled"),
        "item_precision": _ratio(storage, "correct", "predicted"),
        "item_precision_ci95": _boot(storage, "correct", "predicted"),
        "rows": sum(r["rows"] for r in per),
        "rows_with_box": sum(r["rows_with_box"] for r in per),
        "median_s": statistics.median(times) if times else None,
        "max_s": max(times) if times else None,
    }
    return out


def shuffled_control(labels: list[dict], recs: list[dict | None], n: int = 200, seed: int = 0):
    """Recall and precision when each storage read is scored against another image's labels.

    Averaged over ``n`` seeded derangements of the storage images. Generic names
    ("milk", "eggs", "bottle") score here too; this is the chance level a read must beat.
    """
    idx = [i for i, lab in enumerate(labels) if lab["kind"] == "storage"]
    rng = random.Random(seed)
    rec_vals, prec_vals = [], []
    for _ in range(n):
        perm = idx[:]
        while any(a == b for a, b in zip(idx, perm)):
            rng.shuffle(perm)
        rows = [score_image(labels[j], recs[i]) for i, j in zip(idx, perm)]
        rec_vals.append(_ratio(rows, "found", "labelled"))
        prec_vals.append(_ratio(rows, "correct", "predicted"))
    return statistics.mean(rec_vals), statistics.mean(prec_vals)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("--labels", default=str(Path(__file__).parents[1] / "data/snapset/labels.json"))
    ap.add_argument("--json", help="write per-image rows and the summary here")
    args = ap.parse_args(argv)
    labels = json.loads(Path(args.labels).read_text())
    run = Path(args.run_dir)
    recs = []
    for lab in labels:
        f = run / f"{lab['id']}.snapshot.json"
        recs.append(json.loads(f.read_text()) if f.exists() else None)
    per = [score_image(lab, rec) for lab, rec in zip(labels, recs)]
    summary = summarise(per)
    summary["item_recall_shuffled"], summary["item_precision_shuffled"] = shuffled_control(
        labels, recs
    )
    print(json.dumps(summary, indent=2))
    if args.json:
        Path(args.json).write_text(json.dumps({"summary": summary, "images": per}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
