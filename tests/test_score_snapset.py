"""The snapshot benchmark scorer (benchmarks/score_snapset.py) on hand-made records."""

import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "score_snapset", Path(__file__).parents[1] / "benchmarks" / "score_snapset.py"
)
score = importlib.util.module_from_spec(spec)
spec.loader.exec_module(score)

LABEL = {
    "id": "fridge-x",
    "kind": "storage",
    "location": "fridge",
    "items": [
        {"name": "orange juice", "aliases": ["juice"]},
        {"name": "eggs", "aliases": []},
        {"name": "yoghurt", "aliases": ["yogurt"]},
    ],
    "uncertain": ["jar"],
}


def rec(names, kind="storage", location="fridge", repairs=()):
    items = [{"name": n, "bbox": {"x0": 0, "y0": 0, "x1": 1, "y1": 1}} for n in names]
    return {
        "snapshot": {
            "kind": kind,
            "inventory": {"location": location, "shelves": [{"items": items}]},
        },
        "repairs": list(repairs),
        "elapsed_s": 10.0,
    }


def test_names_match_is_lenient_but_wordwise():
    assert score.names_match("Orange Juice Bottle", ["orange juice"])
    assert score.names_match("egg", ["eggs"])
    assert not score.names_match("eggplant", ["egg"])


def test_score_image_recall_precision_and_uncertain():
    r = score.score_image(LABEL, rec(["juice bottle", "Eggs", "eggs", "pickle jar", "ham"]))
    # found: juice (alias), eggs; missed: yoghurt. Predicted distinct: juice bottle, eggs,
    # ham (pickle jar matches only `uncertain`, so it is left out); correct: 2.
    assert (r["labelled"], r["found"]) == (3, 2)
    assert (r["predicted"], r["correct"]) == (3, 2)
    assert r["kind_pred"] == "storage" and r["location_pred"] == "fridge"


def test_failed_read_and_dish_misroute_count_against():
    missing = score.score_image(LABEL, None)
    dish = score.score_image(LABEL, {"snapshot": {"kind": "dish", "dish": {"name": "x"}}})
    for r in (missing, dish):
        assert r["found"] == 0 and r["predicted"] == 0 and r["kind_pred"] != "storage"
    s = score.summarise([missing, dish, score.score_image(LABEL, rec(["eggs"]))])
    assert s["kind_correct"] == 1 and s["valid_reads"] == 2 and s["item_recall"] == 1 / 9


def test_shuffled_control_scores_reads_against_other_labels():
    other = {**LABEL, "id": "fridge-y", "items": [{"name": "beer", "aliases": []}]}
    labels = [LABEL, other]
    recs = [rec(["eggs", "juice"]), rec(["beer"])]
    recall, precision = score.shuffled_control(labels, recs, n=5)
    # swapped: read 1 ("eggs", "juice") vs beer label, read 2 ("beer") vs LABEL: nothing matches
    assert recall == 0 and precision == 0
