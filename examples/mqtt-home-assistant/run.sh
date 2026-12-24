#!/usr/bin/env bash
# aumrie -> MQTT -> Home Assistant, end to end on one machine, with no model and
# no camera: a canned snapshot, a hand-written event log, Eclipse Mosquitto and a
# throwaway Home Assistant container. Needs Docker and `pip install -e ".[mqtt]"`.
#
#   bash examples/mqtt-home-assistant/run.sh          # from the repository root
#
# Ports: HA_PORT (default 18123) and MQTT_PORT (default 1883). Leaves Home
# Assistant running on http://127.0.0.1:$HA_PORT so you can look at the
# entities; `docker rm -f aumrie-mqtt aumrie-ha` cleans up.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="$(mktemp -d)"
AUMRIE="${AUMRIE:-aumrie}"
HA_IMAGE="${HA_IMAGE:-ghcr.io/home-assistant/home-assistant:stable}"
HA_PORT="${HA_PORT:-18123}"
MQTT_PORT="${MQTT_PORT:-1883}"
HA="http://127.0.0.1:$HA_PORT"

docker network create aumrie-net >/dev/null 2>&1 || true
docker run -d --rm --name aumrie-mqtt --network aumrie-net -p "$MQTT_PORT:1883" \
  eclipse-mosquitto:2 mosquitto -c /mosquitto-no-auth.conf >/dev/null
mkdir -p "$WORK/ha"
docker run -d --rm --name aumrie-ha --network aumrie-net -p "$HA_PORT:8123" \
  -v "$WORK/ha:/config" "$HA_IMAGE" >/dev/null
echo "waiting for Home Assistant..."
until curl -sf "$HA/api/onboarding" >/dev/null; do sleep 2; done
docker exec aumrie-ha python -c "import homeassistant.const as c; print('Home Assistant', c.__version__)"

cd "$WORK"
python3 -I "$HERE/ha_check.py" setup "$HA" aumrie-mqtt 1883

# a baseline inventory from the canned snapshot reply, and an empty event log
"$AUMRIE" snapshot "$HERE/../../data/samples/fridge-open-door.jpg" --fake --out snap
: > events.jsonl

# publish the inventory, then follow the event log
"$AUMRIE" mqtt --snapshot snap/fridge-open-door.snapshot.json --events events.jsonl \
  --port "$MQTT_PORT" --follow --interval 0.5 &
PUB=$!
trap 'kill $PUB 2>/dev/null || true' EXIT
sleep 5

# three door interactions arrive (take 2 eggs, put a new milk, take orange juice)
head -3 "$HERE/../../tests/fixtures/events.jsonl" >> events.jsonl
sleep 5
python3 -I "$HERE/ha_check.py" states "$HA"
