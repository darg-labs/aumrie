"""Auto-mode routing (issue #7): storage photos read as dishes, pantries read as fridges.

The replies in ``fixtures/receipt_2026-12-21/`` are the real Qwen3.5-4B outputs from
``receipts/2026-12-21-snapshot-qwen3.5-4b-cpu`` that showed both bugs. The images are
synthetic and drawn per test; the fake VLM below does not look at pixels. It answers
the way the receipt's model did for each request shape, so these tests pin down the
routing and bookkeeping, not model quality.
"""

import json

import pytest
from PIL import Image, ImageDraw

from aumrie.cli import main
from aumrie.inventory import (
    SceneCheck,
    SnapshotReader,
    build_prompt,
    build_scene_prompt,
    parse_scene,
    parse_snapshot,
    scene_json_schema,
    snapshot_json_schema,
)
from aumrie.vlm import FakeVLMClient, VLMReply

RECEIPT = "receipt_2026-12-21"


@pytest.fixture
def receipt(fixtures):
    def read(name: str) -> str:
        return (fixtures / RECEIPT / f"{name}.raw.txt").read_text()

    return read


def _draw(path, kind):
    """Tiny synthetic stand-ins for the three sample photos (never sent to a real model)."""
    im = Image.new("RGB", (96, 72), (235, 240, 245) if kind != "pantry" else (180, 140, 100))
    d = ImageDraw.Draw(im)
    if kind == "cans":
        for x in (10, 40, 70):
            d.rectangle((x, 20, x + 16, 50), fill=(200, 30, 30))
    elif kind == "pantry":
        for y in (24, 48):
            d.line((0, y, 96, y), fill=(90, 60, 30), width=3)
    else:  # a plate of food
        d.ellipse((18, 8, 78, 64), fill=(250, 250, 250), outline=(120, 120, 120))
        d.ellipse((34, 22, 62, 50), fill=(160, 90, 40))
    im.save(path)
    return str(path)


def _schema_title(schema):
    return (schema or {}).get("title")


class ReceiptLikeVLM(FakeVLMClient):
    """Answers each request shape the way the 2026-12-21 receipt's model did.

    ``scene`` is what the scene check returns; ``single`` is the reply to the old
    single-request auto schema; ``storage``/``dish`` are the replies to the
    mode-specific schemas.
    """

    def __init__(self, scene=None, single=None, storage=None, dish=None):
        def answer(prompt, images, schema):
            title = _schema_title(schema)
            if title == "SceneCheck":
                return scene if isinstance(scene, str) else json.dumps(scene)
            return {"Snapshot": single, "StorageSnapshot": storage, "DishSnapshot": dish}[title]

        super().__init__(answer)

    def titles(self):
        return [_schema_title(c["schema"]) for c in self.calls]


# --------------------------------------------------------------------------- root cause 1


@pytest.mark.parametrize("mode", ["auto", "storage"])
@pytest.mark.parametrize("grounding", [True, False])
def test_decoding_schema_requires_location(mode, grounding):
    """With a default, `location` was optional, and the model never wrote it."""
    inv = snapshot_json_schema(mode, grounding=grounding)["$defs"]["Inventory"]
    assert "location" in inv["required"]
    assert set(inv["properties"]["location"]["enum"]) == {
        "fridge",
        "freezer",
        "pantry",
        "cupboard",
        "other",
    }
    assert "no fridge features" in inv["properties"]["location"]["description"]


def test_receipt_reply_without_location_is_recorded_not_silent(receipt):
    res = parse_snapshot(receipt("pantry-shelf.auto"))
    assert res.snapshot.inventory.location == "fridge"  # the old default, still loadable...
    assert any("location missing -> fridge (default" in r for r in res.repairs)  # ...but flagged


def test_reply_with_location_needs_no_location_note():
    text = json.dumps({"kind": "storage", "inventory": {"location": "pantry", "shelves": []}})
    res = parse_snapshot(text)
    assert res.snapshot.inventory.location == "pantry" and res.repairs == []


def test_storage_and_auto_prompts_ask_for_location():
    for mode in ("auto", "storage"):
        assert "inventory.location" in build_prompt(mode)
    assert "inventory.location" not in build_prompt("dish")
    assert "set inventory.location='pantry'" in build_prompt("storage", location="pantry")
    assert "first look" not in build_prompt("storage")


# --------------------------------------------------------------------------- root cause 2


def test_scene_schema_describes_before_it_decides():
    schema = scene_json_schema()
    assert list(schema["properties"]) == ["seen", "kind", "location"]
    assert set(schema["required"]) == {"seen", "kind", "location"}
    assert "packaged goods" in schema["properties"]["kind"]["description"]
    prompt = build_scene_prompt()
    assert "even if every item is the same product" in prompt


def test_cans_in_fridge_are_routed_to_storage(tmp_path, receipt):
    img = _draw(tmp_path / "cans.jpg", "cans")
    vlm = ReceiptLikeVLM(
        scene={
            "seen": "three soda cans on fridge shelves",
            "kind": "storage",
            "location": "fridge",
        },
        single=receipt("fridge-cans.auto"),  # the receipt's "Canned Soda" dish
        storage=receipt("fridge-cans.storage"),
    )
    rec = SnapshotReader(vlm).read(img)
    assert vlm.titles() == ["SceneCheck", "StorageSnapshot"]  # never the single auto schema
    assert rec.snapshot.kind == "storage" and rec.snapshot.dish is None
    assert rec.snapshot.inventory.location == "fridge"
    assert rec.mode == "auto" and rec.routed_to == "storage"
    assert rec.scene == SceneCheck(
        seen="three soda cans on fridge shelves", kind="storage", location="fridge"
    )
    assert [s["step"] for s in rec.steps] == ["scene", "storage"]
    assert rec.raw_text == receipt("fridge-cans.storage")


def test_single_pass_route_is_still_available(tmp_path, receipt):
    """The old route is kept (and still shows the receipt's mistake with this reply)."""
    img = _draw(tmp_path / "cans.jpg", "cans")
    vlm = ReceiptLikeVLM(single=receipt("fridge-cans.auto"))
    rec = SnapshotReader(vlm, two_step=False).read(img)
    assert vlm.titles() == ["Snapshot"]
    assert rec.snapshot.kind == "dish" and rec.routed_to == "auto" and rec.scene is None


def test_pantry_gets_the_scene_location(tmp_path, receipt):
    img = _draw(tmp_path / "pantry.jpg", "pantry")
    vlm = ReceiptLikeVLM(
        scene={
            "seen": "open kitchen shelves with bread and jars",
            "kind": "storage",
            "location": "pantry",
        },
        storage=receipt("pantry-shelf.auto"),  # a reply with no `location`, as in the receipt
    )
    rec = SnapshotReader(vlm).read(img)
    assert rec.snapshot.inventory.location == "pantry"
    assert "set inventory.location='pantry'" in vlm.calls[1]["prompt"]
    assert any("-> pantry (from scene check)" in r for r in rec.repairs)
    assert any("location missing" in r for r in rec.repairs)


def test_scene_location_wins_over_a_disagreeing_read(tmp_path):
    img = _draw(tmp_path / "pantry.jpg", "pantry")
    vlm = ReceiptLikeVLM(
        scene={"seen": "cupboard shelves", "kind": "storage", "location": "cupboard"},
        storage=json.dumps({"inventory": {"location": "fridge", "shelves": []}}),
    )
    rec = SnapshotReader(vlm).read(img)
    assert rec.snapshot.inventory.location == "cupboard"
    assert "location fridge -> cupboard (from scene check)" in rec.repairs


def test_dish_is_routed_to_dish_schema(tmp_path, fixtures):
    img = _draw(tmp_path / "plate.jpg", "dish")
    vlm = ReceiptLikeVLM(
        scene={"seen": "a plate of pasta", "kind": "dish", "location": "other"},
        dish=(fixtures / "dish_reply.yaml").read_text(),
    )
    rec = SnapshotReader(vlm).read(img)
    assert vlm.titles() == ["SceneCheck", "DishSnapshot"]
    assert rec.snapshot.kind == "dish" and rec.snapshot.dish.name == "Spaghetti bolognese"
    assert rec.routed_to == "dish" and "inventory.location" not in vlm.calls[1]["prompt"]


def test_unparseable_scene_falls_back_to_single_read(tmp_path, receipt):
    img = _draw(tmp_path / "pantry.jpg", "pantry")
    vlm = ReceiptLikeVLM(scene="I think this is a kitchen.", single=receipt("pantry-shelf.auto"))
    rec = SnapshotReader(vlm).read(img)
    assert vlm.titles() == ["SceneCheck", "Snapshot"]
    assert rec.routed_to == "auto" and rec.scene is None and rec.snapshot.kind == "storage"
    assert any("scene check unparseable" in r for r in rec.repairs)


def test_parse_scene_rejects_partial_replies():
    with pytest.raises(ValueError):
        parse_scene('{"kind": "storage"}')
    with pytest.raises(ValueError):
        parse_scene('{"seen": "x", "kind": "storage", "location": "garage"}')
    ok = parse_scene('```json\n{"seen": "x", "kind": "dish", "location": "other"}\n```')
    assert ok.kind == "dish"


@pytest.mark.parametrize("mode", ["storage", "dish"])
def test_explicit_modes_make_one_request(tmp_path, receipt, fixtures, mode):
    img = _draw(tmp_path / "x.jpg", "cans")
    vlm = ReceiptLikeVLM(
        storage=receipt("fridge-cans.storage"), dish=(fixtures / "dish_reply.yaml").read_text()
    )
    rec = SnapshotReader(vlm).read(img, mode=mode)
    assert len(vlm.calls) == 1 and rec.snapshot.kind == mode
    assert rec.scene is None and rec.routed_to is None and rec.steps == []


def test_two_step_totals_time_and_tokens(tmp_path):
    img = _draw(tmp_path / "cans.jpg", "cans")
    scene = json.dumps({"seen": "cans", "kind": "storage", "location": "fridge"})
    storage = json.dumps({"inventory": {"location": "fridge", "shelves": []}})

    class Timed(FakeVLMClient):
        def complete(self, prompt, images, schema=None, schema_name="response", system=None):
            first = not self.calls
            reply = super().complete(prompt, images, schema, schema_name, system)
            usage = {"prompt_tokens": 900, "completion_tokens": 30 if first else 400}
            return VLMReply(
                reply.text, reply.model, reply.structured, 2.5 if first else 60.0, usage
            )

    rec = SnapshotReader(Timed([scene, storage])).read(img)
    assert rec.elapsed_s == 62.5
    assert rec.usage == {"prompt_tokens": 1800, "completion_tokens": 430}
    assert [s["usage"]["completion_tokens"] for s in rec.steps] == [30, 400]


# --------------------------------------------------------------------------- CLI and app


def test_cli_auto_two_step_and_single_pass(tmp_path, fixtures, capsys):
    img = str(fixtures / "tiny_shelf.jpg")
    assert main(["snapshot", img, "--fake", "--out", str(tmp_path / "a")]) == 0
    assert "scene storage/fridge -> storage/fridge" in capsys.readouterr().out
    rec = json.loads((tmp_path / "a" / "tiny_shelf.snapshot.json").read_text())
    assert rec["routed_to"] == "storage" and rec["scene"]["location"] == "fridge"
    assert main(["snapshot", img, "--fake", "--single-pass", "--out", str(tmp_path / "b")]) == 0
    assert "scene" not in capsys.readouterr().out
    rec = json.loads((tmp_path / "b" / "tiny_shelf.snapshot.json").read_text())
    assert rec["routed_to"] == "auto" and rec["scene"] is None


def test_app_config_two_step_switch():
    from app.config import AppConfig

    assert AppConfig.from_env({}).auto_two_step is True
    assert AppConfig.from_env({"AUMRIE_AUTO_TWO_STEP": "0"}).auto_two_step is False
