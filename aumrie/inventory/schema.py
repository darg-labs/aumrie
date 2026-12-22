"""Typed inventory schema.

These pydantic models are the single source of truth for what a snapshot read
looks like. The JSON schema handed to the VLM for constrained decoding is
generated from them (see :func:`snapshot_json_schema`), and every model reply is
validated against them before it reaches the inventory.

Coordinates: ``BBox`` uses the 0-1000 relative grid that Qwen-VL-style models
are trained to emit for grounding. ``x0, y0`` is the top-left corner, ``x1, y1``
the bottom-right, both relative to the full image. Use :meth:`BBox.to_pixels`
to map back to a concrete image.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

GRID = 1000

Location = Literal["fridge", "freezer", "pantry", "cupboard", "other"]
SnapshotKind = Literal["storage", "dish"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class BBox(_Strict):
    """Axis-aligned box on a 0-1000 relative grid (x0, y0 top-left; x1, y1 bottom-right)."""

    x0: int = Field(ge=0, le=GRID)
    y0: int = Field(ge=0, le=GRID)
    x1: int = Field(ge=0, le=GRID)
    y1: int = Field(ge=0, le=GRID)

    @model_validator(mode="after")
    def _ordered(self) -> BBox:
        if self.x1 <= self.x0 or self.y1 <= self.y0:
            raise ValueError("bbox must have x1 > x0 and y1 > y0")
        return self

    def to_pixels(self, width: int, height: int) -> tuple[int, int, int, int]:
        return (
            round(self.x0 * width / GRID),
            round(self.y0 * height / GRID),
            round(self.x1 * width / GRID),
            round(self.y1 * height / GRID),
        )

    @classmethod
    def from_pixels(cls, box: tuple[float, float, float, float], width: int, height: int) -> BBox:
        x0, y0, x1, y1 = box
        return cls(
            x0=max(0, min(GRID, round(x0 * GRID / width))),
            y0=max(0, min(GRID, round(y0 * GRID / height))),
            x1=max(0, min(GRID, round(x1 * GRID / width))),
            y1=max(0, min(GRID, round(y1 * GRID / height))),
        )


class Money(_Strict):
    """A cost estimate. ``currency`` is an ISO 4217 code such as GBP, EUR or USD."""

    amount: float = Field(ge=0)
    currency: str = Field(pattern=r"^[A-Z]{3}$")


class Item(_Strict):
    """One kind of item on a shelf."""

    name: str = Field(min_length=1, max_length=120)
    quantity: float = Field(default=1, gt=0, description="Count, or amount in `unit`.")
    unit: str | None = Field(default=None, max_length=24, description="e.g. pcs, bottle, g, ml")
    shelf_life_days: float | None = Field(
        default=None, ge=0, le=3650, description="Estimated days until it should be used."
    )
    cost: Money | None = Field(default=None, description="Estimated cost for the quantity.")
    bbox: BBox | None = Field(default=None, description="Where the item is in the image.")
    confidence: float | None = Field(default=None, ge=0, le=1)

    @property
    def key(self) -> str:
        return normalise_name(self.name)


class Shelf(_Strict):
    name: str = Field(min_length=1, max_length=60, description="e.g. top shelf, door, drawer")
    items: list[Item] = Field(default_factory=list)


_LOCATION_HELP = (
    "Where the food is kept, judged from the photo: 'fridge' (refrigerated: a door "
    "with shelves or bottle racks, a light, glass or wire shelves, crisper drawers), "
    "'freezer' (frosted, frozen packs), 'pantry' or 'cupboard' (room-temperature "
    "shelves or a cabinet with no fridge features), 'other' if unclear."
)


class Inventory(_Strict):
    # The pydantic default keeps old replies and event logs loadable. It is *not* a
    # guess about the photo: the decoding schema marks `location` as required (see
    # snapshot_json_schema) and the repair step records when a reply leaves it out.
    location: Location = Field(default="fridge", description=_LOCATION_HELP)
    shelves: list[Shelf] = Field(default_factory=list)

    def items(self) -> list[tuple[str, Item]]:
        return [(s.name, i) for s in self.shelves for i in s.items]

    def total_items(self) -> float:
        return sum(i.quantity for _, i in self.items())

    def shelf(self, name: str, create: bool = False) -> Shelf | None:
        key = normalise_name(name)
        for s in self.shelves:
            if normalise_name(s.name) == key:
                return s
        if create:
            s = Shelf(name=name)
            self.shelves.append(s)
            return s
        return None


class Ingredient(_Strict):
    name: str = Field(min_length=1, max_length=120)
    amount: str | None = Field(default=None, max_length=60, description="Free text, e.g. 200 g")


class Dish(_Strict):
    """Dish mode: the photo shows prepared food rather than storage."""

    name: str = Field(min_length=1, max_length=120)
    shelf_life_days: float | None = Field(default=None, ge=0, le=3650)
    cooking_cost: Money | None = None
    ingredients: list[Ingredient] = Field(default_factory=list)
    bbox: BBox | None = None


_KIND_HELP = (
    "'storage' for a fridge, freezer, pantry, cupboard or shelf holding food, including "
    "packaged goods (cans, bottles, jars, boxes) even if they are all the same product; "
    "'dish' only for prepared or cooked food served or plated, ready to eat."
)


class Snapshot(_Strict):
    """What the snapshot reader returns for one photo."""

    kind: SnapshotKind = Field(description=_KIND_HELP)
    inventory: Inventory | None = None
    dish: Dish | None = None

    @model_validator(mode="after")
    def _payload_matches_kind(self) -> Snapshot:
        if self.kind == "storage" and self.inventory is None:
            raise ValueError("kind=storage requires `inventory`")
        if self.kind == "dish" and self.dish is None:
            raise ValueError("kind=dish requires `dish`")
        return self


class StorageSnapshot(_Strict):
    """Schema used when the caller already knows the photo shows storage."""

    kind: Literal["storage"] = "storage"
    inventory: Inventory


class DishSnapshot(_Strict):
    """Schema used when the caller already knows the photo shows a dish."""

    kind: Literal["dish"] = "dish"
    dish: Dish


class SceneCheck(_Strict):
    """First step of auto mode: decide storage vs dish, and where, before reading items.

    ``seen`` comes first so that, under constrained decoding, the model describes the
    photo before it commits to a kind (JSON properties are generated in order).
    """

    seen: str = Field(
        min_length=1,
        max_length=200,
        description="One short sentence on what the photo shows, e.g. 'open fridge with "
        "jars on glass shelves and bottles in the door'.",
    )
    kind: SnapshotKind = Field(description=_KIND_HELP)
    location: Location = Field(description=_LOCATION_HELP)


def scene_json_schema() -> dict:
    """JSON schema for the auto-mode scene check (every field required)."""
    return SceneCheck.model_json_schema()


def normalise_name(name: str) -> str:
    """Case/space-insensitive key used to match items across snapshots and events."""
    return " ".join(name.lower().replace("_", " ").replace("-", " ").split())


SnapshotMode = Literal["auto", "storage", "dish"]

_MODE_MODELS: dict[str, type[BaseModel]] = {
    "auto": Snapshot,
    "storage": StorageSnapshot,
    "dish": DishSnapshot,
}


def snapshot_model(mode: SnapshotMode) -> type[BaseModel]:
    return _MODE_MODELS[mode]


def snapshot_json_schema(mode: SnapshotMode = "auto", grounding: bool = True) -> dict:
    """JSON schema for constrained decoding, generated from the pydantic models.

    With ``grounding=False`` the ``bbox`` properties are removed so that models
    without grounding support are not pushed to invent boxes.
    """
    schema = snapshot_model(mode).model_json_schema()
    if not grounding:
        _drop_property(schema, "bbox")
    _require_property(schema, "Inventory", "location")
    return schema


def _require_property(schema: dict, definition: str, prop: str) -> None:
    """Mark ``prop`` required in ``$defs[definition]``.

    A property with a pydantic default is optional in the generated schema, and a
    grammar-constrained model is then free to skip it. The 2026-12-21 CPU receipt
    shows Qwen3.5-4B omitting `location` in all six replies, so every inventory,
    pantry included, silently became the default 'fridge'. Requiring it in the
    decoding schema makes the model choose.
    """
    node = schema.get("$defs", {}).get(definition)
    if isinstance(node, dict) and prop in node.get("properties", {}):
        req = node.setdefault("required", [])
        if prop not in req:
            req.append(prop)


def _drop_property(node: object, prop: str) -> None:
    if isinstance(node, dict):
        props = node.get("properties")
        if isinstance(props, dict) and prop in props:
            props.pop(prop)
            if isinstance(node.get("required"), list) and prop in node["required"]:
                node["required"].remove(prop)
        for v in node.values():
            _drop_property(v, prop)
    elif isinstance(node, list):
        for v in node:
            _drop_property(v, prop)


def to_snapshot(obj: BaseModel) -> Snapshot:
    """Lift a mode-specific snapshot into the general :class:`Snapshot`."""
    if isinstance(obj, Snapshot):
        return obj
    return Snapshot.model_validate(obj.model_dump())
