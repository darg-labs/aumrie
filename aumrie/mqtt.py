"""Publish take/put events and the live inventory over MQTT, with Home Assistant discovery.

Optional extra: ``pip install "aumrie[mqtt]"`` (paho-mqtt 2.x). The payload
builders below are pure functions and need no broker or paho; only
:class:`MqttPublisher` imports paho.

Topics (``<base>`` defaults to ``aumrie/<node_id>``):

- ``<base>/status``: ``online`` / ``offline`` (retained; ``offline`` is also the
  last will, so Home Assistant marks the entities unavailable if aumrie dies).
- ``<base>/inventory``: the live inventory as JSON (retained), see
  :func:`inventory_payload`.
- ``<base>/event``: one JSON message per take/put event (not retained), see
  :func:`event_payload`. It carries ``event_type`` so Home Assistant's MQTT
  ``event`` entity can fire on it.

Home Assistant discovery configs go under
``<discovery_prefix>/<component>/aumrie_<node_id>/<object_id>/config`` (retained):
an ``event`` entity for the door, sensors for total items, distinct items and
items close to the end of their estimated shelf life, and, unless turned off, one
sensor per item. Item sensors read the shared inventory topic and
show 0 once the item is used up, so automations such as "milk is out" keep working.

Everything published is what aumrie inferred: shelf life and quantities are model
estimates, and take/put detection has not been evaluated (see the README).
"""

from __future__ import annotations

import json
import re
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import __version__
from .inventory.events import InventoryEvent, apply_event, match_key
from .inventory.schema import Inventory

DEFAULT_DISCOVERY_PREFIX = "homeassistant"
DEFAULT_EXPIRING_DAYS = 2.0


def slug(name: str) -> str:
    """Stable topic/entity-safe key for an item name ('Eggs' and 'egg' share one)."""
    s = re.sub(r"[^a-z0-9]+", "_", match_key(name)).strip("_")
    return s or "item"


def event_payload(ev: InventoryEvent) -> dict[str, Any]:
    """JSON body for ``<base>/event``. ``event_type`` is ``take`` or ``put``."""
    body: dict[str, Any] = {
        "event_type": ev.action,
        "item": ev.item,
        "item_key": slug(ev.item),
        "quantity": ev.quantity,
        "ts": ev.ts.isoformat(),
        "source": ev.source,
    }
    for k in ("shelf", "clip_id", "confidence"):
        v = getattr(ev, k)
        if v is not None:
            body[k] = v
    return body


def inventory_payload(
    inv: Inventory, *, expiring_days: float = DEFAULT_EXPIRING_DAYS, known: Iterable[str] = ()
) -> dict[str, Any]:
    """JSON body for ``<base>/inventory``.

    ``items`` is keyed by :func:`slug` and sums an item across shelves. Keys in
    ``known`` (items seen earlier, e.g. taken to zero) are kept with quantity 0, so
    per-item sensors read 0 rather than going unknown.
    """
    items: dict[str, dict[str, Any]] = {k: {"quantity": 0, "shelves": []} for k in known}
    expiring = []
    for shelf, it in inv.items():
        k = slug(it.name)
        row = items.setdefault(k, {"quantity": 0, "shelves": []})
        if "name" not in row:
            row["name"] = it.name
        row["quantity"] = round(row["quantity"] + it.quantity, 6)
        if shelf not in row["shelves"]:
            row["shelves"].append(shelf)
        if it.unit and "unit" not in row:
            row["unit"] = it.unit
        if it.shelf_life_days is not None:
            prev = row.get("shelf_life_days", it.shelf_life_days)
            row["shelf_life_days"] = min(prev, it.shelf_life_days)
            if it.shelf_life_days <= expiring_days:
                expiring.append(it.name)
    for k, row in items.items():
        row.setdefault("name", k.replace("_", " "))
    return {
        "location": inv.location,
        "total_items": round(inv.total_items(), 6),
        "distinct_items": sum(1 for r in items.values() if r["quantity"] > 0),
        "expiring_soon": len(expiring),
        "expiring_items": sorted(set(expiring)),
        "expiring_days": expiring_days,
        "items": dict(sorted(items.items())),
        "shelves": [
            {
                "name": s.name,
                "items": [i.model_dump(exclude_none=True, exclude={"bbox"}) for i in s.items],
            }
            for s in inv.shelves
        ],
    }


@dataclass
class Topics:
    node_id: str = "kitchen"
    base: str | None = None
    discovery_prefix: str = DEFAULT_DISCOVERY_PREFIX

    def __post_init__(self) -> None:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", self.node_id):
            raise ValueError("node_id may only contain letters, digits, '_' and '-'")
        if self.base is None:
            self.base = f"aumrie/{self.node_id}"

    @property
    def status(self) -> str:
        return f"{self.base}/status"

    @property
    def inventory(self) -> str:
        return f"{self.base}/inventory"

    @property
    def event(self) -> str:
        return f"{self.base}/event"

    @property
    def device_id(self) -> str:
        return f"aumrie_{self.node_id}"

    def config(self, component: str, object_id: str) -> str:
        return f"{self.discovery_prefix}/{component}/{self.device_id}/{object_id}/config"


def discovery_configs(
    topics: Topics, item_keys: Iterable[tuple[str, str, str | None]] = ()
) -> list[tuple[str, dict[str, Any]]]:
    """Home Assistant MQTT discovery messages as ``(topic, payload)`` pairs.

    ``item_keys`` are ``(slug, display name, unit)`` triples; pass none to skip
    per-item sensors.
    """
    device = {
        "identifiers": [topics.device_id],
        "name": f"aumrie {topics.node_id}",
        "model": "aumrie",
        "sw_version": __version__,
    }
    common = {
        "availability_topic": topics.status,
        "payload_available": "online",
        "payload_not_available": "offline",
        "device": device,
    }
    out: list[tuple[str, dict[str, Any]]] = [
        (
            topics.config("event", "door"),
            {
                **common,
                "name": "Door interaction",
                "unique_id": f"{topics.device_id}_door",
                "state_topic": topics.event,
                "event_types": ["take", "put"],
                "icon": "mdi:fridge-outline",
            },
        ),
        (
            topics.config("sensor", "total_items"),
            {
                **common,
                "name": "Items",
                "unique_id": f"{topics.device_id}_total_items",
                "state_topic": topics.inventory,
                "value_template": "{{ value_json.total_items }}",
                "json_attributes_topic": topics.inventory,
                "json_attributes_template": (
                    "{{ {'location': value_json.location, "
                    "'shelves': value_json.shelves} | tojson }}"
                ),
                "state_class": "measurement",
                "icon": "mdi:food-variant",
            },
        ),
        (
            topics.config("sensor", "distinct_items"),
            {
                **common,
                "name": "Distinct items",
                "unique_id": f"{topics.device_id}_distinct_items",
                "state_topic": topics.inventory,
                "value_template": "{{ value_json.distinct_items }}",
                "state_class": "measurement",
                "icon": "mdi:format-list-bulleted",
            },
        ),
        (
            topics.config("sensor", "expiring_soon"),
            {
                **common,
                "name": "Expiring soon",
                "unique_id": f"{topics.device_id}_expiring_soon",
                "state_topic": topics.inventory,
                "value_template": "{{ value_json.expiring_soon }}",
                "json_attributes_topic": topics.inventory,
                "json_attributes_template": (
                    "{{ {'items': value_json.expiring_items, "
                    "'within_days': value_json.expiring_days} | tojson }}"
                ),
                "state_class": "measurement",
                "icon": "mdi:timer-sand",
            },
        ),
    ]
    for key, name, unit in item_keys:
        cfg = {
            **common,
            "name": name,
            "unique_id": f"{topics.device_id}_item_{key}",
            "state_topic": topics.inventory,
            "value_template": (
                "{{ value_json['items'].get('" + key + "', {}).get('quantity', 0) }}"
            ),
            "json_attributes_topic": topics.inventory,
            "json_attributes_template": (
                "{{ value_json['items'].get('" + key + "', {}) | tojson }}"
            ),
            "state_class": "measurement",
            "icon": "mdi:food",
        }
        if unit:
            cfg["unit_of_measurement"] = unit
        out.append((topics.config("sensor", f"item_{key}"), cfg))
    return out


def _item_keys(inv: Inventory) -> list[tuple[str, str, str | None]]:
    seen: dict[str, tuple[str, str, str | None]] = {}
    for _, it in inv.items():
        seen.setdefault(slug(it.name), (slug(it.name), it.name, it.unit))
    return list(seen.values())


def discovery_removal_topics(topics: Topics, item_names=(), *, node: bool = False) -> list[str]:
    """Retained discovery topics to clear to remove a node's entities.

    Item sensors are announced from the inventory, so removal cannot discover
    them from the broker. Their names must be supplied; each name is reduced
    with the same ``slug`` used when the sensor was announced. With ``node``
    the door event and summary sensors are included as well.
    """
    out: list[str] = []
    if node:
        out.extend(
            [
                topics.config("event", "door"),
                topics.config("sensor", "total_items"),
                topics.config("sensor", "distinct_items"),
                topics.config("sensor", "expiring_soon"),
            ]
        )
    for name in item_names:
        if not re.search(r"[a-z0-9]", name.lower()):
            raise ValueError(f"item name {name!r} has no letters or digits")
        topic = topics.config("sensor", f"item_{slug(name)}")
        if topic not in out:
            out.append(topic)
    return out


@dataclass
class MqttPublisher:
    """Publishes aumrie state to an MQTT broker.

    ``client`` may be any object with paho's ``publish(topic, payload, qos, retain)``
    (used by the tests); by default a paho-mqtt 2.x client is created on
    :meth:`connect`.
    """

    host: str = "localhost"
    port: int = 1883
    topics: Topics = field(default_factory=Topics)
    username: str | None = None
    password: str | None = None
    tls: bool = False
    discovery: bool = True
    per_item: bool = True
    expiring_days: float = DEFAULT_EXPIRING_DAYS
    client: Any = None
    qos: int = 1
    _base_announced: bool = False
    _items_announced: set[str] = field(default_factory=set)
    _removed: bool = False
    _owns_client: bool = False

    def connect(self, timeout: float = 10.0) -> MqttPublisher:
        if self.client is None:
            try:
                import paho.mqtt.client as mqtt
            except ImportError as exc:  # pragma: no cover - exercised without the extra
                msg = 'MQTT output needs the extra: pip install "aumrie[mqtt]"'
                raise RuntimeError(msg) from exc
            c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=self.topics.device_id)
            if self.username:
                c.username_pw_set(self.username, self.password)
            if self.tls:
                c.tls_set()
            c.will_set(self.topics.status, "offline", qos=1, retain=True)
            c.connect(self.host, self.port, keepalive=60)
            c.loop_start()
            deadline = time.monotonic() + timeout
            while not c.is_connected():
                if time.monotonic() > deadline:
                    c.loop_stop()
                    raise ConnectionError(f"no MQTT connection to {self.host}:{self.port}")
                time.sleep(0.02)
            self.client = c
            self._owns_client = True
        self._send(self.topics.status, "online", retain=True)
        return self

    def close(self) -> None:
        if self.client is None:
            return
        if not self._removed:
            self._send(self.topics.status, "offline", retain=True)
        if self._owns_client:
            self.client.disconnect()
            self.client.loop_stop()
        self.client = None

    def __enter__(self) -> MqttPublisher:
        return self.connect()

    def __exit__(self, *exc) -> None:
        self.close()

    def _send(self, topic: str, payload: Any, retain: bool = False) -> None:
        body = payload if isinstance(payload, str) else json.dumps(payload, separators=(",", ":"))
        info = self.client.publish(topic, body, qos=self.qos, retain=retain)
        wait = getattr(info, "wait_for_publish", None)
        if wait is not None:
            wait(timeout=10)

    def publish_discovery(self, inv: Inventory) -> None:
        """Announce the entities; later calls only announce items not seen before."""
        if not self.discovery:
            return
        keys = _item_keys(inv) if self.per_item else []
        new_keys = [k for k in keys if k[0] not in self._items_announced]
        msgs = discovery_configs(self.topics, new_keys)
        if self._base_announced:
            msgs = msgs[len(discovery_configs(self.topics)) :]
        for topic, cfg in msgs:
            self._send(topic, cfg, retain=True)
        self._base_announced = True
        self._items_announced.update(k[0] for k in new_keys)

    def remove(self, item_names=(), *, node: bool = False) -> list[str]:
        """Clear retained discovery configs so Home Assistant drops the entities.

        An empty retained payload is how MQTT discovery removes an entity.
        With ``node`` the summary entities and the retained status and
        inventory topics are cleared too, and closing no longer publishes
        ``offline`` over the cleared status. Item sensors must be named,
        because their topics cannot be discovered from the broker. Returns
        the topics cleared.
        """
        cleared = discovery_removal_topics(self.topics, item_names, node=node)
        if node:
            cleared.extend([self.topics.status, self.topics.inventory])
        for topic in cleared:
            self._send(topic, "", retain=True)
        for name in item_names:
            self._items_announced.discard(slug(name))
        if node:
            self._base_announced = False
            self._removed = True
        return cleared

    def publish_inventory(self, inv: Inventory) -> dict[str, Any]:
        self._removed = False
        self.publish_discovery(inv)
        body = inventory_payload(
            inv, expiring_days=self.expiring_days, known=sorted(self._items_announced)
        )
        self._send(self.topics.inventory, body, retain=True)
        return body

    def publish_event(self, ev: InventoryEvent) -> dict[str, Any]:
        body = event_payload(ev)
        self._send(self.topics.event, body)
        return body


def follow(
    publisher: MqttPublisher,
    log_path: str | Path,
    baseline: Inventory,
    *,
    replay: bool = False,
    interval: float = 1.0,
    should_stop: Callable[[], bool] = lambda: True,
    on_warning: Callable[[str], None] = lambda w: None,
) -> Inventory:
    """Publish the inventory, then each event appended to ``log_path`` as it arrives.

    Events already in the log are applied to the baseline first; with
    ``replay=True`` they are also published as events (otherwise only the
    resulting inventory is). ``should_stop`` is checked after each poll (the
    default stops after one pass). Returns the inventory.
    """
    path = Path(log_path)
    inv = baseline.model_copy(deep=True)
    # announce the baseline's items before applying old events, so an item that is
    # already used up still gets its sensor and reads 0
    publisher.publish_discovery(baseline)
    offset = 0
    first = True
    while True:
        new: list[InventoryEvent] = []
        if path.exists():
            with path.open("rb") as f:
                f.seek(offset)
                chunk = f.read()
            # only consume complete lines; a writer may be mid-line
            end = chunk.rfind(b"\n") + 1
            for line in chunk[:end].decode("utf-8").splitlines():
                if line.strip():
                    try:
                        new.append(InventoryEvent.model_validate(json.loads(line)))
                    except Exception as exc:
                        on_warning(f"{path}: skipped invalid event line: {exc}")
            offset += end
        for ev in new:
            for w in apply_event(inv, ev):
                on_warning(f"{ev.ts.isoformat()} {ev.action} {ev.item}: {w}")
            if replay or not first:
                publisher.publish_event(ev)
        if first or new:
            publisher.publish_inventory(inv)
        first = False
        if should_stop():
            return inv
        time.sleep(interval)
