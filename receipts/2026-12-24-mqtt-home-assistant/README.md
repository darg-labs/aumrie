# Receipt: aumrie MQTT discovery in a fresh Home Assistant (2026-12-24)

What this shows: the discovery configs and state topics that `aumrie mqtt`
publishes are accepted by Home Assistant's MQTT integration as they are. A
brand-new Home Assistant created every entity, read the inventory and the
take/put events into them, and marked them unavailable when the publisher
stopped. It is a compatibility check of the integration, not a measurement of
aumrie's perception: the inventory comes from the canned `--fake` snapshot reply
and the events from `tests/fixtures/events.jsonl`.

| | |
|---|---|
| Command | `AUMRIE=.venv/bin/aumrie HA_PORT=18923 MQTT_PORT=18831 bash examples/mqtt-home-assistant/run.sh` |
| aumrie | `5c05ce2` (run on the same code before a rebase onto `1055092`, which changed only docs), Python 3.12, paho-mqtt 2.2.0 |
| Home Assistant | 2026.12.3, `ghcr.io/home-assistant/home-assistant@sha256:fa89e5dd48140095bf5294949a4c8fdf5fd1bcf25bd2ef5b94638a68a140bbae`, fresh config, MQTT integration added through its config flow (MQTT 5, no auth) |
| Broker | Eclipse Mosquitto 2, `eclipse-mosquitto@sha256:fa12172a051310efe5bcb7a6a11b77bd5faacb82cbacd7742aa758bf024fd8e4`, `/mosquitto-no-auth.conf` |
| Machine | Linux laptop, Docker, CPU only |

## Result

[`states-live.json`](states-live.json), read from Home Assistant's REST API
5 s after three events were appended to the log (take 2 eggs, put a milk that was
not in the snapshot, take an orange juice):

| Entity | State |
|---|---|
| `event.aumrie_kitchen_door_interaction` | fired; last `event_type: take`, `item: orange juice`, `clip_id: door-002` as attributes |
| `sensor.aumrie_kitchen_items` | 7.0 (location and shelves as attributes) |
| `sensor.aumrie_kitchen_distinct_items` | 4 |
| `sensor.aumrie_kitchen_expiring_soon` | 0 |
| `sensor.aumrie_kitchen_eggs` | 1.0 (3 in the snapshot, 2 taken) |
| `sensor.aumrie_kitchen_milk` | 1.0 (created when the put arrived) |
| `sensor.aumrie_kitchen_orange_juice` | 1.0 bottle |
| `sensor.aumrie_kitchen_yoghurt` | 4.0 pots |

[`states-after-exit.json`](states-after-exit.json): after the script stopped the
publisher, all eight entities were `unavailable` (the broker sent aumrie's
`offline` last will).

Not checked here: TLS and authenticated brokers, Home Assistant restarts with
retained discovery (covered against a plain broker by `tests/test_mqtt.py`), and
anything about whether the inventory is right.
