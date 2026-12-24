"""Check what a fresh Home Assistant makes of aumrie's MQTT discovery (manual, local).

Usage: python -I ha_check.py setup HA_URL BROKER_HOST [BROKER_PORT]
       python -I ha_check.py states HA_URL

`setup` onboards a brand-new, throwaway Home Assistant container (random local
password, token kept in ./ha-token) and adds the MQTT integration pointing at
BROKER_HOST as seen from inside that container. `states` prints every aumrie
entity with its state and attributes as JSON. See run.sh for the full sequence.
Standard library only. Never point this at a Home Assistant you care about.
"""

from __future__ import annotations

import json
import secrets
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

TOKEN = Path("ha-token")


def call(base: str, path: str, data=None, token: str | None = None, form: bool = False):
    headers = {}
    body = None
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if data is not None:
        if form:
            body = urllib.parse.urlencode(data).encode()
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        else:
            body = json.dumps(data).encode()
            headers["Content-Type"] = "application/json"
    req = urllib.request.Request(base + path, data=body, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"{path}: HTTP {e.code}: {e.read()[:500]!r}") from e


def setup(base: str, broker: str, port: int) -> None:
    cid = base + "/"
    code = call(
        base,
        "/api/onboarding/users",
        {
            "client_id": cid,
            "name": "aumrie check",
            "username": "aumrie-check",
            "password": secrets.token_urlsafe(16),
            "language": "en",
        },
    )["auth_code"]
    token = call(
        base,
        "/auth/token",
        {"grant_type": "authorization_code", "code": code, "client_id": cid},
        form=True,
    )["access_token"]
    TOKEN.write_text(token)
    flow = call(base, "/api/config/config_entries/flow", {"handler": "mqtt"}, token)
    other = next(f for f in flow["data_schema"] if f.get("name") == "other_settings")
    settings = {}
    for f in other["schema"]:
        if f.get("required"):
            sel = f.get("selector", {})
            settings[f["name"]] = f.get("default", False if "boolean" in sel else None)
    settings["set_ca_cert"] = "off"
    res = call(
        base,
        f"/api/config/config_entries/flow/{flow['flow_id']}",
        {"broker": broker, "port": port, "protocol": "5", "other_settings": settings},
        token,
    )
    assert res.get("type") == "create_entry", res
    print(f"MQTT integration added: {res['title']}")


def states(base: str) -> None:
    rows = call(base, "/api/states", token=TOKEN.read_text())
    mine = [
        {"entity_id": s["entity_id"], "state": s["state"], "attributes": s["attributes"]}
        for s in rows
        if s["entity_id"].startswith(("event.aumrie_", "sensor.aumrie_"))
    ]
    print(json.dumps(sorted(mine, key=lambda s: s["entity_id"]), indent=2))


if __name__ == "__main__":
    cmd, base = sys.argv[1], sys.argv[2].rstrip("/")
    if cmd == "setup":
        setup(base, sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 1883)
    elif cmd == "states":
        states(base)
    else:
        raise SystemExit(__doc__)
