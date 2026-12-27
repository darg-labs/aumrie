# MQTT and Home Assistant

`aumrie mqtt` publishes the live inventory and every take/put event to an MQTT
broker, and announces them to [Home Assistant](https://www.home-assistant.io/)
through [MQTT discovery](https://www.home-assistant.io/integrations/mqtt/#mqtt-discovery),
so a fridge or pantry shows up as a device with sensors and a door event, with no
YAML on the Home Assistant side. Any other MQTT consumer (Node-RED, openHAB, a
robot's bridge) can read the same JSON topics.

It is an optional extra and needs no model or camera to try:

```sh
uv pip install -e ".[mqtt]"            # paho-mqtt 2.x (EPL-2.0 / EDL-1.0)
aumrie snapshot data/samples/fridge-open-door.jpg --fake --out /tmp/snap
aumrie mqtt --host 192.168.1.10 \
  --snapshot /tmp/snap/fridge-open-door.snapshot.json \
  --events events.jsonl --follow
```

With `--follow` it keeps running: each line appended to `events.jsonl` (by
`aumrie judge` and your own glue, or by hand) is published as an event and the
inventory is re-published. Without it, it publishes the current inventory once and
exits. Events already in the log when it starts are applied to the inventory but
not re-fired; `--replay-events` fires them too.

> What gets published is what aumrie inferred. Quantities and shelf life are
> model estimates, and take/put detection has not been evaluated (see the
> README). Treat these entities as a prototype's guesses, not as stock control.

## Options

| Flag | Default | |
|---|---|---|
| `--host`, `--port` | `localhost`, `1883` | broker |
| `--tls` | off | TLS with the system CA store |
| `--username` | `AUMRIE_MQTT_USERNAME` | the password is read only from `AUMRIE_MQTT_PASSWORD` |
| `--node-id` | `kitchen` | names the topics and the Home Assistant device (letters, digits, `_`, `-`) |
| `--base-topic` | `aumrie/<node-id>` | |
| `--discovery-prefix` | `homeassistant` | Home Assistant's default |
| `--no-discovery` | | plain MQTT, no Home Assistant configs |
| `--no-item-sensors` | | only the summary sensors and the door event |
| `--remove` | off | remove this node's entities and retained status and inventory, then exit |
| `--remove-item NAME` | | remove one item sensor by item name; repeatable |
| `--expiring-days` | `2` | estimated shelf life at or below which an item counts as expiring soon |
| `--follow`, `--interval` | off, `1` s | tail the event log |
| `--replay-events` | off | also fire events already in the log |

## Removing entities

Renaming a node or retiring one leaves its retained discovery configs on the broker, so Home Assistant keeps showing entities that will never update. The removal options clear those retained configs with empty payloads, which is how MQTT discovery removes an entity. Item sensors were announced from the inventory and cannot be discovered from the broker, so name each item sensor that should go. Use the same connection options and node id that announced them.

```bash
aumrie mqtt --host 192.168.1.10 --remove-item "oat milk"
aumrie mqtt --host 192.168.1.10 --remove --remove-item "oat milk" --remove-item eggs
```

The second command also clears the door event, the summary sensors and the retained status and inventory topics, and it prints every topic it clears. Removal cannot be combined with publishing options such as `--snapshot`, `--events` or `--follow`, and `--events` is not needed for it.

## Topics

| Topic | Retained | Payload |
|---|---|---|
| `aumrie/<node>/status` | yes | `online`, or `offline` (also the last will, so entities go unavailable if aumrie dies) |
| `aumrie/<node>/inventory` | yes | `{"location", "total_items", "distinct_items", "expiring_soon", "expiring_items", "expiring_days", "items": {<key>: {"name", "quantity", "unit", "shelf_life_days", "shelves"}}, "shelves": [...]}` |
| `aumrie/<node>/event` | no | `{"event_type": "take" \| "put", "item", "item_key", "quantity", "ts", "source", "shelf", "clip_id", "confidence"}` (unset fields left out) |

`<key>` is the item name lower-cased, singularised the way the event log matches
items (`Eggs` and `egg` are one item) and reduced to `[a-z0-9_]`. An item that is
used up stays in `items` with quantity 0, so its sensor reads 0 instead of going
unknown.

## What appears in Home Assistant

One device, `aumrie <node>`, with:

- `event.aumrie_<node>_door_interaction`: an MQTT [event entity](https://www.home-assistant.io/integrations/event.mqtt/)
  with event types `take` and `put`; the item, quantity, shelf, clip id and source
  are attributes of each event.
- `sensor.aumrie_<node>_items` (total quantity; location and shelves as attributes),
  `sensor.aumrie_<node>_distinct_items` and `sensor.aumrie_<node>_expiring_soon`
  (the item names as an attribute).
- One sensor per item, for example `sensor.aumrie_<node>_milk`, with its unit when
  the snapshot gave one. Items first seen later (a put of something new) are
  announced when they arrive.

This was checked against a fresh Home Assistant 2026.12.3 with Mosquitto 2:
every entity was created and updated, and all went unavailable when the
publisher stopped
([receipt](../receipts/2026-12-24-mqtt-home-assistant/README.md)). To repeat it
on your machine with Docker (a throwaway Home Assistant, nothing else touched):

```sh
bash examples/mqtt-home-assistant/run.sh
```

### Example automation

[`examples/mqtt-home-assistant/automations.yaml`](../examples/mqtt-home-assistant/automations.yaml):

```yaml
- alias: "Milk taken out and none left"
  triggers:
    - trigger: state
      entity_id: event.aumrie_kitchen_door_interaction
  conditions:
    - condition: template
      value_template: >
        {{ trigger.to_state.attributes.event_type == 'take'
           and trigger.to_state.attributes.item_key == 'milk' }}
    - condition: numeric_state
      entity_id: sensor.aumrie_kitchen_milk
      below: 1
  actions:
    - action: persistent_notification.create
      data:
        title: "Out of milk"
        message: "The last milk was taken from the {{ trigger.to_state.attributes.shelf | default('fridge') }}."
```

## Python API

```python
from aumrie.inventory import Inventory, InventoryEvent
from aumrie.mqtt import MqttPublisher, Topics

with MqttPublisher(host="localhost", topics=Topics(node_id="pantry")) as pub:
    pub.publish_inventory(inventory)  # retained state + discovery
    pub.publish_event(InventoryEvent(action="take", item="rice"))
```

The payload builders (`inventory_payload`, `event_payload`, `discovery_configs`, `discovery_removal_topics`)
are pure functions and need no broker or paho.

## How it is tested

`tests/test_mqtt.py` checks the payloads, discovery configs, retained flags,
per-item announcements and the log follower with a recording fake client (no
broker). The `mqtt` CI job also starts Eclipse Mosquitto and runs `aumrie mqtt`
against it, checking what a subscriber receives, and that a client connecting
afterwards (as Home Assistant does after a restart) still gets the retained
discovery and inventory. A separate Home Assistant job runs the example
above each week, on demand, and on pull requests that touch the MQTT
publisher or the example. Its Home Assistant and Mosquitto images are pinned
by tag and digest, and the script fails unless the door event arrives while
the publisher runs and every aumrie entity becomes unavailable after the
publisher stops.
