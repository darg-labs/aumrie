# Running aumrie with Docker (CPU-only)

The `Dockerfile` builds a small, CPU-only multi-stage image containing the core
`aumrie` package and the Flask web app (`pip install ".[app]"`). It includes no
GPU libraries, no model weights, and no secrets.

## Build and offline smoke test

```sh
docker build -t aumrie:cpu .

docker run --rm --network none aumrie:cpu \
  aumrie snapshot data/samples/fridge-open-door.jpg --fake --out /tmp/snap
```

## Pairing with a local `llama-server` container

Save this example as `compose.yaml` (no secrets required for a local
`llama-server`):

```yaml
services:
  llama-server:
    image: ghcr.io/ggml-org/llama.cpp:server
    command:
      - -m
      - /models/Qwen3.5-4B-Q4_K_M.gguf
      - --mmproj
      - /models/mmproj-Qwen3.5-4B-Q8_0.gguf
      - --host
      - 0.0.0.0
      - --port
      - "8095"
      - -c
      - "8192"
      - -ngl
      - "0"
      - --no-mmproj-offload
    volumes:
      - ./models:/models:ro

  aumrie:
    build: .
    environment:
      AUMRIE_VLM_BASE_URL: http://llama-server:8095/v1
      AUMRIE_VLM_MODEL: local
      AUMRIE_DATA_DIR: /data
      AUMRIE_TASK_MODE: sync
      AUMRIE_STORAGE: local
    volumes:
      - aumrie-data:/data
    ports:
      - "127.0.0.1:5000:5000"
    depends_on:
      - llama-server

volumes:
  aumrie-data:
```

See [Running aumrie on a local vision-language model](local-vlm.md) for pinned
model downloads and SHA-256 verification.

## Security notes

- The container runs as a non-root user (`aumrie`).
- By default `CMD` binds Flask to `127.0.0.1:5000` inside the container. When
  exposing the web app via Docker port forwarding on a trusted host, keep the
  published binding on loopback (`127.0.0.1:5000:5000`) and do not commit API
  keys or `.env` files to the image or compose file.
- If you need to reach the Flask app across a Docker bridge network, override
  the command explicitly with a localhost/proxy guard in front of it.
