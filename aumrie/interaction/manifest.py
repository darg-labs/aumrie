"""Manifest format for the door-interaction evaluation set (``aumrie-evalset/1``).

The rules are in ``docs/eval-protocol.md``. Clips never go in git: a manifest
lists each session's SHA-256, size, storage location and camera metadata. In the
dev split it also carries the labels; in the sealed split it must not.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from ..inventory.schema import BBox, Location

FORMAT = "aumrie-evalset/1"
_ID = r"^[a-z0-9][a-z0-9_-]{1,63}$"

Split = Literal["dev", "sealed"]
Licence = Literal["CC-BY-4.0", "contributor-only", "sealed-no-redistribution"]
_ALLOWED_LICENCES: dict[str, set[str]] = {
    "dev": {"CC-BY-4.0", "contributor-only"},
    "sealed": {"sealed-no-redistribution"},
}


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Camera(_Strict):
    model: str | None = Field(default=None, max_length=80)
    fps: float = Field(gt=0, le=240)
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    rotation: Literal[0, 90, 180, 270] = 0
    mount: Literal["door-top", "side", "ceiling", "other"] = "other"


class EventLabel(_Strict):
    """One labelled take or put. Mirrors ``InteractionJudgement`` (no ``none`` events)."""

    action: Literal["take", "put"]
    item: str = Field(min_length=1, max_length=120)
    aliases: list[str] = Field(default_factory=list)
    quantity: float = Field(default=1, gt=0)
    shelf: str | None = Field(default=None, max_length=60)
    start_s: float = Field(ge=0)
    end_s: float = Field(gt=0)
    evidence_frame: int | None = Field(default=None, ge=0)
    bbox: BBox | None = None

    @model_validator(mode="after")
    def _ordered(self) -> EventLabel:
        if self.end_s <= self.start_s:
            raise ValueError("event end_s must be after start_s")
        return self


class StockLine(_Strict):
    item: str = Field(min_length=1, max_length=120)
    quantity: float = Field(ge=0)
    shelf: str | None = Field(default=None, max_length=60)


class Session(_Strict):
    session_id: str = Field(pattern=_ID)
    kind: Literal["interaction", "scripted", "control"]
    control: Literal["empty-fridge", "door-only"] | None = None
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    bytes: int = Field(gt=0)
    location: str = Field(min_length=1, description="where the custodian keeps the clip")
    duration_s: float = Field(gt=0, le=600)
    storage_unit: Location
    camera: Camera
    household: str = Field(pattern=_ID)
    participants: list[str] = Field(min_length=1)
    consent_ids: list[str] = Field(min_length=1)
    licence: Licence
    faces: Literal["none-in-frame", "blurred"]
    labelled_by: list[str] = Field(default_factory=list)
    events: list[EventLabel] | None = None
    inventory_before: list[StockLine] | None = None
    inventory_after: list[StockLine] | None = None

    @model_validator(mode="after")
    def _consistent(self) -> Session:
        if (self.kind == "control") != (self.control is not None):
            raise ValueError("`control` is set exactly when kind is 'control'")
        if self.kind == "control" and self.events:
            raise ValueError("a control session has no take/put events")
        for ev in self.events or []:
            if ev.end_s > self.duration_s + 1e-6:
                raise ValueError(f"event ends at {ev.end_s}s, after the session ends")
        if self.location.startswith(("http://", "https://")) and "github.com" in self.location:
            raise ValueError("clips never go in git or on GitHub")
        return self

    @property
    def has_labels(self) -> bool:
        return any(
            v is not None for v in (self.events, self.inventory_before, self.inventory_after)
        )


class Manifest(_Strict):
    format: Literal["aumrie-evalset/1"]
    split: Split
    version: str = Field(pattern=r"^\d+\.\d+\.\d+$")
    sessions: list[Session]

    @model_validator(mode="after")
    def _split_rules(self) -> Manifest:
        errors: list[str] = []
        for key in ("session_id", "sha256"):
            seen: set[str] = set()
            for s in self.sessions:
                v = getattr(s, key)
                if v in seen:
                    errors.append(f"duplicate {key} {v}")
                seen.add(v)
        allowed = _ALLOWED_LICENCES[self.split]
        for s in self.sessions:
            if s.licence not in allowed:
                errors.append(f"{s.session_id}: licence {s.licence} not allowed in {self.split}")
            if self.split == "sealed":
                if s.has_labels:
                    errors.append(f"{s.session_id}: a sealed manifest must not carry labels")
                if len(set(s.labelled_by)) < 2:
                    errors.append(f"{s.session_id}: sealed sessions need two labellers")
            elif s.events is None:
                errors.append(f"{s.session_id}: a dev session needs `events` (may be empty)")
        if errors:
            raise ValueError("; ".join(errors))
        return self


def load_manifest(path: str | Path) -> Manifest:
    return Manifest.model_validate(json.loads(Path(path).read_text()))


def split_overlaps(dev: Manifest, sealed: Manifest) -> list[str]:
    """Leaks between splits: shared households, participants, storage videos or IDs."""
    problems: list[str] = []
    for field, label in (
        ("household", "household"),
        ("sha256", "video"),
        ("session_id", "session id"),
    ):
        shared = {getattr(s, field) for s in dev.sessions} & {
            getattr(s, field) for s in sealed.sessions
        }
        problems += [f"{label} {v} is in both splits" for v in sorted(shared)]
    people = {p for s in dev.sessions for p in s.participants} & {
        p for s in sealed.sessions for p in s.participants
    }
    problems += [f"participant {p} is in both splits" for p in sorted(people)]
    return problems


def check_manifests(paths: list[str | Path]) -> list[str]:
    """Validate manifests, and the split rules between a dev and a sealed one."""
    problems: list[str] = []
    loaded: list[Manifest] = []
    for p in paths:
        try:
            loaded.append(load_manifest(p))
        except (ValidationError, ValueError, OSError) as exc:
            problems.append(f"{p}: {exc}")
    dev = [m for m in loaded if m.split == "dev"]
    sealed = [m for m in loaded if m.split == "sealed"]
    for d in dev:
        for s in sealed:
            problems += split_overlaps(d, s)
    return problems
