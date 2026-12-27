"""MQTT output and Home Assistant discovery (aumrie.mqtt).

Payload and publisher tests use a recording fake client and need no broker or
paho. The broker test runs when AUMRIE_MQTT_TEST_BROKER=host:port is set (the
`mqtt` CI job starts Eclipse Mosquitto and sets it); it then requires paho-mqtt
and a reachable broker, and fails rather than skips if either is missing.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
import uuid

import pytest

from aumrie.inventory import Inventory, InventoryEvent
from aumrie.mqtt import (
    MqttPublisher,
    Topics,
    discovery_configs,
    discovery_removal_topics,
    event_payload,
    follow,
    inventory_payload,
    slug,
)


def baseline() -> Inventory:
    return Inventory.model_validate(
        {
            "location": "fridge",
            "shelves": [
                {
                    "name": "door",
                    "items": [
                        {"name": "Eggs", "quantity": 6, "shelf_life_days": 14},
                        {"name": "milk", "quantity": 1, "unit": "bottle", "shelf_life_days": 2},
                    ],
                },
                {"name": "top shelf", "items": [{"name": "orange juice", "quantity": 1}]},
            ],
        }
    )


class FakeClient:
    def __init__(self):
        self.sent: list[tuple[str, str, int, bool]] = []

    def publish(self, topic, payload, qos=0, retain=False):
        self.sent.append((topic, payload, qos, retain))

    def last(self, topic):
        return json.loads([p for t, p, _, _ in self.sent if t == topic][-1])

    def topics(self):
        return [t for t, *_ in self.sent]


def test_slug_matches_event_matching():
    assert slug("Eggs") == slug("egg") == "egg"
    assert slug("Orange Juice") == "orange_juice"
    assert slug("crème fraîche!") == "cr_me_fra_che"


def test_event_payload_carries_event_type():
    ev = InventoryEvent(
        action="take", item="Eggs", quantity=2, shelf="door", source="vlm", clip_id="door-000"
    )
    body = event_payload(ev)
    assert body["event_type"] == "take"
    assert body["item_key"] == "egg"
    assert body["shelf"] == "door" and body["clip_id"] == "door-000"
    assert "confidence" not in body  # None fields are left out


def test_inventory_payload_totals_and_expiring():
    body = inventory_payload(baseline(), expiring_days=2, known=["caviar"])
    assert body["total_items"] == 8
    assert body["distinct_items"] == 3
    assert body["expiring_items"] == ["milk"]
    assert body["items"]["egg"]["quantity"] == 6
    assert body["items"]["milk"]["unit"] == "bottle"
    assert body["items"]["caviar"]["quantity"] == 0  # known but gone reads 0
    assert body["shelves"][0]["items"][0]["name"] == "Eggs"
    json.dumps(body)  # serialisable


def test_discovery_configs_shape():
    t = Topics(node_id="pantry")
    msgs = dict(discovery_configs(t, [("egg", "Eggs", None), ("milk", "milk", "bottle")]))
    ev = msgs["homeassistant/event/aumrie_pantry/door/config"]
    assert ev["state_topic"] == "aumrie/pantry/event"
    assert ev["event_types"] == ["take", "put"]
    milk = msgs["homeassistant/sensor/aumrie_pantry/item_milk/config"]
    assert milk["unit_of_measurement"] == "bottle"
    assert "'milk'" in milk["value_template"]
    uids = [c["unique_id"] for c in msgs.values()]
    assert len(uids) == len(set(uids))
    for c in msgs.values():
        assert c["availability_topic"] == "aumrie/pantry/status"
        assert c["device"]["identifiers"] == ["aumrie_pantry"]


def test_topics_reject_wildcards():
    with pytest.raises(ValueError):
        Topics(node_id="a/#")


def test_publisher_retains_state_and_not_events():
    fake = FakeClient()
    pub = MqttPublisher(client=fake).connect()
    pub.publish_inventory(baseline())
    pub.publish_event(InventoryEvent(action="take", item="milk"))
    pub.close()
    retain = {t: r for t, _, _, r in fake.sent}
    assert retain["aumrie/kitchen/inventory"] is True
    assert retain["aumrie/kitchen/event"] is False
    assert retain["homeassistant/sensor/aumrie_kitchen/item_milk/config"] is True
    statuses = [p for t, p, _, _ in fake.sent if t == "aumrie/kitchen/status"]
    assert statuses == ["online", "offline"]


def test_discovery_announced_once_per_item():
    fake = FakeClient()
    pub = MqttPublisher(client=fake)
    inv = baseline()
    pub.publish_inventory(inv)
    n = len([t for t in fake.topics() if t.endswith("/config")])
    assert n == 4 + 3  # door, 3 summary sensors, 3 items
    pub.publish_inventory(inv)
    assert len([t for t in fake.topics() if t.endswith("/config")]) == n
    inv.shelf("door").items.append(inv.shelf("door").items[0].model_copy(update={"name": "jam"}))
    pub.publish_inventory(inv)
    new = [t for t in fake.topics() if t.endswith("/config")][n:]
    assert new == ["homeassistant/sensor/aumrie_kitchen/item_jam/config"]


def test_no_discovery_and_no_item_sensors():
    fake = FakeClient()
    MqttPublisher(client=fake, discovery=False).publish_inventory(baseline())
    assert not [t for t in fake.topics() if t.endswith("/config")]
    fake = FakeClient()
    MqttPublisher(client=fake, per_item=False).publish_inventory(baseline())
    assert not [t for t in fake.topics() if "item_" in t]


def test_follow_publishes_new_events_and_used_up_items_read_zero(tmp_path):
    log = tmp_path / "events.jsonl"
    log.write_text(InventoryEvent(action="take", item="Eggs", quantity=2).model_dump_json() + "\n")
    fake = FakeClient()
    pub = MqttPublisher(client=fake)
    polls = {"n": 0}

    def stop():
        polls["n"] += 1
        if polls["n"] == 1:  # after the first poll, a new event and a half-written line
            with log.open("a") as f:
                f.write(InventoryEvent(action="take", item="milk").model_dump_json() + "\n")
                f.write('{"action": "put", "item": "ja')
        if polls["n"] == 2:
            with log.open("a") as f:
                f.write('m", "quantity": 2}\n')
        return polls["n"] >= 3

    inv = follow(pub, log, baseline(), interval=0, should_stop=stop)
    events = [json.loads(p) for t, p, _, _ in fake.sent if t == "aumrie/kitchen/event"]
    # the old take of eggs is applied but not re-fired; new ones are, once each
    assert [(e["event_type"], e["item"]) for e in events] == [("take", "milk"), ("put", "jam")]
    state = fake.last("aumrie/kitchen/inventory")
    assert state["items"]["egg"]["quantity"] == 4
    assert state["items"]["milk"]["quantity"] == 0
    assert state["items"]["jam"]["quantity"] == 2
    assert inv.total_items() == 4 + 1 + 2


def test_follow_replay_publishes_existing_events(tmp_path, fixtures):
    fake = FakeClient()
    follow(MqttPublisher(client=fake), fixtures / "events.jsonl", baseline(), replay=True)
    events = [json.loads(p) for t, p, _, _ in fake.sent if t == "aumrie/kitchen/event"]
    assert [e["clip_id"] for e in events] == ["door-000", "door-001", "door-002", "door-003"]


# --- against a real broker -------------------------------------------------

BROKER = os.environ.get("AUMRIE_MQTT_TEST_BROKER")


@pytest.mark.skipif(not BROKER, reason="set AUMRIE_MQTT_TEST_BROKER=host:port to run")
def test_cli_against_broker(tmp_path):
    import paho.mqtt.client as mqtt

    host, port = BROKER.rsplit(":", 1)
    node = "ci" + uuid.uuid4().hex[:8]
    prefix = f"hatest{node}"
    snap = tmp_path / "inv.json"
    snap.write_text(baseline().model_dump_json())
    log = tmp_path / "events.jsonl"
    log.write_text(InventoryEvent(action="take", item="milk").model_dump_json() + "\n")

    got: dict[str, list[bytes]] = {}
    lock = threading.Lock()

    def on_message(_c, _u, msg):
        with lock:
            got.setdefault(msg.topic, []).append(msg.payload)

    sub = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    sub.on_message = on_message
    sub.connect(host, int(port))
    sub.subscribe([(f"aumrie/{node}/#", 1), (f"{prefix}/#", 1)])
    sub.loop_start()
    time.sleep(0.5)
    try:
        r = subprocess.run(
            [sys.executable, "-m", "aumrie.cli", "mqtt", "--snapshot", str(snap)]
            + ["--events", str(log), "--host", host, "--port", port]
            + ["--node-id", node, "--discovery-prefix", prefix, "--replay-events"],
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert r.returncode == 0, r.stderr
        deadline = time.time() + 10
        while time.time() < deadline and f"aumrie/{node}/inventory" not in got:
            time.sleep(0.1)
        time.sleep(0.5)
    finally:
        sub.loop_stop()
        sub.disconnect()

    inv = json.loads(got[f"aumrie/{node}/inventory"][-1])
    assert inv["items"]["milk"]["quantity"] == 0
    assert inv["total_items"] == 7
    ev = json.loads(got[f"aumrie/{node}/event"][0])
    assert ev["event_type"] == "take" and ev["item"] == "milk"
    door = json.loads(got[f"{prefix}/event/aumrie_{node}/door/config"][0])
    assert door["event_types"] == ["take", "put"]
    assert f"{prefix}/sensor/aumrie_{node}/item_egg/config" in got
    assert got[f"aumrie/{node}/status"][-1] == b"offline"

    # retained: a client connecting afterwards (as Home Assistant would after a
    # restart) still gets discovery and the latest inventory
    late: dict[str, bytes] = {}
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    c.on_message = lambda _c, _u, m: late.setdefault(m.topic, m.payload)
    c.connect(host, int(port))
    c.subscribe([(f"aumrie/{node}/inventory", 1), (f"{prefix}/#", 1)])
    c.loop_start()
    deadline = time.time() + 5
    while time.time() < deadline and len(late) < 2:
        time.sleep(0.1)
    c.loop_stop()
    assert json.loads(late[f"aumrie/{node}/inventory"])["total_items"] == 7
    assert f"{prefix}/sensor/aumrie_{node}/total_items/config" in late

    # clean up retained messages so the broker is left as found
    clean = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    clean.connect(host, int(port))
    clean.loop_start()
    for topic in set(got) | set(late):
        clean.publish(topic, b"", qos=1, retain=True).wait_for_publish(5)
    clean.loop_stop()
    clean.disconnect()


def test_discovery_removal_topics_names_items_the_way_announcements_do():
    topics = Topics()
    assert discovery_removal_topics(topics, ["Oat Milk", "Eggs", "oat milk"]) == [
        "homeassistant/sensor/aumrie_kitchen/item_oat_milk/config",
        "homeassistant/sensor/aumrie_kitchen/item_egg/config",
    ]
    assert discovery_removal_topics(topics, node=True) == [
        "homeassistant/event/aumrie_kitchen/door/config",
        "homeassistant/sensor/aumrie_kitchen/total_items/config",
        "homeassistant/sensor/aumrie_kitchen/distinct_items/config",
        "homeassistant/sensor/aumrie_kitchen/expiring_soon/config",
    ]


def test_remove_node_clears_discovery_and_retained_state_without_offline():
    fake = FakeClient()
    with MqttPublisher(client=fake) as pub:
        cleared = pub.remove(["milk"], node=True)
    sent = {(topic, payload, retain) for topic, payload, qos, retain in fake.sent}
    for topic in cleared:
        assert (topic, "", True) in sent
    assert "aumrie/kitchen/status" in cleared
    assert "aumrie/kitchen/inventory" in cleared
    status = [payload for topic, payload, _, _ in fake.sent if topic == "aumrie/kitchen/status"]
    assert status == ["online", ""]


def test_remove_item_only_clears_that_sensor_and_still_goes_offline():
    fake = FakeClient()
    with MqttPublisher(client=fake) as pub:
        cleared = pub.remove(["Oat Milk"])
    assert cleared == ["homeassistant/sensor/aumrie_kitchen/item_oat_milk/config"]
    assert (cleared[0], "", 1, True) in fake.sent
    status = [payload for topic, payload, _, _ in fake.sent if topic == "aumrie/kitchen/status"]
    assert status == ["online", "offline"]


def test_remove_rejects_a_name_with_no_letters_or_digits():
    fake = FakeClient()
    pub = MqttPublisher(client=fake)
    try:
        pub.remove(["!!!"])
    except ValueError as e:
        assert "no letters or digits" in str(e)
    else:
        raise AssertionError("expected ValueError")
    assert fake.sent == []


def test_cli_remove_flags_parse_without_events():
    from aumrie.cli import build_parser

    args = build_parser().parse_args(
        ["mqtt", "--remove", "--remove-item", "oat milk", "--remove-item", "eggs"]
    )
    assert args.remove is True
    assert args.remove_item == ["oat milk", "eggs"]
    assert args.events is None
